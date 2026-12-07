"""Public NSE closing prices for display. Independent of the quote and ledger paths."""
import csv
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import io
import json
import re
import stat
from threading import Lock
from time import monotonic
from zipfile import BadZipFile, ZipFile, ZIP_STORED, ZIP_DEFLATED

import httpx

from .rapo_db import Postgres
from .rapo_schedule import ZONE, completed_session, publish, session_phase

ARCHIVE = 'https://archives.nseindia.com/content/cm'
MAX_BYTES = 8_000_000
RETRY_SECONDS = 300


def fetch_archive(url):
    with httpx.stream('GET', url, timeout=5, follow_redirects=False) as response:
        response.raise_for_status()
        raw = bytearray()
        for chunk in response.iter_bytes():
            raw.extend(chunk)
            if len(raw) > MAX_BYTES:
                raise ValueError('NSE archive exceeds download limit')
        return bytes(raw)


def zip_rows(payload, instruments):
    """Validate the official UDiFF daily EQ archive without extracting files."""
    if len(payload) > MAX_BYTES:
        raise ValueError('ZIP input limit')
    with ZipFile(io.BytesIO(payload)) as archive:
        members = archive.infolist()
        if len(members) != 1:
            raise ValueError('Expected a single final CSV')
        member = members[0]
        name = re.fullmatch(r'BhavCopy_NSE_CM_0_0_0_(\d{8})_F_0000\.csv', member.filename)
        if (not name or member.file_size > 40_000_000 or member.flag_bits & 1
                or stat.S_ISLNK(member.external_attr >> 16)
                or member.compress_type not in (ZIP_STORED, ZIP_DEFLATED)):
            raise ValueError('Invalid ZIP member')
        session = datetime.strptime(name[1], '%Y%m%d').date().isoformat()
        raw = archive.read(member)

    columns = {'TradDt', 'BizDt', 'Sgmt', 'Src', 'FinInstrmTp', 'SsnId', 'TckrSymb', 'SctySrs',
               'ISIN', 'OpnPric', 'HghPric', 'LwPric', 'ClsPric', 'PrvsClsgPric', 'TtlTradgVol'}
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
    header = reader.fieldnames or []
    if not columns.issubset(header) or len(header) != len(set(header)):
        raise ValueError('Unexpected exchange CSV headers')
    result = {}
    for index, row in enumerate(reader):
        if index >= 100_000 or None in row or None in row.values():
            raise ValueError('Unexpected exchange CSV row')
        symbol = row['TckrSymb']
        if symbol not in instruments or row['SctySrs'] != 'EQ':
            continue
        if (symbol in result or row['TradDt'] != session or row['BizDt'] != session
                or tuple(row[key] for key in ('Sgmt', 'Src', 'FinInstrmTp', 'SsnId')) != ('CM', 'NSE', 'STK', 'F1')
                or not re.fullmatch(r'IN[A-Z0-9]{10}', row['ISIN'])):
            raise ValueError('Unexpected exchange identity or session')
        try:
            bar = {key: Decimal(row[column]) for key, column in
                   [('open', 'OpnPric'), ('high', 'HghPric'), ('low', 'LwPric'), ('close', 'ClsPric')]}
            volume = Decimal(row['TtlTradgVol'])
            previous = Decimal(row['PrvsClsgPric'])
            if (any(not value.is_finite() or not 0 < value < 10_000_000 for value in bar.values())
                    or not bar['low'] <= min(bar['open'], bar['close']) <= max(bar['open'], bar['close']) <= bar['high']
                    or not volume.is_finite() or volume <= 0 or volume != volume.to_integral_value()):
                raise ValueError('Invalid bar')
        except InvalidOperation as exc:
            raise ValueError('Invalid exchange number') from exc
        result[symbol] = dict(symbol=symbol, isin=row['ISIN'], volume=int(volume),
                              prev_close=previous, **bar)
    return {'session': session, 'rows': list(result.values())}


def closing_prices(archive, session, instruments):
    parsed = zip_rows(archive, instruments)
    if parsed['session'] != session:
        raise ValueError('NSE archive session mismatch')
    prices = {}
    for row in parsed['rows']:
        if instruments[row['symbol']]['isin'] != row['isin']:
            continue
        price = Decimal(str(row['close'])) * 100
        if price != price.to_integral_value() or not 0 < price < 1_000_000_000:
            continue
        reference = {'isin': row['isin'], 'close_paise': int(price)}
        previous = Decimal(str(row.get('prev_close', 0))) * 100
        if previous.is_finite() and 0 < previous < 1_000_000_000 and previous == previous.to_integral_value():
            reference['previous_close_paise'] = int(previous)
        if all(field in row for field in ('open', 'high', 'low', 'volume')):
            reference['bar'] = {field: float(row[field]) for field in ('open', 'high', 'low', 'close')}
            reference['bar']['volume'] = row['volume']
        prices[row['symbol']] = reference
    if not prices:
        raise ValueError('No identity-matched closes in NSE archive')
    return prices


class ExchangeCloses:
    def __init__(self, cache_file, instruments, fetch=fetch_archive):
        self.cache_file = cache_file
        self.instruments = instruments
        self.fetch = fetch
        self.lock = Lock()
        self.attempt = ('', 0)
        try:
            if isinstance(cache_file, Postgres):
                reports = cache_file.close_reports(1)
                candidate = reports[0] if reports else {}
            else:
                candidate = json.loads(cache_file.read_bytes())
            if (date.fromisoformat(candidate['session']).isoformat() != candidate['session']
                or not isinstance(candidate['prices'], dict)
                or any(type(row['close_paise']) is not int or row['close_paise'] <= 0
                       or not isinstance(row['isin'], str) for row in candidate['prices'].values())):
                raise ValueError('Invalid closing price cache')
            self.last = candidate
        except (OSError, ValueError, KeyError, TypeError):
            self.last = None

    def view(self, at, *, refresh=True):
        try:
            expected = completed_session(at)
            phase = session_phase(at)
        except (OSError, ValueError, KeyError):
            expected = None
            phase = 'CALENDAR_UNAVAILABLE'
        with self.lock:
            if isinstance(self.cache_file, Postgres):
                stored = self.cache_file.close_reports(1)
                if stored:
                    self.last = stored[0]
            local_date = at.astimezone(ZONE).date().isoformat()
            last_day = self.last['session'] if self.last else ''
            needs_refresh = bool(expected and (expected > last_day or
                (expected == last_day and self.last.get('schema') != 2)))
            if refresh and needs_refresh and (
                self.attempt[0] != expected or monotonic() - self.attempt[1] >= RETRY_SECONDS
            ):
                self.attempt = (expected, monotonic())
                stamp = expected.replace('-', '')
                url = f'{ARCHIVE}/BhavCopy_NSE_CM_0_0_0_{stamp}_F_0000.csv.zip'
                try:
                    raw = self.fetch(url)
                    snapshot = {
                        'schema': 2,
                        'session': expected,
                        'source_url': url,
                        'sha256': hashlib.sha256(raw).hexdigest(),
                        'retrieved_at': datetime.now(timezone.utc).isoformat(),
                        'prices': closing_prices(raw, expected, self.instruments),
                    }
                    if isinstance(self.cache_file, Postgres):
                        self.cache_file.record_close(snapshot)
                        snapshot = self.cache_file.close_reports(1)[0]
                    else:
                        publish(self.cache_file.with_name(f'exchange-close-{expected}.json'), snapshot, once=True)
                        publish(self.cache_file, snapshot)
                except (httpx.HTTPError, OSError, ValueError, BadZipFile, KeyError, csv.Error, InvalidOperation):
                    pass
                else:
                    self.last = snapshot
            if not self.last or self.last['session'] > (expected or local_date):
                return {'session': None, 'latest_completed_session': expected, 'market_phase': phase, 'prices': {}}
            # A saved close is usable for display only while the ISIN still matches.
            prices = {
                symbol: row['close_paise'] for symbol, row in self.last['prices'].items()
                if row['isin'] == self.instruments.get(symbol, {}).get('isin')
            }
            previous = {symbol: row['previous_close_paise'] for symbol, row in self.last['prices'].items()
                        if symbol in prices and type(row.get('previous_close_paise')) is int
                        and row['previous_close_paise'] > 0}
            return dict(self.last, latest_completed_session=expected, market_phase=phase, prices=prices, previous_closes=previous)
