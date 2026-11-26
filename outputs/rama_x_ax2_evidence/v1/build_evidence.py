"""Bounded local acquisition and qualification; never invokes an estimator.

Only writes new AX2 evidence/staging outputs. Original panels and protocol stay
unchanged. Public-source notes are structured observations, not PDF-byte copies.
"""
import csv
import hashlib
import io
import json
import math
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
STAGE = ROOT/'research_data/rama_x_ax2_evidence/v1'
sys.path.insert(0, str(ROOT))


def read(path):
    return json.loads((ROOT/path).read_text())


def digest(path):
    h = hashlib.sha256()
    with (ROOT/path).open('rb') as stream:
        for b in iter(lambda: stream.read(1048576), b''):
            h.update(b)
    return h.hexdigest()


def save(path, value):
    with path.open('x') as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write('\n')


def table(path, rows):
    assert rows
    with path.open('x', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def main():
    from research.rama_x_ax2.core import PILOT, GAPS
    from research.nse_direct_a35.data import FreeSourceStore
    from research.nse_direct_a35 import CAPABILITY
    captured = datetime.now(timezone.utc).isoformat()
    docs = [
        ('cal2017', 'https://nsearchives.nseindia.com/content/circulars/CMTR33746.pdf', 'NSE CMTR33746, 2016-12-05', '2017-10-19 Muhurat session explicitly excepted from normal holiday closure; exact session timetable is not given.', 'NSE notice'),
        ('cal2018', 'https://www.cse-india.com/upload/cse_notice/Muhurat_Trading_Session_on_account_of_Diwali1.htm', 'CSE notice, 2018-10-30', '2018-11-07 NSE cash settlement 2018211 and Muhurat trading schedule are specified by CSE.', 'Other exchange notice naming NSE cash settlement; NSE CMTR39216 itself inaccessible'),
        ('cal2019', 'https://nsearchives.nseindia.com/content/circulars/CMTR39612.pdf', 'NSE CMTR39612, 2018-12-07', '2019-10-27 has an explicit Muhurat trading exception, despite falling on Sunday.', 'NSE notice'),
        ('budget2020', 'https://nsearchives.nseindia.com/corporate/SUPPETRO_16032020140431_Supreme.pdf', 'Supreme Petrochem announcement, section 9.2, PDF page index 2', 'Issuer reports NSE closing-price high 180.35 and 14559 shares on 2020-02-01. This corroborates actual NSE trading; it supplies no pilot-stock price certificate.', 'NSE-hosted issuer primary evidence; CMTR43290 inaccessible'),
        ('cal2020', 'https://nsearchives.nseindia.com/content/circulars/CMTR46230.pdf', 'NSE CMTR46230, 2020-11-02', '2020-11-14 live Muhurat session: normal market 18:15–19:15 and closing session 19:25–19:35 IST.', 'NSE notice'),
        ('cal2021', 'https://archives.nseindia.com/content/circulars/CMTR50050.pdf', 'NSE CMTR50050, 2021-10-21', '2021-11-04 live Muhurat session: normal market 18:15–19:15 and closing session 19:25–19:35 IST.', 'NSE notice'),
        ('cal2022', 'https://archives.nseindia.com/content/circulars/CMTR54023.pdf', 'NSE CMTR54023, 2022-10-11', '2022-10-24 live Muhurat session: normal market 18:15–19:15 and closing session 19:25–19:35 IST.', 'NSE notice'),
        ('cal2023', 'https://nsearchives.nseindia.com/content/circulars/CMTR59124.pdf', 'NSE CMTR59124, 2023-10-27', '2023-11-12 live Muhurat session: normal market 18:15–19:15 and closing session 19:25–19:35 IST.', 'NSE notice'),
        ('reports', 'https://www.nseindia.com/all-reports', 'NSE All Reports / historical Capital Market reports', 'Historical selector includes legacy CM bhavcopy and delivery reports. Legacy CM bhavcopy was discontinued from 2024-07-08; historical 2017–2023 requests use the legacy report type.', 'Verified UI route, not a successful payload download'),
        ('data_dictionary', 'https://archives.nseindia.com/content/press/Data_details_CM.pdf', 'NSE historical CM data specification, pages 0–1', 'Bhavcopy defines official closing price and traded quantity as number of shares. Separate masters describe symbol, series and ISIN. This general specification does not certify the provider panel transformation or original release versions.', 'Official schema, older layout examples; not full 2017–2023 vintage proof'),
        ('subscription', 'https://www.nseindia.com/static/market-data/eod-historical-data-subscription', 'NSE EOD / Historical data information', 'NSE offers historical CM data and technical specifications. The page lists marketdata@nse.co.in for requirements. No subscription, contact, credential or purchase was performed.', 'Verified authoritative acquisition contact and product route; delivery contents/version guarantee must be confirmed'),
        ('provider', 'https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/', 'Upstox historical candle V3 documentation', 'Documents historical-candle path parameters, OHLC and volume fields. Does not establish that an archived 2026 response version was available at a 2017–2023 cutoff or certify unadjusted share-unit continuity.', 'Provider schema only; no authenticated API call made'),
        ('actions', 'https://www.nseindia.com/companies-listing/corporate-filings-actions', 'NSE listed-company corporate actions', 'Public table includes purpose, face value, ex-date and record date. A current export alone is not a complete historical announcement/revision record.', 'Verified route, not a new historical action export'),
        ('announcements', 'https://www.nseindia.com/companies-listing/corporate-filings-announcements', 'NSE listed-company announcements', 'The public interface exposes exchange broadcast date/time and custom date searches. Exact historical filing bytes and their revision/dissemination records still have to be acquired.', 'Verified timestamp-bearing acquisition route; no historical filing coverage claimed'),
        ('security_masters', 'https://www.nseindia.com/static/market-data/securities-available-for-trading', 'NSE securities and symbol/name changes', 'Lists equity securities and symbol/name change downloads. Current membership cannot substitute for dated historical ISIN and unit continuity.', 'Verified route; current master not a historical certificate'),
    ]
    sources = []
    for key, url, title, fact, scope in docs:
        note = dict(id=key, source_url=url, title=title, accessed_at=captured, retrieval_method='web.run HTTPS official/issuer text inspection',
                    status='WEB_TEXT_INSPECTED', observation=fact, scope=scope, original_response_bytes_saved=False,
                    capture_kind='STRUCTURED_PARAPHRASE_NOT_ORIGINAL_SOURCE_BYTES', qualifies_historical_OHLCV=False)
        path = STAGE/(key+'.json')
        save(path, note)
        sources.append(dict(id=key, url=url, capture_file=str(path.relative_to(ROOT)), capture_sha256=digest(path),
                            original_file_sha256=None, original_file_sha256_reason='Remote tool exposed text, not original bytes'))
    failures = [dict(url=url, status='WEB_TOOL_INACCESSIBLE_NO_PAYLOAD', http_status_not_known=True) for url in [
        'https://nsearchives.nseindia.com/content/circulars/CMTR39216.pdf',
        'https://nsearchives.nseindia.com/content/circulars/CMTR43290.pdf',
        'https://archives.nseindia.com/content/circulars/CMTR43290.pdf',
        'https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/NOV/cm12NOV2023bhav.csv.zip',
        'https://archives.nseindia.com/products/content/sec_bhavdata_full_12112023.csv']]
    save(OUT/'source_provenance_manifest.json', dict(accessed_at=captured, sources=sources, failed_retrievals=failures,
         direct_download_probe=read('research_data/rama_x_ax2_evidence/v1/network_probe.json'), public_payload_downloads=0,
         archive_link_claim='The attempted payload URLs are unsuccessful probes, never asserted to be verified download links. Use verified historical UI and exact report identifiers.',
         no_access_control_bypass=True, no_bulk_download=True, source_terms='No source rights upgraded; original private-use restrictions retained; no report redistribution or external communication'))

    manifest_names = ['outputs/b4/v1/acquisition.json', 'outputs/b4_2/v1/acquisition.json', 'outputs/b4_2/v2/acquisition.json']
    candidates = []
    source_receipts = {}
    for name in manifest_names:
        value = read(name)
        records = value if isinstance(value, list) else value['files']
        for item in records:
            if item.get('kind') != 'daily' or item.get('http_status') != 200 or not item.get('path'):
                continue
            assert digest(item['path']) == item['sha256']
            body = read(item['path'])
            assert body['status'] == 'success'
            source_receipts.setdefault(item['path'], dict(item, manifest_file=name, manifest_sha256=digest(name)))
    for path, receipt in source_receipts.items():
        if receipt['symbol'] not in PILOT:
            continue
        for candle in read(path)['data']['candles']:
            date = candle[0][:10]
            if date not in GAPS:
                continue
            o,h,l,c = map(float, candle[1:5])
            v = float(candle[5])
            assert all(math.isfinite(x) and x>0 for x in [o,h,l,c,v]) and l<=min(o,c)<=max(o,c)<=h and v.is_integer()
            candidates.append(dict(symbol=receipt['symbol'], session=date, open=o, high=h, low=l, close=c, volume=int(v),
                source_file=path, source_sha256=receipt['sha256'], source_url=receipt['url'], observed_at=receipt['retrieved_at'],
                original_manifest=receipt['manifest_file'], original_manifest_sha256=receipt['manifest_sha256'],
                historical_availability_qualified=False, historical_gap_isin_confirmed=False,
                unit_continuity_qualified=False, source_instrument_key=receipt.get('instrument_key', ''),
                new_content_recovery=receipt['symbol']=='HDFCBANK'))
    table(STAGE/'all_gap_source_observations.csv', candidates)
    grouped = defaultdict(list)
    for row in candidates:
        grouped[(row['symbol'], row['session'])].append(row)
    recovered = []
    conflicts = []
    for key, versions in sorted(grouped.items()):
        signatures = {tuple(v[k] for k in ['open','high','low','close','volume']) for v in versions}
        if len(signatures)>1:
            conflicts.append(dict(symbol=key[0], session=key[1], versions=versions))
        chosen = min(versions, key=lambda v:v['observed_at']).copy()
        chosen['source_versions_agree'] = len(signatures)==1
        chosen['authenticated_local_versions'] = len(versions)
        recovered.append(chosen)
    assert len(recovered)==18 and sum(r['new_content_recovery'] for r in recovered)==6
    table(STAGE/'recovered_gap_content_18.csv', recovered)
    save(STAGE/'local_source_inventory.json', dict(manifest_hashes={p:digest(p) for p in manifest_names},
         authenticated_response_receipts=list(source_receipts.values()), source_version_conflicts=conflicts,
         old_AX2_recovery_scope='Only b4_2/v2 acquisition list; omitted earlier successful HDFCBANK response',
         existing_AX2_outputs_unchanged=True, recovered_unique_pilot_rows=18, newly_identified_unique_rows=6))

    raw_path='research_data/free_sources/v1/normalized/raw_exchange_derived_EQ40.parquet'
    raw=pd.read_parquet(ROOT/raw_path)
    raw['date']=pd.to_datetime(raw.date)
    raw=raw[raw.symbol.isin(PILOT)]
    assert len(raw)==27600 and not raw.duplicated(['date','symbol']).any()
    original=raw.set_index(['date','symbol'])
    store=FreeSourceStore()
    returns=store.load_returns(capability=CAPABILITY, as_of='2023-12-31')[list(PILOT)]
    sessions=returns.index
    assert len(sessions)==1733 and list(PILOT)==read('outputs/rama_x_ax2/v1/experiment_specification.json')['pilot']
    actions_path='research_data/free_sources/v1/actions/nse_2017_2023.parquet'
    actions=pd.read_parquet(ROOT/actions_path)
    actions['ex_date']=pd.to_datetime(actions.ex_date, errors='coerce')
    actions=actions[actions.symbol.isin(PILOT)]
    assert len(actions)==150
    action_dates=Counter((r.symbol,str(r.ex_date.date())) for r in actions.itertuples() if pd.notna(r.ex_date))
    transition=pd.read_csv(ROOT/'outputs/rama_x_ax2/v1/observed_identity_transitions.csv')
    transition_keys=set(zip(transition.symbol,transition.effective_observed_session))
    gapmap={(r['symbol'],r['session']):r for r in recovered}
    diag=[]
    source_ids=['cal2017','cal2018','cal2019','budget2020','cal2020','cal2021','cal2022','cal2023']
    for date, source_id in zip(GAPS,source_ids):
        count=sum(r['session']==date for r in recovered)
        diag.append(dict(session=date, classification='GENUINE_SESSION_WITH_MISSING_UPSTREAM_CONTENT',
            session_kind='BUDGET_SATURDAY' if date=='2020-02-01' else 'MUHURAT_SPECIAL', authoritative_source_id=source_id,
            annual_all_symbols_all_series_rows=0, original_pilot_missing=16, recovered_content=count,
            remaining_content_missing=16-count, verified_non_session=False,
            source_collection_cause='Whole-day absence in annual snapshot; publisher XBOM filter is plausible, exact ETL stage not proved',
            individual_stock_trading='Known only where authenticated content exists; no inference that every stock necessarily traded',
            historical_price_availability_qualified=False))
    table(OUT/'eight_session_diagnosis.csv',diag)
    oldgaps=pd.read_csv(ROOT/'outputs/rama_x_ax2/v1/pilot_gap_manifest.csv').to_dict('records')
    gaps=[]
    for row in oldgaps:
        rec=gapmap.get((row['symbol'],row['session']))
        gaps.append(dict(symbol=row['symbol'],session=row['session'],classification='GENUINE_SESSION_WITH_MISSING_UPSTREAM_CONTENT',
            old_content_recovered=bool(row['archive_content_recovered']),content_now_recovered=rec is not None,
            new_recovery=bool(rec and rec['new_content_recovery']),expected_archive_identifier=row['expected_archive'],
            source_file=rec['source_file'] if rec else '',source_sha256=rec['source_sha256'] if rec else '',
            actual_observed_at=rec['observed_at'] if rec else '',historical_availability_qualified=False,
            exact_historical_isin_confirmed=False,reason_codes='AVAILABILITY_VERSION_MISSING;IDENTITY_UNIT_ACTION_SCOPE_UNQUALIFIED'+('' if rec else ';MISSING_OHLCV_CONTENT')))
    table(OUT/'pilot_gap_qualification_128.csv',gaps)
    table(OUT/'still_missing_payloads_110.csv',[r for r in gaps if not r['content_now_recovered']])

    # Small existing-file corroboration: no new downloads and no historical
    # observation time is assigned to these manually supplied archive bytes.
    corroboration=[]
    for name in ['cm16JAN2023bhav.csv.zip','cm14JUN2023bhav.csv.zip','cm15JUN2023bhav.csv.zip','cm16JUN2023bhav.csv.zip']:
        with zipfile.ZipFile(ROOT/name) as z:
            assert z.testzip() is None
            member=z.namelist()[0]
            for r in csv.DictReader(io.StringIO(z.read(member).decode())):
                if r['SERIES']!='EQ' or r['SYMBOL'] not in PILOT:
                    continue
                date=pd.to_datetime(r['TIMESTAMP'],format='%d-%b-%Y')
                other=original.loc[(date,r['SYMBOL'])]
                match=all(abs(float(r[k])-float(other[n]))<1e-8 for k,n in [('OPEN','open'),('HIGH','high'),('LOW','low'),('CLOSE','close'),('TOTTRDQTY','volume')]) and r['ISIN']==other['isin']
                corroboration.append(dict(symbol=r['SYMBOL'],session=str(date.date()),archive=name,archive_sha256=digest(name),
                    internal_member=member,OHLC_volume_ISIN_match=match,historical_observation_time_proved=False,
                    scope='Original locally supplied archive content corroboration; hash/integrity is not standalone origin or vintage proof'))
    table(OUT/'local_archive_corroboration.csv',corroboration)

    rows=[]
    per_stock=[]
    common=['AVAILABILITY_VERSION_MISSING','IDENTITY_EFFECTIVE_SCOPE_UNQUALIFIED','PRICE_VOLUME_UNIT_CONTINUITY_UNQUALIFIED',
            'COMPLETE_ACTION_SCOPE_MISSING','COMPLETION_AVAILABILITY_SCOPE_UNQUALIFIED']
    for symbol in PILOT:
        present=[]
        for day in sessions:
            present.append((day,symbol) in original.index or (symbol,str(day.date())) in gapmap)
        for i,day in enumerate(sessions):
            date=str(day.date());key=(day,symbol);rec=gapmap.get((symbol,date));r=original.loc[key] if key in original.index else None
            codes=list(common)
            if not present[i]:codes.append('MISSING_OHLCV_CONTENT')
            if i<190:codes.append('WARMUP_190_CLOSES_NOT_REACHED')
            elif not all(present[i-190:i]):codes.append('MISSING_CONTENT_IN_190_CLOSE_LOOKBACK')
            if i<21 or not all(present[max(0,i-21):i]):codes.append('VOLUME_21_SLOT_CONTENT_WINDOW_INCOMPLETE')
            if (symbol,date) in transition_keys:codes.append('OBSERVED_ISIN_TRANSITION_REQUIRES_EFFECTIVE_UNIT_PROOF')
            if action_dates[(symbol,date)]:codes.append('RETROSPECTIVE_ACTION_ON_SESSION_NOT_PIT_FEATURE_EVIDENCE')
            if i+19>=len(sessions):codes.append('OUTCOME_20_SESSION_ENDPOINT_OUTSIDE_PANEL')
            elif not all(present[max(0,i-1):i+20]):codes.append('OUTCOME_20_SESSION_CONTENT_GAP')
            rows.append(dict(symbol=symbol,session=date,existing_annual_content=r is not None,recovered_gap_content=rec is not None,
                reported_historical_ISIN=str(r['isin']) if r is not None else '',actual_source_observed_at=rec['observed_at'] if rec else '',
                known_retrospective_action_records=action_dates[(symbol,date)],historical_availability_qualified=False,
                feature_qualified=False,outcome_qualified=False,reason_codes=';'.join(codes)))
        subset=[r for r in gaps if r['symbol']==symbol]
        prior=pd.read_csv(ROOT/'outputs/rama_x_ax2/v1/pilot_qualification.csv').set_index('symbol').loc[symbol]
        per_stock.append(dict(symbol=symbol,expected_sessions=len(sessions),original_raw_rows=int(prior.actual_raw_rows),
            gap_content_recovered=sum(r['content_now_recovered'] for r in subset),gap_payloads_missing=sum(not r['content_now_recovered'] for r in subset),
            source_identity_transitions=int(prior.source_identity_changes),raw_ISIN_values=prior.raw_ISIN_values,retrospective_actions=int(prior.action_records),
            archive_corroboration_rows=sum(r['symbol']==symbol for r in corroboration),
            historical_qualified_rows=0,feature_qualified_dates=0,outcome_qualified_dates=0,reason_codes=';'.join(common)))
    assert len(rows)==27728
    table(OUT/'per_stock_per_date_qualification.csv',rows)
    table(OUT/'pilot16_qualification.csv',per_stock)
    spec_path='outputs/rama_x_ax2/v1/experiment_specification.json'
    spec=read(spec_path);assert spec['input_gate_passed'] is False
    assert not read('outputs/rama_x_ax2/v1/execution_receipt.json')['B2_trained']
    result=dict(scientific_verdict='BLOCKED_BY_EXACT_DATA_REQUIREMENTS',pilot=list(PILOT),sessions=1733,per_stock_date_rows=27728,
        original_raw_rows=27600,old_recovered_gap_rows=12,additional_locally_recovered_rows=6,total_recovered_gap_rows=18,
        remaining_missing_gap_rows=110,recovered_by_symbol=dict(Counter(r['symbol'] for r in recovered)),
        all_gap_source_versions_agree=not conflicts,archive_corroboration_rows=len(corroboration),archive_exact_matches=sum(r['OHLC_volume_ISIN_match'] for r in corroboration),
        calendar_genuine_sessions=8,calendar_verified_non_sessions=0,qualified_pilot_symbols=0,historical_qualified_rows=0,
        B2_executed=False,V1_executed=False,market_model_fits=0,out_of_sample_predictions=0,incremental_IC=None,dependence_aware_CI=None,net_cost_result=None,
        retained_AX2_tests=37,retained_tests_not_rerun=True,experiment_specification_sha256=digest(spec_path),
        source_panel_sha256=digest(raw_path),source_action_sha256=digest(actions_path),
        survivor_selection='Predefined surviving 16 names; not historical full-NSE membership; prior exposed periods remain exposed',
        essential_failed_gates=common,publication_bound_policy='Historical direct observation OR documented conservative bound tied to contemporaneous source version/revision policy; original download timestamp not intrinsically required',
        fitting_policy='No model construction or fit called. No source substitution, imputation, gate change or alternative pilot selected.',
        next_action='Submit prepared ACQUISITION_REQUEST.txt to the verified NSE historical-data requirements contact, asking first for original-release/revision availability certification for the frozen 16-stock 2017–2023 CM panel and the eight missing report identifiers, with dated ISIN/unit/action scope.')
    save(OUT/'qualification_result.json',result)
    save(OUT/'acquisition_manifest.json',dict(verified_source_routes=sources,exact_payload_requests='still_missing_payloads_110.csv',
        exact_historical_scope_requests='per_stock_per_date_qualification.csv',content_observations='research_data/rama_x_ax2_evidence/v1/recovered_gap_content_18.csv',
        missing_content_rows=110,missing_historical_availability_bindings=27728,required_release_evidence=['original release/version identifier or hash','actual observation or documented conservative availability upper bound','revision/correction policy and revision history','dated security/ISIN and raw-price/share-volume unit continuity','complete dated action scope including dividends, splits and bonuses'],
        request_file='ACQUISITION_REQUEST.txt',contact_source='https://www.nseindia.com/static/market-data/eod-historical-data-subscription',
        contact='marketdata@nse.co.in',not_sent=True,no_subscription_or_purchase=True))
    print(json.dumps(result,indent=2))


if __name__=='__main__':
    main()
