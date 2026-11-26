"""Additive AX2 source recovery. Reads the original project; writes only this workspace.

Run with the original project's Python environment and -B. No estimator, broker,
account service, recorder or production writer is imported or called.
"""
import ast
import csv
import hashlib
import importlib.util
import io
import json
import re
import shutil
import sys
import zipfile
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pandas as pd

WORK = Path(__file__).resolve().parents[2]
ORIGINAL = Path('/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW')
OUT = WORK / 'outputs/rama_x_ax2_official_recovery/v2'
DATA = WORK / 'research_data/rama_x_ax2_official_recovery/v2'
SPEC = 'outputs/rama_x_ax2/v1/experiment_specification.json'
CORE = 'research/rama_x_ax2/core.py'
RAW = 'research_data/free_sources/v1/normalized/raw_exchange_derived_EQ40.parquet'
PROVIDER = 'research_data/rama_x_ax2_evidence/v1/recovered_gap_content_18.csv'
GAPS = ('2017-10-19','2018-11-07','2019-10-27','2020-02-01','2020-11-14','2021-11-04','2022-10-24','2023-11-12')
HEADERS = ['SYMBOL','SERIES','OPEN','HIGH','LOW','CLOSE','LAST','PREVCLOSE','TOTTRDQTY','TOTTRDVAL','TIMESTAMP','TOTALTRADES','ISIN','']
FIELDS = {'OPEN':'open','HIGH':'high','LOW':'low','CLOSE':'close','LAST':'last','PREVCLOSE':'prev_close','TOTTRDQTY':'volume','TOTTRDVAL':'turnover','TOTALTRADES':'trades'}
SUPPORT = ('price_units_supported','volume_units_supported','identity_scope_supported','action_scope_supported','completion_supported')


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda: f.read(1048576), b''): h.update(b)
    return h.hexdigest()


def sha(b): return hashlib.sha256(b).hexdigest()
def read(p): return json.loads(Path(p).read_text())


def save(p, value):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('x') as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write('\n')


def table(p, rows):
    rows = list(rows)
    assert rows
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('x', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader(); w.writerows(rows)


def check(condition, code):
    if not condition: raise ValueError(code)


def isin_valid(s):
    if not re.fullmatch(r'IN[A-Z0-9]{9}[0-9]', s): return False
    digits = ''.join(str(int(c,36)) if c.isalpha() else c for c in s)
    return sum(n if i % 2 == 0 else (2*n//10+2*n%10) for i,n in enumerate(map(int,reversed(digits)))) % 10 == 0


def archive(blob, day, pilot):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        check(z.testzip() is None, 'ZIP_CRC')
        check(len(z.infolist()) == 1, 'SINGLE_CSV_MEMBER')
        member = z.infolist()[0]
        check(member.filename == 'cm'+pd.Timestamp(day).strftime('%d%b%Y').upper()+'bhav.csv', 'MEMBER_DATE')
        check(not member.flag_bits & 1 and member.file_size < 5000000, 'ZIP_LIMIT')
        body = z.read(member)
    reader = csv.DictReader(io.StringIO(body.decode('utf-8-sig')))
    check(reader.fieldnames == HEADERS, 'CSV_HEADER')
    rows = list(reader)
    check(all(set(r) == set(HEADERS) and r[''] in ('',' ') for r in rows), 'CSV_WIDTH')
    check({pd.to_datetime(r['TIMESTAMP'],format='%d-%b-%Y').strftime('%Y-%m-%d') for r in rows} == {day}, 'TRADING_DATE')
    chosen = [(i,r) for i,r in enumerate(rows,2) if r['SYMBOL'] in pilot and r['SERIES'] == 'EQ']
    check(Counter(r['SYMBOL'] for _,r in chosen) == Counter({s:1 for s in pilot}), 'EXACT_PILOT_EQ_UNIQUE')
    for _,r in chosen:
        o,h,l,c = [Decimal(r[k]) for k in ('OPEN','HIGH','LOW','CLOSE')]
        check(all(x.is_finite() and x > 0 for x in (o,h,l,c)), 'POSITIVE_OHLC')
        check(l <= min(o,c) <= max(o,c) <= h, 'OHLC_RANGE')
        for field in ('TOTTRDQTY','TOTALTRADES'):
            v = Decimal(r[field]); check(v.is_finite() and v > 0 and v == v.to_integral_value(), 'INTEGER_'+field)
        v = Decimal(r['TOTTRDVAL']); check(v.is_finite() and v > 0, 'POSITIVE_TURNOVER')
        check(isin_valid(r['ISIN']), 'ISIN_CHECKSUM')
    return chosen, dict(member=member.filename, csv_sha256=sha(body), crc32=member.CRC,
                       csv_bytes=len(body), total_source_rows=len(rows), headers=reader.fieldnames,
                       all_source_dates_verified=True, crc_verified=True)


def frozen_functions():
    """Execute the exact existing pure functions, without importing fit code."""
    source = (ORIGINAL/CORE).read_text()
    wanted = {'aware','availability_bound','qualified_observation'}
    nodes = [n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef) and n.name in wanted]
    check({n.name for n in nodes} == wanted, 'FROZEN_FUNCTION_SET')
    namespace = dict(pd=pd, SUPPORT=SUPPORT)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(ORIGINAL/CORE),'exec'), namespace)
    return namespace['qualified_observation']


def preservation():
    p = ORIGINAL/'outputs/rama_rank_candidate8_acceptance/v1/finish_acceptance.py'
    spec = importlib.util.spec_from_file_location('ax2_readonly_preservation',p)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    before = read(ORIGINAL/'outputs/rama_x_ax2_official_recovery/v1/before.json')
    result = module.preservation(before)
    c = read(ORIGINAL/'outputs/rama_rank_control_capture_repair/v1/candidate_recorder_OFF.json')
    check(c['mode'] == 'OFF' and c['paused'] and all(c.get(k) is None for k in ('design_approval','passive_approval','first_signal','review_ack')), 'RECORDER_OFF')
    result['latest_candidate_controls'] = c
    result['prior_preservation_baseline_sha256'] = digest(ORIGINAL/'outputs/rama_x_ax2_official_recovery/v1/before.json')
    return result


def input_copy(relative):
    source = ORIGINAL/relative; dest = DATA/'input_snapshots'/relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    with source.open('rb') as f, dest.open('xb') as g: shutil.copyfileobj(f,g)
    check(digest(source) == digest(dest), 'INPUT_COPY_HASH')
    return dict(original=str(source), snapshot=str(dest.relative_to(WORK)), sha256=digest(source))


def compare(p, r):
    fields = [f for f in ('open','high','low','close','volume') if Decimal(str(p[f])) != Decimal(str(r[f]))]
    identity = p.get('source_instrument_key','').split('|')[-1]
    if identity and identity != r['isin']: fields.append('isin')
    return dict(symbol=p['symbol'],session=p['session'],conflicting_fields=';'.join(fields),
                exact_ohlcv_match=not fields, provider_isin=identity,official_isin=r['isin'],
                **{'provider_'+f:p[f] for f in ('open','high','low','close','volume')},
                **{'official_'+f:r[f] for f in ('open','high','low','close','volume')},
                provider_volume_over_official=str(Decimal(str(p['volume']))/Decimal(str(r['volume']))),
                provider_observed_at=p.get('observed_at'), provider_source_file=p['source_file'],
                provider_source_sha256=p['source_sha256'], official_source_sha256=r['source_sha256'],
                resolution='KEEP_BOTH_SOURCE_VALUES; NO_INFERRED_RESCALING_OR_SUBSTITUTION')


def main():
    sys.dont_write_bytecode = True
    OUT.mkdir(parents=True, exist_ok=True); DATA.mkdir(parents=True, exist_ok=True)
    now = datetime.now(timezone.utc).isoformat()
    save(OUT/'preservation_before.json',preservation())
    # The pre-existing partial integration is another preserved input, never rewritten.
    bindings = {}
    for prefix in ('outputs/rama_x_ax1','outputs/rama_x_ax2','outputs/rama_x_ax2_evidence',
                   'outputs/rama_x_ax2_official_recovery','research_data/rama_x_ax2_official_recovery',
                   'research/rama_x_ax2','research/rama_x_ax1'):
        for p in (ORIGINAL/prefix).rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts: bindings[str(p.relative_to(ORIGINAL))] = digest(p)
    save(OUT/'preserved_research_before.json',bindings)
    spec = read(ORIGINAL/SPEC); pilot = spec['pilot']
    freeze = read(ORIGINAL/'outputs/rama_x_ax2/v1/freeze_receipt.json')
    check(digest(ORIGINAL/SPEC) == freeze['protocol_sha256'], 'FROZEN_SPEC_HASH')
    check(digest(ORIGINAL/'outputs/rama_x_ax2/v1/experiment_registry.json') == freeze['registry_sha256'], 'FROZEN_REGISTRY_HASH')
    snapshots = [input_copy(p) for p in (SPEC,CORE,RAW,PROVIDER,
        'outputs/rama_x_ax2/v1/freeze_receipt.json','outputs/rama_x_ax2/v1/experiment_registry.json',
        'outputs/rama_x_ax2/v1/pilot_gap_manifest.csv',
        'outputs/rama_x_ax2_evidence/v1/per_stock_per_date_qualification.csv',
        'research_data/free_sources/v1/actions/nse_2017_2023.parquet')]
    save(OUT/'input_manifest.json',snapshots)
    raw = pd.read_parquet(ORIGINAL/RAW); raw = raw[raw.symbol.isin(pilot)].copy()
    raw['session'] = pd.to_datetime(raw.date).dt.strftime('%Y-%m-%d')
    sessions = sorted(pd.read_csv(ORIGINAL/'outputs/rama_x_ax2_evidence/v1/per_stock_per_date_qualification.csv').session.unique())
    check(len(raw) == 27600 and len(sessions) == 1733 and not raw.duplicated(['symbol','session']).any(), 'ORIGINAL_PANEL_SHAPE')
    missing = {(s,d) for s in pilot for d in sessions} - set(zip(raw.symbol,raw.session))
    old_gaps = pd.read_csv(ORIGINAL/'outputs/rama_x_ax2/v1/pilot_gap_manifest.csv')
    check(missing == set(zip(old_gaps.symbol,old_gaps.session)) == {(s,d) for s in pilot for d in GAPS}, 'EXACT_128_GAP_KEYS')
    manifests, official = [], []
    for day in GAPS:
        stamp = pd.Timestamp(day); name = 'cm'+stamp.strftime('%d%b%Y').upper()+'bhav.csv.zip'
        original = ORIGINAL/'research_data/rama_x_ax2_official_recovery/v1/raw'/name
        dest = DATA/'raw'/name; dest.parent.mkdir(parents=True,exist_ok=True)
        with dest.open('xb') as f: f.write(original.read_bytes())
        check(digest(dest) == digest(original) == digest(WORK/'official-nse'/name), 'THREE_STAGED_COPIES_MATCH')
        rows,meta = archive(dest.read_bytes(),day,pilot)
        url = f'https://nsearchives.nseindia.com/content/historical/EQUITIES/{stamp.year}/{stamp.strftime("%b").upper()}/{name}'
        manifests.append(dict(session=day,archive=str(dest.relative_to(WORK)),sha256=digest(dest),bytes=dest.stat().st_size,
            **meta,expected_source_url=url, source_url_byte_match_confirmed=False,
            original_download_retrieval_at=None, original_download_retrieval_date=None,
            local_inspected_at=now, local_copied_at=now, original_publication_at=None,
            source_claim='OFFICIAL_NSE_USER_STATED; NSE_FORMAT_AND_STAGED_COPY_HASHES_VERIFIED',
            remote_verification='DIRECT_DNS_FAILURE; WEB_TOOL_INACCESSIBLE_NO_HTTP_STATUS_OR_BYTES',
            timestamp_policy='Local inspection/copy time, file mtime and ZIP member time do not establish download or historical publication'))
        for line,r in rows:
            official.append(dict(symbol=r['SYMBOL'],session=day,series=r['SERIES'],isin=r['ISIN'],
                **{v:r[k] for k,v in FIELDS.items()},source_kind='STAGED_NSE_CM_BHAVCOPY',
                source_file=str(dest.relative_to(WORK)),source_sha256=digest(dest),source_csv=meta['member'],
                source_csv_sha256=meta['csv_sha256'],csv_line=line,
                source_row_sha256=sha(json.dumps(r,sort_keys=True,separators=(',',':')).encode()),
                expected_source_url=url,original_download_retrieval_at='',local_inspected_at=now,
                original_publication_at='',historical_availability_qualified=False,analysis_admitted=False))
    check(len(official) == 128 and {(r['symbol'],r['session']) for r in official} == missing,'RECOVERED_KEYS')
    save(OUT/'archive_manifest.json',dict(inspected_at=now,archives=manifests,verified_archive_count=8,
        authenticated_remote_payloads=0,actual_original_download_date_known=False,
        original_publication_times_known=False,purchase_cost=0,cost_evidence='User statement; no purchase performed'))
    table(DATA/'official_source_rows_128.csv',official)
    bykey = {(r['symbol'],r['session']):r for r in official}
    provider = pd.read_csv(ORIGINAL/PROVIDER,keep_default_na=False).to_dict('records')
    provider_results = []
    for p in provider:
        check(digest(ORIGINAL/p['source_file']) == p['source_sha256'],'PROVIDER_RESPONSE_HASH')
        body = read(ORIGINAL/p['source_file'])
        matches = [c for c in body['data']['candles'] if c[0][:10] == p['session']]
        check(len(matches) == 1,'PROVIDER_CANDLE_UNIQUE')
        check(all(Decimal(str(matches[0][i])) == Decimal(str(p[f])) for i,f in enumerate(('open','high','low','close','volume'),1)),'PROVIDER_CANDLE_CONTENT')
        provider_results.append(compare(p,bykey[(p['symbol'],p['session'])]))
    check(len(provider_results) == 18,'PROVIDER18')
    table(OUT/'provider_reconciliation_18.csv',provider_results)
    split = pd.read_csv(ORIGINAL/'outputs/rama_x_ax2_official_recovery/v1/dated_split_identity_evidence.csv',keep_default_na=False).to_dict('records')
    # A split changes trading units on ex-date; raw reported ISIN can lag a day.
    def segment(s,d,isin):
        dates = [e['ex_date'] for e in split if e['symbol'] == s and e['ex_date'] <= d]
        return s+'|'+isin+'|UNIT_ERA_'+(max(dates) if dates else 'BEFORE_DOCUMENTED_SPLITS')
    panel = []
    for r in raw.to_dict('records'):
        panel.append(dict(symbol=r['symbol'],session=r['session'],series=r['series'],isin=r['isin'],
            **{f:r[f] for f in FIELDS.values()},source_kind='PRESERVED_ANNUAL_EXCHANGE_DERIVED',
            source_file=r['source_file'],source_sha256=r['source_sha256'],source_csv='',source_csv_sha256='',csv_line='',
            source_row_sha256='',expected_source_url='',original_download_retrieval_at='',local_inspected_at=now,
            original_publication_at='',historical_availability_qualified=False,analysis_admitted=False))
    panel.extend(official)
    for r in panel: r['observed_unit_segment'] = segment(r['symbol'],r['session'],r['isin'])
    panel.sort(key=lambda r:(r['session'],pilot.index(r['symbol'])))
    check(len(panel) == 27728 and len({(r['symbol'],r['session']) for r in panel}) == 27728,'COMPLETE_CONTENT_GRID')
    table(DATA/'source_recovery_fact_panel_27728.csv',panel)
    gaps = []
    for r in official:
        q = raw[raw.symbol == r['symbol']].sort_values('session')
        prev = q[q.session < r['session']].iloc[-1]; nxt = q[q.session > r['session']].iloc[0]
        gaps.append(dict(**r,previous_session=prev.session,previous_isin=prev['isin'],next_session=nxt.session,next_isin=nxt['isin'],
            adjacent_identity_matches=prev['isin'] == r['isin'] == nxt['isin'],original_gap_key_verified=True,
            previous_provider_content=any(p['symbol'] == r['symbol'] and p['session'] == r['session'] for p in provider)))
    check(all(r['adjacent_identity_matches'] for r in gaps),'GAP_ADJACENT_IDENTITIES')
    table(OUT/'gap_reconciliation_128.csv',gaps)
    # Every annual file is bound back to the derived panel, not assumed from its name.
    annual = []
    for filename, expected in raw.groupby('source_file'):
        p = Path(filename); check(set(expected.source_sha256) == {digest(p)},'ANNUAL_HASH')
        d = pd.read_parquet(p); d['session'] = pd.to_datetime(d.date).dt.strftime('%Y-%m-%d')
        absent = d[d.session.isin(GAPS)]
        q = d[d.symbol.isin(pilot) & d.series.eq('EQ')]
        lhs = expected.sort_values(['symbol','session']); rhs = q.sort_values(['symbol','session'])
        check(list(zip(lhs.symbol,lhs.session)) == list(zip(rhs.symbol,rhs.session)),'ANNUAL_ROW_KEYS')
        for f in (*FIELDS.values(),'isin'):
            check(list(lhs[f]) == list(rhs[f]),'ANNUAL_FIELD_'+f)
        annual.append(dict(path=str(p),sha256=digest(p),rows=len(d),pilot_rows=len(q),gap_rows_all_symbols_all_series=len(absent),all_pilot_source_fields_exact=True))
    save(OUT/'annual_source_reconciliation.json',annual)
    # Compare overlapping original gap keys across all relevant existing daily panels.
    inventory, overlaps = [], []
    patterns = ['research_data/free_sources/v*/normalized/*.parquet',
                'research_data/free_sources/v*/normalized/EQ40/*.parquet',
                'research_data/normalized/daily/aswinv90/*.parquet',
                'research_data/raw/indian_daily/NSE/*.parquet']
    paths = sorted({p for pattern in patterns for p in ORIGINAL.glob(pattern)})
    for p in paths:
        d = pd.read_parquet(p); columns = list(d); eligible = 'date' in d or isinstance(d.index,pd.DatetimeIndex)
        n_overlap = 0
        if eligible:
            dates = pd.to_datetime(d['date'] if 'date' in d else d.index).strftime('%Y-%m-%d') if 'date' not in d else pd.to_datetime(d.date).dt.strftime('%Y-%m-%d')
            date_values = list(dates); mask = [day in GAPS for day in date_values]
            q = d.iloc[[i for i,v in enumerate(mask) if v]].copy()
            q['_session'] = [day for day in date_values if day in GAPS]
            for r in q.to_dict('records'):
                symbol = r.get('symbol')
                if symbol not in pilot:
                    candidate = p.stem.removesuffix('_NS')
                    symbol = candidate if candidate in pilot else None
                if symbol:
                    official_row = bykey[(symbol,r['_session'])]
                    fields = [f for f in ('open','high','low','close','volume') if f in r and pd.notna(r[f])]
                    changed = [f for f in fields if Decimal(str(r[f])) != Decimal(str(official_row[f]))]
                    n_overlap += 1
                    overlaps.append(dict(panel=str(p.relative_to(ORIGINAL)),symbol=symbol,session=r['_session'],
                        comparable_fields=';'.join(fields),conflicting_fields=';'.join(changed),
                        existing_values=json.dumps({f:r[f] for f in fields},sort_keys=True),
                        official_values=json.dumps({f:official_row[f] for f in fields},sort_keys=True),
                        basis_policy='SOURCE_COMPARISON_ONLY; ADJUSTED_AND_RETURN_PANELS_NOT_RAW_SUBSTITUTES'))
                elif any(s in r for s in pilot):
                    for s in pilot:
                        if s in r and pd.notna(r[s]):
                            n_overlap += 1
                            overlaps.append(dict(panel=str(p.relative_to(ORIGINAL)),symbol=s,session=r['_session'],
                                comparable_fields='',conflicting_fields='',existing_values=str(r[s]),official_values='',
                                basis_policy='DERIVED_RETURN_NOT_COMPARABLE_TO_RAW_OHLCV'))
        inventory.append(dict(panel=str(p.relative_to(ORIGINAL)),sha256=digest(p),rows=len(d),columns=columns,
                              exact_gap_overlap_observations=n_overlap,modified=False))
    save(OUT/'existing_panel_inventory.json',inventory)
    if overlaps: table(OUT/'existing_panel_gap_comparisons.csv',overlaps)
    actions = pd.read_parquet(ORIGINAL/'research_data/free_sources/v1/actions/nse_2017_2023.parquet')
    actions = actions[actions.symbol.isin(pilot)]
    rawindex = raw.set_index(['symbol','session']); action_comparisons = []
    for r in actions.to_dict('records'):
        day = str(pd.Timestamp(r['ex_date']).date()); key = (r['symbol'],day)
        if key in rawindex.index:
            bar = rawindex.loc[key]
            action_comparisons.append(dict(symbol=r['symbol'],ex_date=day,action_type=r['type'],
                action_isin=r['isin'],quote_isin=bar['isin'],identity_matches=r['isin'] == bar['isin'],
                action_source_sha256=r['source_sha256'],quote_source_sha256=bar.source_sha256,
                policy='PRESERVE_POSITIVE_ACTION; ACTION_ISIN_NOT_A_DATED_SECURITY_MASTER'))
    table(OUT/'action_identity_conflicts.csv',action_comparisons)
    table(OUT/'split_identity_evidence.csv',split)
    checker = frozen_functions(); qualified = []
    reasons = 'AVAILABILITY_VERSION_MISSING;IDENTITY_EFFECTIVE_SCOPE_UNQUALIFIED;PRICE_VOLUME_UNIT_CONTINUITY_UNQUALIFIED;COMPLETE_ACTION_SCOPE_MISSING;COMPLETION_AVAILABILITY_SCOPE_UNQUALIFIED'
    for r in panel:
        i = sessions.index(r['session'])
        # Existing evidence has no historical version bound or completion certificate.
        evidence = dict(observed_at=now,completed_at=None,source_hash_verified=True,**{k:False for k in SUPPORT})
        cutoff = (pd.Timestamp(sessions[i+1],tz='Asia/Kolkata')+pd.Timedelta(hours=9,minutes=15)).isoformat() if i+1 < len(sessions) else None
        ok = checker(evidence,cutoff)
        check(not ok,'UNEXPECTED_HISTORICAL_QUALIFICATION')
        qualified.append(dict(symbol=r['symbol'],session=r['session'],source_content_present=True,
            source_row_identity_checksum_verified=isin_valid(r['isin']),historical_availability_qualified=False,
            correction_scope_complete=False,identity_continuity_qualified=False,volume_units_qualified=False,
            completion_supported=False,frozen_qualified_observation=ok,cutoff=cutoff or '',
            analytical_feature_admitted=False,outcome_admitted=False,reason_codes=reasons))
    table(OUT/'per_stock_date_qualification_27728.csv',qualified)
    table(OUT/'pilot16_qualification.csv',[dict(symbol=s,content_rows=1733,original_gaps=8,new_archive_rows=8,
        missing_content_rows=0,historical_qualified_rows=0,feature_qualified_rows=0,reason_codes=reasons) for s in pilot])
    result = dict(decision='SOURCE_CONTENT_RECOVERED_HISTORICAL_EXPERIMENT_BLOCKED',inspected_at=now,
        original_project=str(ORIGINAL),isolated_workspace=str(WORK),original_project_written=False,
        archive_count=8,recovered_original_positions=128,previous_provider_positions=18,net_new_content_positions=110,
        provider_exact_matches=sum(r['exact_ohlcv_match'] for r in provider_results),
        provider_conflicts=sum(not r['exact_ohlcv_match'] for r in provider_results),remaining_content_gaps=0,
        source_panel_rows=len(panel),source_transport_authenticated=False,original_download_date_known=False,
        historical_qualified_rows=sum(r['frozen_qualified_observation'] for r in qualified),qualified_pilot_symbols=0,
        action_records=len(actions),action_identity_comparisons=len(action_comparisons),
        action_identity_conflicts=sum(not r['identity_matches'] for r in action_comparisons),
        panels_inspected=len(inventory),overlap_comparisons=len(overlaps),
        frozen_specification_sha256=digest(ORIGINAL/SPEC),frozen_core_sha256=digest(ORIGINAL/CORE),
        frozen_protocol_hash=freeze['protocol_hash'],failed_frozen_gates=reasons.split(';'),
        B2_market_fits=0,V1_market_fits=0,out_of_sample_predictions=0,incremental_IC=None,confidence_interval=None,
        no_alpha_claim=True,unit_adjustments_applied=0,source_rows_overwritten=0,
        smallest_exact_blocker='No contemporaneous source version or documented historical availability upper bound for an adequate fixed16 chronological training/evaluation interval. A later download or dated trading-session record cannot substitute. Complete dated action/identity/unit and completion scope also remain unsupported.',
        acquisition_scope='One adequate predefined 16-name interval may suffice; do not demand blanket reacquisition of all 2017-2023. Minimum 190-close warmup, 126 valid training dates, 15 matched labels/date, 21 compatible volume slots, 20 explicit outcome intervals; frozen folds unchanged.',
        model_execution='NOT_RUN_MANDATORY_GATES_FAILED',boundaries='Frozen Ridge unchanged; genuine ledger unchanged; recorder OFF; protocol unapproved; no genuine signals/outcomes; no trading')
    save(OUT/'qualification_result.json',result)
    print(json.dumps(result,indent=2))


if __name__ == '__main__': main()
