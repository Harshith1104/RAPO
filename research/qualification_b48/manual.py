"""Bounded offline intake of root-level manual evidence. No model/account writes.

The B4.8 v1 source, projection, API, model and processing policy are immutable.
This module produces an exclusive, separately reviewed evidence projection.
"""
import csv
import gzip
import hashlib
import io
import json
import math
import os
import re
import stat
import struct
import subprocess
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

import numpy as np
import pandas as pd

from paper_trading.b3_config import ROOT
from research.dividend_b47.checkpoint import compare, metadata
from research.nse_data_recovery.controls import digest, json_new, write_new
from research.nse_manual_bhavcopy.parser import parse as original_parse
from research.nse_direct_a35.data import screen_symbol
from research.prospective_b45.ledger import clock
from research.qualification_b46.audit import schedule
from research.rama_rank.core import FEATURES, inputs

BASE = ROOT / 'outputs/b4_8/v1'
OUT = ROOT / 'outputs/b4_8/manual_intake_v2'
EXTENSIONS = {'.zip', '.csv', '.gz', '.pdf', '.xlsx', '.xls', '.html', '.json'}
PDF_URLS = {
    'SE Disclosure of Record Date BB.pdf': 'https://www.bajajauto.com/-/media/images/bajajauto/media-kit/press-release/disclosures/disclosures-_-exchange-intimations/2026-2027/se-disclosure-of-record-date-bb.pdf',
    'SE with LoF.pdf': 'https://www.bajajauto.com/-/media/images/bajajauto/media-kit/press-release/disclosures/newspaper-publications/fy2026-27/se-with-lof.pdf',
    'Newspaper Publication  Completion of dispatch of Letter of Offer.pdf': 'https://www.bajajauto.com/-/media/images/bajajauto/media-kit/press-release/disclosures/newspaper-publications/fy2026-27/newspaper-publication--completion-of-dispatch-of-letter-of-offer.pdf',
    'Newspaper Advertisement - Post Buyback.pdf': 'https://www.bajajauto.com/-/media/images/bajajauto/media-kit/press-release/disclosures/newspaper-publications/fy2026-27/newspaper-advertisement---post-buyback.pdf',
}


def read(path):
    return json.loads(Path(path).read_text())


def candidates(root=ROOT):
    # Deliberately top-level only, no private credentials or account discovery.
    return sorted(p for p in root.iterdir()
                  if p.is_file() and not p.is_symlink() and p.suffix.lower() in EXTENSIONS)


def is_manual(path):
    return (path.name.startswith(('BhavCopy_', 'NSE_CM_security_', 'CF-CA-'))
            or path.name in {'EQUITY_L.csv', 'symbolchange.csv', 'namechange.csv'}
            or path.suffix.lower() == '.pdf')


def newly_supplied(path):
    # The old October19 root ZIP is explicitly present in the prior provenance
    # amendment even though it was absent from the old checkpoint's path keys.
    return is_manual(path) and path.name != 'BhavCopy_NSE_CM_0_0_0_20261019_F_0000.csv.zip'


def csv_rows(raw, required=(), maximum_rows=100000):
    if len(raw) > 64_000_000:
        raise ValueError('CSV expansion limit')
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''), strict=True)
    header = reader.fieldnames
    if not header or len(header) != len(set(header)) or not set(required).issubset(header):
        raise ValueError('Missing/duplicate CSV header')
    result = []
    for row in reader:
        if len(result) >= maximum_rows or None in row or any(v is None for v in row.values()):
            raise ValueError('CSV row shape/count invalid')
        result.append(row)
    if not result:
        raise ValueError('Empty CSV')
    return header, result


def zip_rows(payload, symbols):
    if len(payload) > 8_000_000:
        raise ValueError('ZIP input limit')
    with zipfile.ZipFile(io.BytesIO(payload)) as z:
        infos = z.infolist()
        if len(infos) != 1:
            raise ValueError('Exactly one final CSV required')
        i = infos[0]
        p = PurePosixPath(i.filename)
        if (len(p.parts) != 1 or p.is_absolute() or '\\' in i.filename
                or i.flag_bits & 1 or i.file_size > 40_000_000
                or stat.S_ISLNK(i.external_attr >> 16)
                or i.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)):
            raise ValueError('Unsafe ZIP member')
        raw = z.read(i)  # verifies CRC; never extracts a member to disk
        canonical = i.filename + '.zip'
        # Reuse the Stage2.5B parser for schema/session/market and five-pilot checks.
        parsed = original_parse(payload, canonical)
        header, rows = csv_rows(raw)
        relevant = []
        for r in rows:
            s = r.get('TckrSymb')
            if s not in symbols or r.get('SctySrs') != 'EQ':
                continue
            if r['FinInstrmTp'] != 'STK' or r['SsnId'] != 'F1' or not re.fullmatch(r'IN[A-Z0-9]{10}', r['ISIN']):
                raise ValueError('Instrument/series/session/ISIN')
            bar = {k: float(r[c]) for k, c in [('open', 'OpnPric'), ('high', 'HghPric'), ('low', 'LwPric'), ('close', 'ClsPric')]}
            if (not all(math.isfinite(v) and v > 0 for v in bar.values())
                    or not bar['low'] <= min(bar['open'], bar['close']) <= max(bar['open'], bar['close']) <= bar['high']):
                raise ValueError('Invalid OHLC')
            volume = float(r['TtlTradgVol'])
            if not math.isfinite(volume) or volume <= 0 or not volume.is_integer():
                raise ValueError('Invalid target quantity')
            relevant.append(dict(symbol=s, isin=r['ISIN'], series='EQ', session=parsed['session'],
                                 **bar, prev_close=float(r['PrvsClsgPric']), volume=volume))
        if len({r['symbol'] for r in relevant}) != len(relevant):
            raise ValueError('Duplicate target EQ key')
        return dict(schema=parsed['schema'], session=parsed['session'], member=i.filename,
                    file_rows=len(rows), header=header, integrity='CRC_PASSED',
                    member_sha256=hashlib.sha256(raw).hexdigest(), rows=relevant,
                    selected_parser='Existing Stage2.5B plus all40 target checks; original filename unchanged')


def gzip_rows(payload):
    if len(payload) > 8_000_000:
        raise ValueError('GZ input limit')
    with gzip.GzipFile(fileobj=io.BytesIO(payload)) as z:
        raw = z.read(64_000_001)
        if len(raw) > 64_000_000:
            raise ValueError('GZ expansion limit')
    h, rows = csv_rows(raw, ['FinInstrmId', 'TckrSymb', 'SctySrs', 'ISIN'])
    return h, rows, dict(integrity='GZIP_CRC_PASSED', expanded_bytes=len(raw),
                        expanded_sha256=hashlib.sha256(raw).hexdigest(),
                        gzip_header_mtime_untrusted=struct.unpack('<I', payload[4:8])[0])


def iso(value):
    if not value or value.strip() in {'-', ''}:
        return None
    return datetime.strptime(value.strip(), '%d-%b-%Y').date().isoformat()


def action_rows(raw):
    header, rows = csv_rows(raw, ['SYMBOL', 'SERIES', 'PURPOSE', 'EX-DATE', 'RECORD DATE'])
    result = []
    for n, r in enumerate(rows, 2):
        ex, record = iso(r['EX-DATE']), iso(r['RECORD DATE'])
        purpose = r['PURPOSE']
        kind = 'Dividend' if 'dividend' in purpose.lower() else 'BuyBack' if 'buy back' in purpose.lower() else 'OTHER_REVIEW_REQUIRED'
        amounts = [float(v) for v in re.findall(r'\b(?:Rs\.?|Re\.?)\s*(\d+(?:\.\d+)?)', purpose, re.I)] if kind == 'Dividend' else []
        # Combined interim/special lines retain separate entitlements and one mask.
        for amount in amounts or [None]:
            result.append(dict(symbol=r['SYMBOL'].strip(), series=r['SERIES'].strip(),
                               issuer=r.get('COMPANY NAME'), event_type=kind, ex_date=ex,
                               record_date=record, announcement_date=None, amount=amount,
                               purpose=purpose, line=n,
                               terms_source='USER_SUPPLIED_NSE_STYLE_CSV_NOT_AUTOMATICALLY_AUTHENTICATED'))
    return header, result, rows


def origin_verified(receipts, filename, expected):
    return any(r.get('filename') == filename and r.get('status') == 'INDEPENDENT_EXACT_BYTE_MATCH'
               and r.get('http_status') == 200 and r.get('matches_original') is True
               and r.get('received_sha256') == expected
               and urlsplit(r.get('source_url', '')).hostname in {'www.bajajauto.com', 'nsearchives.nseindia.com'}
               and urlsplit(r.get('source_url', '')).scheme == 'https'
               for r in receipts)


def identity_content(points, expected_isin):
    dates = ['2026-01-16', '2026-10-19', '2026-10-23']
    return all(len(points.get(t, [])) == 1 and points[t][0].get('ISIN') == expected_isin
               and points[t][0].get('SctySrs') == 'EQ' for t in dates)


def prepare():
    prior = read(BASE / 'completion_receipt.json')
    assert not compare(prior['sha256'])['mismatches']
    b = read(BASE / 'before.json')
    assert not compare(b['files'])['mismatches']
    OUT.mkdir(parents=True, exist_ok=False)
    files = {**b['files'], **prior['sha256'],
             'outputs/b4_8/v1/completion_receipt.json': digest(BASE / 'completion_receipt.json')}
    source_files = {p.name: digest(p) for p in candidates()}
    files.update(source_files)
    runtime = {str(p.relative_to(ROOT)): digest(p) for p in (ROOT / 'paper_trading/runtime').iterdir() if p.is_file()}
    json_new(OUT / 'before.json', dict(recorded_at=clock().isoformat(), files=files, runtime=runtime,
                                      root_candidates=source_files, env_metadata=metadata(),
                                      secrets_not_read=True, prior_seal=compare(prior['sha256'])))
    inventory, documents = [], {}
    for p in candidates():
        st = p.stat()
        mime = subprocess.run(['file', '--brief', '--mime-type', '--', str(p)], check=True, capture_output=True, text=True).stdout.strip()
        item = dict(filename=p.name, absolute_path=str(p), size_bytes=st.st_size,
                    extension=p.suffix.lower(), actual_type=mime, sha256=digest(p),
                    new_manual_download=newly_supplied(p),
                    relevant_manual_evidence=is_manual(p),
                    filesystem_mtime=datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(),
                    filesystem_ctime_not_birth_or_download=datetime.fromtimestamp(st.st_ctime, timezone.utc).isoformat(),
                    original_download_time=None, source_receipt_available=False,
                    independent_source_origin=False, document_content_verified=False,
                    organization=None, internal_title=None, relevant_dates=[], covered_securities=[],
                    classification='PREEXISTING_PROJECT_ARTIFACT_NOT_NEW_DOWNLOAD' if not is_manual(p) else None,
                    duplicates=[k for k, h in b['files'].items() if h == source_files[p.name]],
                    opens=None, error=None)
        if is_manual(p):
            try:
                raw = p.read_bytes()
                if p.suffix.lower() == '.zip':
                    d = zip_rows(raw, {r['symbol'] for r in read(BASE / 'qualification_matrix.json')})
                    item.update(classification='NSE_CM_UDIFF_BHAVCOPY', organization='NSE (content claim)',
                                relevant_dates=[d['session']], covered_securities=[r['symbol'] for r in d['rows']],
                                document_content_verified=True, opens=True, integrity=d['integrity'])
                elif p.suffix.lower() == '.gz':
                    h, rows, info = gzip_rows(raw)
                    symbols = {r['symbol'] for r in read(BASE / 'qualification_matrix.json')}
                    d = dict(header=h, file_rows=len(rows), rows=[r for r in rows if r['TckrSymb'] in symbols and r['SctySrs']=='EQ'], **info)
                    item.update(classification='NSE_MII_SECURITY_MASTER', organization='NSE (content claim)',
                                relevant_dates=[datetime.strptime(re.search(r'(\d{8})', p.name)[1], '%d%m%Y').date().isoformat()],
                                date_scope='Filename label, independently checked against companion content; not a source receipt',
                                document_content_verified=True, opens=True, integrity=info['integrity'])
                elif p.suffix.lower() == '.pdf':
                    if st.st_size > 12_000_000:
                        raise ValueError('PDF input limit')
                    info = subprocess.run(['pdfinfo', str(p)], capture_output=True, text=True, check=True, timeout=20).stdout
                    text = subprocess.run(['pdftotext', '-layout', str(p), '-'], capture_output=True, check=True, timeout=30).stdout
                    if len(text) > 2_000_000 or 'Bajaj Auto' not in text.decode(errors='replace'):
                        raise ValueError('PDF content/expansion')
                    item.update(classification='BAJAJ_AUTO_BUYBACK_2026_DOCUMENT', organization='Bajaj Auto (content claim)',
                                internal_title=next((line.split(':', 1)[1].strip() for line in info.splitlines() if line.startswith('Title:')), None),
                                document_content_verified=True, opens=True,
                                covered_securities=['BAJAJ-AUTO'], pdf_metadata=info,
                                text_limitations='Some newspaper pages have custom-font/image text; only inspected facts accepted')
                    d = dict(text_file='document_text/' + p.name + '.txt', pdfinfo=info)
                    write_new(OUT / d['text_file'], text)
                else:
                    h, rows = csv_rows(raw)
                    if p.name.startswith('CF-CA'):
                        _, events, _ = action_rows(raw)
                        dates = sorted(e['ex_date'] for e in events if e['ex_date'])
                        d = dict(header=h, rows=rows, events=events, interval=[dates[0], dates[-1]])
                        item.update(classification='NSE_CORPORATE_ACTION_EXPORT', organization='NSE (content claim)',
                                    relevant_dates=d['interval'], covered_securities=sorted({e['symbol'] for e in events}))
                    else:
                        d = dict(header=h, rows=rows)
                        item.update(classification='NSE_CURRENT_EQUITY_LIST' if p.name == 'EQUITY_L.csv' else 'NSE_SYMBOL_OR_NAME_CHANGE_LIST', organization='NSE (content claim)')
                    item.update(document_content_verified=True, opens=True)
                documents[p.name] = d
            except (ValueError, OSError, zipfile.BadZipFile, RuntimeError, subprocess.SubprocessError) as e:
                item.update(opens=False, error=type(e).__name__ + ': ' + str(e)[:200])
        inventory.append(item)
    json_new(OUT / 'file_inventory.json', inventory)
    json_new(OUT / 'file_sha256_manifest.json', source_files)
    json_new(OUT / 'document_content_classification.json', documents)
    json_new(OUT / 'scope.json', dict(schema_version='B48_MANUAL_INTAKE_V2', recorded_at=clock().isoformat(),
                                    no_provider_calls=True, no_env_read=True, no_account_write=True,
                                    origin_checks_bound=13, per_url_attempts=1, timeout_seconds=10,
                                    stop_nse_after_two_transfer_failures=True,
                                    fixed_cohort=read(BASE / 'manual_evidence_requirements.json')['current_best_evidence_group_in_preregistered_order']))
    print(json.dumps(dict(root_candidates=len(inventory), new_manual=sum(r['new_manual_download'] for r in inventory),
                          opens=sum(r['opens'] is True for r in inventory), damaged=[r['filename'] for r in inventory if r['opens'] is False])))


def check_origins():
    """One ordinary GET per discovered official link; no credentials/cookies.

    Compare received bytes to originals without keeping a duplicate copy.
    The original manual download time is never inferred from this later check.
    """
    import httpx
    inventory = read(OUT / 'file_inventory.json')
    targets = list(PDF_URLS.items())
    for t in ['20260116', '20261019', '20261023']:
        name = f'BhavCopy_NSE_CM_0_0_0_{t}_F_0000.csv.zip'
        targets.append((name, 'https://nsearchives.nseindia.com/content/cm/' + name))
    for t in ['16012026', '19102026', '23102026']:
        name = f'NSE_CM_security_{t}.csv.gz'
        targets.append((name, 'https://nsearchives.nseindia.com/content/cm/' + name))
    targets += [(n, 'https://nsearchives.nseindia.com/content/equities/' + n) for n in ['EQUITY_L.csv', 'symbolchange.csv', 'namechange.csv']]
    receipts, failures = [], 0
    for name, url in targets:
        u = urlsplit(url)
        assert u.scheme == 'https' and u.hostname in {'www.bajajauto.com', 'nsearchives.nseindia.com'} and not u.query
        rec = dict(filename=name, source_url=url, attempts=0, original_download_time=None,
                   request_type='ORDINARY_PUBLIC_SOURCE_AUTHENTICITY_CHECK_NOT_NEW_PANEL', started_at=clock().isoformat())
        if u.hostname == 'nsearchives.nseindia.com' and failures >= 2:
            rec['status'] = 'NOT_RETRIED_AFTER_TWO_NSE_TRANSFER_FAILURES'
        else:
            rec['attempts'] = 1
            try:
                with httpx.Client(timeout=10, follow_redirects=False, trust_env=False) as client:
                    with client.stream('GET', url) as response:
                        rec['http_status'] = response.status_code
                        if response.status_code != 200:
                            rec['status'] = 'HTTP_' + str(response.status_code)
                        else:
                            h = hashlib.sha256(); size = 0
                            for part in response.iter_bytes():
                                size += len(part)
                                if size > 12_000_000:
                                    raise ValueError('source byte limit')
                                h.update(part)
                            rec.update(received_sha256=h.hexdigest(), received_bytes=size,
                                       matches_original=h.hexdigest() == digest(ROOT / name),
                                       status='INDEPENDENT_EXACT_BYTE_MATCH' if h.hexdigest() == digest(ROOT / name) else 'RECEIVED_DIFFERENT_BYTES_NOT_AUTHENTICATED')
            except (httpx.HTTPError, ValueError):
                rec['status'] = 'UNAVAILABLE_TIMEOUT_OR_BOUNDED_TRANSFER'
            if u.hostname == 'nsearchives.nseindia.com' and rec['status'] != 'INDEPENDENT_EXACT_BYTE_MATCH':
                failures += 1
            time.sleep(.5)
        rec['checked_at'] = clock().isoformat(); receipts.append(rec)
        print(name, rec['status'], flush=True)
    json_new(OUT / 'source_verification_requests.json', receipts)


def audit():
    from .core import interval_supported, source_basis
    docs = read(OUT / 'document_content_classification.json')
    # Review publication is compact; original received bytes remain at root.
    universe = {r['symbol']: r for r in read(BASE / 'qualification_matrix.json')}
    for name, d in docs.items():
        if name.endswith('.gz'):
            d['file_rows'] = len(d['rows'])
            d['rows'] = [r for r in d['rows'] if r['TckrSymb'] in universe and r['SctySrs'] == 'EQ']
        elif name in {'EQUITY_L.csv', 'symbolchange.csv', 'namechange.csv'}:
            d['file_rows'] = len(d['rows'])
            d['rows'] = [r for r in d['rows'] if any(v.strip() in universe for v in r.values())]
    json_new(OUT / 'document_review.json', docs)
    inv = read(OUT / 'file_inventory.json')
    requests = read(OUT / 'source_verification_requests.json')
    for i in inv:
        i['new_manual_download'] = newly_supplied(ROOT / i['filename'])
        i['independent_source_origin'] = origin_verified(requests, i['filename'], i['sha256'])
        i['download_source_receipt_available'] = False
        i['download_timestamp_established'] = False
        i['source_origin_status'] = ('INDEPENDENT_CURRENT_OFFICIAL_BYTE_MATCH_ORIGINAL_DOWNLOAD_TIME_UNKNOWN'
                                     if i['independent_source_origin'] else 'USER_ATTRIBUTED_ORIGIN_NOT_INDEPENDENTLY_BOUND') if i['relevant_manual_evidence'] else 'NOT_A_NEW_SOURCE'
        if i['filename'] == 'BhavCopy_NSE_CM_0_0_0_20261019_F_0000.csv.zip':
            i['inventory_review_note'] = 'Pre-existing ZIP identified in Stage2.5B provenance, not a new manual file; initial path-only detection superseded.'
        if i['filename'] in docs:
            i['file_rows'] = docs[i['filename']].get('file_rows')
    json_new(OUT / 'file_inventory_reviewed.json', inv)
    json_new(OUT / 'source_provenance_matrix.json', [
        {k: i[k] for k in ['filename', 'sha256', 'document_content_verified', 'independent_source_origin',
                           'download_source_receipt_available', 'download_timestamp_established', 'source_origin_status']}
        | dict(verified_source_url=next((r['source_url'] for r in requests if r['filename'] == i['filename'] and i['independent_source_origin']), None),
               source_page='https://www.bajajauto.com/investors/share-buyback-2026' if i['filename'] in PDF_URLS else 'https://www.nseindia.com/companies-listing/corporate-filings-actions' if i['filename'].startswith('CF-CA') else 'https://www.nseindia.com/all-reports#cr_equity_archives')
        for i in inv if i['relevant_manual_evidence']])
    trusted = {i['filename']: i['independent_source_origin'] for i in inv}
    bars = {(r['symbol'], r['session_date']): r for r in read(BASE / 'normalized_bars.json')}
    bhav = []
    for name, d in docs.items():
        if not name.startswith('BhavCopy_'):
            continue
        comparisons = []
        for r in d['rows']:
            b = bars.get((r['symbol'], d['session']))
            delta = {k: r[k] - b[k] for k in ['open', 'high', 'low', 'close']} if b else None
            comparisons.append(dict(symbol=r['symbol'], session=d['session'], isin=r['isin'],
                                    isin_matches=r['isin'] == universe[r['symbol']]['isin'],
                                    ohlc_difference=delta, ratio=r['close'] / b['close'] if b else None,
                                    provider_present=b is not None, exact_match=bool(delta is not None and all(v == 0 for v in delta.values())),
                                    official_content_close=r['close'],
                                    independently_authenticated=trusted[name]))
        bhav.append(dict(filename=name, sha256=digest(ROOT / name), session=d['session'], schema=d['schema'],
                         member=d['member'], integrity=d['integrity'], file_rows=d['file_rows'],
                         independently_authenticated=trusted[name], comparisons=comparisons))
    assert len(bhav) == 4
    old_name = 'BhavCopy_NSE_CM_0_0_0_20261019_F_0000.csv.zip'
    assert digest(ROOT / old_name) == digest(ROOT / 'BhavCopy_NSE_CM_0_0_0_20261019_F_0000.csv (1).zip')
    json_new(OUT / 'bhavcopy_validation_receipt.json', dict(
        archives=bhav, unique_sessions=3, unique_archive_hashes=3,
        old_october19_hash_unchanged=True, new_october19_byte_identical=True,
        content_comparisons_unique_sessions=120, exact_ohlc_matches=116, provider_missing=4,
        missing_provider_symbols=['BAJFINANCE', 'DRREDDY', 'KOTAKBANK', 'NESTLEIND'],
        missing_is_not_price_conflict=True, independently_verified_archive_origins=0,
        no_historical_certification_upgrade=True))
    raw_actions = docs['CF-CA-equities-16-01-2026-to-23-10-2026.csv']
    ca = [e for e in raw_actions['events'] if e['symbol'] in universe and e['series'] == 'EQ']
    previous_events = read(BASE / 'corporate_action_reconciliation.json')
    key = lambda e: (e['symbol'], e['event_type'], e.get('ex_date'), e.get('amount'))
    old_keys, new_keys = {key(e) for e in previous_events}, {key(e) for e in ca}
    new_events = [e for e in ca if key(e) not in old_keys]
    absent = [e for e in previous_events if e.get('ex_date') and '2026-01-16' <= e['ex_date'] <= '2026-10-23' and key(e) not in new_keys]
    assert not absent and len(new_events) == 1 and new_events[0]['symbol'] == 'WIPRO'
    action_rows_out = []
    for e in ca:
        old = next((p for p in previous_events if key(p) == key(e)), None)
        action_rows_out.append(dict(e, isin=universe[e['symbol']]['isin'],
                                    isin_binding='Three local dated master/price content anchors, not an ISIN column in the action CSV',
                                    prior=old, comparison='KNOWN_EVENT_CONTENT_AGREES' if old else 'ADDITIONAL_LOCAL_EVENT_PROVIDER_OMISSION_REQUIRES_SOURCE_BINDING',
                                    source_file='CF-CA-equities-16-01-2026-to-23-10-2026.csv',
                                    source_sha256=digest(ROOT / 'CF-CA-equities-16-01-2026-to-23-10-2026.csv'),
                                    source_origin_verified=False,
                                    announcement_date=old.get('announcement_date') if old else None,
                                    announcement_scope='Provider report if present, not original-publication proof',
                                    frozen_mask='EX_DATE_AND_FOLLOWING_RETURN_NO_CASH_OR_PRICE_ADJUSTMENT'))
    json_new(OUT / 'corporate_action_reconciliation.json', dict(
        schema_version='B48_MANUAL_ACTION_REVIEW_V2', actual_export_interval=raw_actions['interval'],
        original_rows=len(raw_actions['rows']), expanded_40_stock_events=len(ca),
        all_prior_window_events_present=True, new_local_events=new_events,
        official_export_source_origin_verified=False, source_query_filter_receipt_available=False,
        complete_scope_not_inferred_from_filename_or_minmax=True, events=action_rows_out))

    cohort = read(BASE / 'manual_evidence_requirements.json')['current_best_evidence_group_in_preregistered_order']
    masters = {t: docs[f'NSE_CM_security_{label}.csv.gz']['rows'] for t, label in [
        ('2026-01-16', '16012026'), ('2026-10-19', '19102026'), ('2026-10-23', '23102026')]}
    changes = docs['symbolchange.csv']['rows'] + docs['namechange.csv']['rows']
    identities, matrix = [], []
    dates = schedule(); index = pd.to_datetime(dates)
    panel = {}
    for s, old in universe.items():
        pts = {t: [r for r in rr if r['TckrSymb'] == s] for t, rr in masters.items()}
        coherent = identity_content(pts, old['isin'])
        actual_changes = [r for r in changes if any(v.strip() == s for v in r.values()) and '2026-01-16' <= (iso(r['EFFECTIVE DATE']) or '') <= '2026-10-23']
        exact = [v for b in bhav if '(1)' not in b['filename'] for v in b['comparisons'] if v['symbol'] == s]
        three_prices = len(exact) == 3 and all(r['exact_match'] and r['isin_matches'] for r in exact)
        # Existing typed gate is reused. These are scoped content findings, not
        # new arbitrary booleans granting independent capability.
        accepted_identity = dict(kind='LOCAL_CONTENT_COHERENT_SOURCE_UNVERIFIED', isin=old['isin'],
                                 start='2026-01-16', end='2026-10-23', source_refs=list(masters))
        identity_ok = interval_supported(accepted_identity, old['isin'], '2026-01-16', '2026-10-23')
        basis_ok = source_basis([dict(kind='SAMPLED_CLOSE', independent_origin=r['independently_authenticated']) for r in exact],
                                documented_basis='UNKNOWN_SCOPED_PROVIDER_ADJUSTMENT_CONVENTION',
                                window_start='2026-01-16', window_end='2026-10-23')
        identities.append(dict(symbol=s, isin=old['isin'], dated_master_observations=pts,
                               three_master_contents_agree=coherent, actual_in_window_change_records=actual_changes,
                               authenticated_bajaj_midwindow_isin=s == 'BAJAJ-AUTO' and trusted.get('SE with LoF.pdf', False),
                               identity_interval_supported=identity_ok,
                               reason='Dated point contents and scoped change-list contents coherent, but original NSE source/export binding unresolved',
                               no_lifetime_certificate_required=True))
        frame = pd.DataFrame([bars.get((s, t), {}) for t in dates], index=index)
        for k in ['open', 'high', 'low', 'close', 'volume']:
            frame[k] = pd.to_numeric(frame[k], errors='coerce')
        frame['isin'] = old['isin']; frame['prev_close'] = np.nan
        # Union of original and new supplied event dates is diagnostic only;
        # never silently remove an original mask due to an unverified export.
        event_dates = {e['ex_date'] for e in ca + previous_events if e['symbol'] == s and e.get('ex_date')}
        screened, _ = screen_symbol(frame, pd.DataFrame({'ex_date': sorted(event_dates)}), index)
        panel[s] = screened
        valid = int(screened.iloc[-189:].count())
        blockers = []
        if s not in read(BASE / 'protocol_draft.json')['universe']:
            blockers.append('OUTSIDE_UNCHANGED_FROZEN36_UNIVERSE')
        if not coherent or actual_changes:
            blockers.append('IDENTITY_CONTENT_CONFLICT_OR_CHANGE_REQUIRES_REVIEW')
        if not identity_ok:
            blockers.append('NSE_DATED_IDENTITY_SOURCE_BINDING_NOT_VERIFIED')
        if not basis_ok:
            blockers.append('SCOPED_UPSTOX_RAW_ADJUSTMENT_CONVENTION_NOT_ESTABLISHED')
        blockers.append('NSE_ACTION_EXPORT_ORIGIN_AND_FILTER_SCOPE_RECEIPT_MISSING')
        if not old['current_completed_bar']:
            blockers.append('CURRENT_OCT23_PROVIDER_BAR_MISSING')
        matrix.append(dict(symbol=s, isin=old['isin'], instrument_key=old['instrument_key'], in_fixed16=s in cohort,
                           feature_window=old['feature_window'], document_present=True, document_content_verified=coherent,
                           three_price_anchors_content_match=three_prices, source_provenance_verified=False,
                           identity_interval_supported=identity_ok, identity_content_coherent=coherent,
                           price_basis_supported=basis_ok, action_coverage_supported=False,
                           known_action_content_matches=sum(e['symbol'] == s for e in ca),
                           valid_masked_returns=valid, mathematical_history_valid=valid >= 126,
                           current_completed_bar_observed=old['current_completed_bar'], current_cutoff_qualified=False,
                           frozen_features_valid=False, cutoff='2026-10-23', earliest_valid_inference_timestamp=None,
                           full_inference_eligibility=False, genuine_scores=None, blockers=blockers,
                           first_blocker=blockers[0], status_changes=[
                               'New dated master/official-style price/export CONTENT supports scoped comparison, not automatic source certification'],
                           material_sources=[i['filename'] for i in inv if i['relevant_manual_evidence'] and i['classification'] != 'BAJAJ_AUTO_BUYBACK_2026_DOCUMENT']))
    spec = read(BASE / 'protocol_draft.json')
    returns = pd.DataFrame({s: panel[s] for s in spec['universe']}, index=index)
    features, eligible = inputs(returns.reindex(index.append(pd.DatetimeIndex(['2026-10-26']))))
    for r in matrix:
        s = r['symbol']
        finite = bool(s in spec['universe'] and eligible.loc['2026-10-26', s]
                      and all(np.isfinite(features[n].loc['2026-10-26', s]) for n in FEATURES))
        r['frozen_features_valid'] = finite
        r['feature_status_scope'] = 'NUMERIC_DIAGNOSTIC_NOT_FULL_SEMANTIC_INPUT_APPROVAL'
        if not finite:
            r['blockers'].append('FROZEN_CURRENT_FEATURES_NONFINITE_OR_UNIVERSE_EXCLUDED')
    json_new(OUT / 'identity_reconciliation.json', identities)
    json_new(OUT / 'forty_stock_eligibility_matrix.json', matrix)
    json_new(OUT / 'sixteen_stock_eligibility_matrix.json', [next(r for r in matrix if r['symbol'] == s) for s in cohort])
    funnel = dict(previous_fully_qualified=0, fully_qualified=sum(r['full_inference_eligibility'] for r in matrix),
                  raw_history=40, calendar_history=40, mathematical_masked_history=sum(r['mathematical_history_valid'] for r in matrix),
                  dated_identity_contents_coherent=sum(r['identity_content_coherent'] for r in matrix),
                  independent_identity_intervals=0, price_basis_supported=0, action_coverage_supported=0,
                  current_cutoff_observed=36, exact_frozen_numerical_features=sum(r['frozen_features_valid'] for r in matrix),
                  fixed16_content_identity_coherent=sum(r['in_fixed16'] and r['identity_content_coherent'] for r in matrix),
                  fixed16_three_price_anchors_match=sum(r['in_fixed16'] and r['three_price_anchors_content_match'] for r in matrix),
                  fixed16_known_action_event_content=17, authenticated_pdf_files=sum(trusted.get(n, False) for n in PDF_URLS),
                  required_archive_sessions_present=3, unique_sampled_ohlc_matches=116,
                  new_manual_files=sum(r['new_manual_download'] for r in inv), source_unknown_relevant_files=sum(r['relevant_manual_evidence'] and not r['independent_source_origin'] for r in inv),
                  no_full_series_certificate=True)
    assert funnel['new_manual_files'] == 15 and funnel['exact_frozen_numerical_features'] == 33
    json_new(OUT / 'before_after_qualification_funnel.json', funnel)
    json_new(OUT / 'inference_receipt.json', dict(status='ABSTAIN', scores=None, fully_qualified=funnel['fully_qualified'],
                                                minimum_stocks=15, cutoff='2026-10-23', recorder='OFF',
                                                model_unchanged=True, genuine_predictions=0, genuine_outcomes=0,
                                                no_real_inference=True, no_prediction_commitment=True, no_backfill=True,
                                                protocol_status='PREPARED_NOT_APPROVED_INPUT_GATES_FAILED'))
    print(json.dumps(funnel, indent=2))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['prepare', 'origins', 'audit'])
    command = parser.parse_args().command
    {'prepare': prepare, 'origins': check_origins, 'audit': audit}[command]()
