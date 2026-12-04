"""Public NSE closing prices for display. Independent of the quote and ledger paths."""
from datetime import date, datetime, timezone
from decimal import Decimal
import hashlib
import json
from threading import Lock
from time import monotonic
from zipfile import BadZipFile

import httpx

from research.qualification_b48.manual import zip_rows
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
            candidate = json.loads(cache_file.read_bytes())
            if (date.fromisoformat(candidate['session']).isoformat() != candidate['session']
                or not isinstance(candidate['prices'], dict)
                or any(type(row['close_paise']) is not int or row['close_paise'] <= 0
                       or not isinstance(row['isin'], str) for row in candidate['prices'].values())):
                raise ValueError('Invalid closing price cache')
            self.last = candidate
        except (OSError, ValueError, KeyError, TypeError):
            self.last = None

    def view(self, at):
        try:
            expected = completed_session(at)
            phase = session_phase(at)
        except (OSError, ValueError, KeyError):
            expected = None
            phase = 'CALENDAR_UNAVAILABLE'
        with self.lock:
            local_date = at.astimezone(ZONE).date().isoformat()
            last_day = self.last['session'] if self.last else ''
            needs_refresh = bool(expected and (expected > last_day or
                (expected == last_day and self.last.get('schema') != 2)))
            if needs_refresh and (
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
                    publish(self.cache_file, snapshot)
                except (httpx.HTTPError, OSError, ValueError, BadZipFile, KeyError):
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
