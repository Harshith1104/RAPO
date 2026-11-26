"""Bounded source-content integration. No estimators or production writers.

Long-form facts are preserved in their original units. No returns, adjustment
factors, interpolations, features or analytical cross-unit series are produced.
"""
import csv
import hashlib
import io
import json
import math
import re
import sys
import zipfile
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

import pandas as pd

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[2]
DATA=ROOT/'research_data/rama_x_ax2_official_recovery/v1'
sys.path.insert(0,str(ROOT))
from research.rama_x_ax2.core import PILOT,GAPS,qualified_observation
from research.nse_direct_a35.data import FreeSourceStore
from research.nse_direct_a35 import CAPABILITY
from preserve import digest,save

HEADERS=['SYMBOL','SERIES','OPEN','HIGH','LOW','CLOSE','LAST','PREVCLOSE','TOTTRDQTY','TOTTRDVAL','TIMESTAMP','TOTALTRADES','ISIN','']
FIELDS={'OPEN':'open','HIGH':'high','LOW':'low','CLOSE':'close','LAST':'last','PREVCLOSE':'prev_close','TOTTRDQTY':'volume','TOTTRDVAL':'turnover','TOTALTRADES':'trades'}
COMMON=['AVAILABILITY_VERSION_MISSING','IDENTITY_EFFECTIVE_SCOPE_UNQUALIFIED','PRICE_VOLUME_UNIT_CONTINUITY_UNQUALIFIED','COMPLETE_ACTION_SCOPE_MISSING','COMPLETION_AVAILABILITY_SCOPE_UNQUALIFIED']
# These are dated positive facts, not a completeness certificate. Raw row ISIN
# changes occur at record dates; the ex dates below govern the unit boundaries.
SPLITS=[
 dict(symbol='JSWSTEEL',ex_date='2017-01-04',record_date='2017-01-05',old_isin='INE019A01020',new_isin='INE019A01038',shares_per_old=10,source='https://www.msei.in/SX-Content/Circulars/2017/January/Circular-4824.pdf',document_date='2017-01-02',scope='Other-exchange primary identity notice; not complete NSE action scope'),
 dict(symbol='BRITANNIA',ex_date='2018-11-29',record_date='2018-11-30',old_isin='INE216A01022',new_isin='INE216A01030',shares_per_old=2,source='https://nsearchives.nseindia.com/content/circulars/CMPT39438.pdf',document_date='2018-11-20',scope='NSE clearing confirms split, ex/record dates and old ISIN; new code corroborated by supplied raw rows, not named in this notice'),
 dict(symbol='HDFCBANK',ex_date='2019-09-19',record_date='2019-09-20',old_isin='INE040A01026',new_isin='INE040A01034',shares_per_old=2,source='https://nsearchives.nseindia.com/content/circulars/CMPT42091.pdf',document_date='2019-09-09',scope='NSE clearing split/old code; both codes confirmed by MSE 8106 primary notice',identity_source='https://www.msei.in/SX-Content/Circulars/2019/September/Circular-8106.pdf'),
 dict(symbol='EICHERMOT',ex_date='2020-08-24',record_date='2020-08-25',old_isin='INE066A01013',new_isin='INE066A01021',shares_per_old=10,source='https://archives.nseindia.com/content/circulars/CMPT45406.pdf',document_date='2020-08-20',scope='NSE clearing confirms split, ex/record dates and old ISIN; new code corroborated by supplied raw rows. NSE CML45409 unavailable via web tool'),
 dict(symbol='TATASTEEL',ex_date='2022-07-28',record_date='2022-07-29',old_isin='INE081A01012',new_isin='INE081A01020',shares_per_old=10,source='https://archives.nseindia.com/content/circulars/CML53019.pdf',document_date='2022-07-20',scope='NSE listing confirms new code, ex/record dates and split; old code corroborated by raw rows'),
]

def table(path,rows,columns=None):
    rows=list(rows)
    with path.open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=columns or list(rows[0]));w.writeheader();w.writerows(rows)

def hashbytes(b):return hashlib.sha256(b).hexdigest()

def isin_valid(s):
    if not re.fullmatch(r'IN[A-Z0-9]{9}[0-9]',s):return False
    digits=''.join(str(int(c,36)) if c.isalpha() else c for c in s)
    return sum((n*2//10+n*2%10) if i%2 else n for i,n in enumerate(map(int,reversed(digits))))%10==0

def archive_bytes(blob,expected_date,pilot=PILOT):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        assert z.testzip() is None,'ZIP_CRC'
        assert len(z.infolist())==1,'SINGLE_MEMBER'
        member=z.infolist()[0]
        assert member.filename==pd.Timestamp(expected_date).strftime('cm%d%b%Ybhav.csv').replace(pd.Timestamp(expected_date).strftime('%b'),pd.Timestamp(expected_date).strftime('%b').upper()),'MEMBER_DATE'
        assert not member.flag_bits&1 and member.file_size<5000000,'ZIP_BOUNDS'
        b=z.read(member);reader=csv.DictReader(io.StringIO(b.decode('utf-8-sig')))
        assert reader.fieldnames==HEADERS,'CSV_HEADER'
        rows=list(reader)
        assert all(set(r)==set(HEADERS) and r['']==' ' or set(r)==set(HEADERS) and r['']=='' for r in rows),'CSV_WIDTH'
        assert {pd.to_datetime(r['TIMESTAMP'],format='%d-%b-%Y').strftime('%Y-%m-%d') for r in rows}=={expected_date},'TRADING_DATE'
        chosen=[r for r in rows if r['SERIES']=='EQ' and r['SYMBOL'] in pilot]
        assert Counter(r['SYMBOL'] for r in chosen)==Counter({s:1 for s in pilot}),'EXACT16_EQ_UNIQUE'
        for r in chosen:
            o,h,l,c=[Decimal(r[k]) for k in ['OPEN','HIGH','LOW','CLOSE']]
            assert all(x.is_finite() and x>0 for x in [o,h,l,c]),'POSITIVE_OHLC'
            assert l<=min(o,c)<=max(o,c)<=h,'OHLC_RANGE'
            for k in ['TOTTRDQTY','TOTALTRADES']:
                v=Decimal(r[k]);assert v.is_finite() and v>0 and v==v.to_integral_value(),'INTEGER_VOLUME_TRADES'
            assert Decimal(r['TOTTRDVAL']).is_finite() and Decimal(r['TOTTRDVAL'])>0,'TURNOVER'
            assert isin_valid(r['ISIN']),'ISIN_CHECKSUM'
        return chosen,dict(member=member.filename,member_sha256=hashbytes(b),member_crc32=member.CRC,member_size=len(b),all_rows=len(rows),csv_headers=reader.fieldnames,crc_pass=True,all_rows_date_match=True)

def segment(symbol,day,isin):
    dates=[e['ex_date'] for e in SPLITS if e['symbol']==symbol and e['ex_date']<=day]
    return symbol+'|'+isin+'|'+(max(dates) if dates else 'PRE_FIRST_DOCUMENTED_SPLIT')

def compare_provider(official,provider):
    result=[]
    for p in provider:
        r=official[(p['symbol'],p['session'])]
        changed=[f for f in ['open','high','low','close','volume'] if Decimal(str(p[f]))!=Decimal(str(r[f]))]
        result.append(dict(symbol=p['symbol'],session=p['session'],conflicting_fields=';'.join(changed),exact_match=not changed,
            official_open=r['open'],official_high=r['high'],official_low=r['low'],official_close=r['close'],official_volume=r['volume'],official_isin=r['isin'],
            provider_open=p['open'],provider_high=p['high'],provider_low=p['low'],provider_close=p['close'],provider_volume=p['volume'],provider_instrument_key=p['source_instrument_key'],
            official_close_over_provider=float(Decimal(str(r['close']))/Decimal(str(p['close']))),provider_volume_over_official=float(Decimal(str(p['volume']))/Decimal(str(r['volume']))),
            provider_source_file=p['source_file'],provider_sha256=p['source_sha256'],official_source_file=r['source_file'],official_sha256=r['source_sha256'],
            classification='PRICE_VOLUME_BASIS_CONFLICT_DO_NOT_SPLICE' if changed else 'CONTENT_MATCH_NOT_PIT_PROOF',
            resolution='Retain original values separately. Provider rows are not used to fill the research fact panel. No rescaling inferred.'))
    return result

def main():
    now=datetime.now(timezone.utc).isoformat()
    rawpath=ROOT/'research_data/free_sources/v1/normalized/raw_exchange_derived_EQ40.parquet'
    raw=pd.read_parquet(rawpath);raw=raw[raw.symbol.isin(PILOT)].copy();raw['date']=pd.to_datetime(raw.date)
    store=FreeSourceStore();returns=store.load_returns(capability=CAPABILITY,as_of='2023-12-31')[list(PILOT)]
    sessions=returns.index
    assert len(sessions)==1733 and len(raw)==27600 and not raw.duplicated(['symbol','date']).any()
    actual={(r.symbol,str(r.date.date())) for r in raw.itertuples()}
    missing={(s,str(d.date())) for s in PILOT for d in sessions}-actual
    assert missing=={(s,d) for s in PILOT for d in GAPS}
    specpath=ROOT/'outputs/rama_x_ax2/v1/experiment_specification.json'
    spec=json.loads(specpath.read_text());assert spec['pilot']==list(PILOT) and not spec['input_gate_passed']
    manifests=[];official=[]
    for day in GAPS:
        stamp=pd.Timestamp(day);name='cm'+stamp.strftime('%d%b%Y').upper()+'bhav.csv.zip';p=DATA/'raw'/name
        blob=p.read_bytes();selected,meta=archive_bytes(blob,day)
        url=f'https://nsearchives.nseindia.com/content/historical/EQUITIES/{stamp.year}/{stamp.strftime("%b").upper()}/{name}'
        manifests.append(dict(session=day,file=str(p.relative_to(ROOT)),sha256=hashbytes(blob),bytes=len(blob),**meta,
            expected_official_url=url,source_url_confirmed=False,source_origin='USER_STATED_OFFICIAL_NSE; STRUCTURALLY_VALID_NSE_FORMAT',
            retrieval_at=None,retrieval_date=None,retrieval_method='User-staged ZIP; no HTTP/download receipt supplied',
            local_verified_at=now,staged_mtime_utc=datetime.fromtimestamp(p.stat().st_mtime,timezone.utc).isoformat(),
            timestamp_scope='Filesystem/ZIP timestamps are not download/publication proof',historical_publication_at=None,historical_availability_qualified=False))
        for row in selected:
            r=dict(symbol=row['SYMBOL'],session=day,series=row['SERIES'],isin=row['ISIN'])
            r.update({dst:row[src] for src,dst in FIELDS.items()})
            r.update(source_file=str(p.relative_to(ROOT)),source_sha256=hashbytes(blob),source_member=meta['member'],member_sha256=meta['member_sha256'],source_kind='STAGED_NSE_CM_BHAVCOPY',
                source_row_sha256=hashbytes(json.dumps(row,sort_keys=True,separators=(',',':')).encode()),source_url=url,source_url_confirmed=False,
                local_verified_at=now,historical_publication_at='',historical_availability_qualified=False,analysis_admitted=False,
                unit_segment=segment(r['symbol'],day,r['isin']))
            official.append(r)
    assert {(r['symbol'],r['session']) for r in official}==missing and len(official)==128
    save(OUT/'archive_manifest.json',dict(verified_at=now,archives=manifests,actual_download_receipts_present=False,
        transport_verification='One bounded HTTPS probe failed DNS. Web archive probe inaccessible; expected URL paths are not claimed confirmed.',
        cost='Zero purchase cost, user statement; no payment/subscription/contact performed',publication_rule='Actual 2026 local observation is not historical availability. ZIP internal dates never establish publication.'))
    table(DATA/'official_gap_source_rows_128.csv',official)
    old=pd.read_csv(ROOT/'research_data/rama_x_ax2_evidence/v1/recovered_gap_content_18.csv',keep_default_na=False).to_dict('records')
    comparisons=compare_provider({(r['symbol'],r['session']):r for r in official},old)
    assert len(comparisons)==18
    table(OUT/'provider_reconciliation_18.csv',comparisons)
    gaprows=[]
    index=raw.set_index(['symbol','date'])
    for r in official:
        q=raw[raw.symbol==r['symbol']].sort_values('date');d=pd.Timestamp(r['session'])
        prev=q[q.date<d].iloc[-1];nxt=q[q.date>d].iloc[0]
        gaprows.append(dict(symbol=r['symbol'],session=r['session'],source_file=r['source_file'],source_sha256=r['source_sha256'],isin=r['isin'],
            preceding_session=str(prev.date.date()),preceding_isin=prev['isin'],following_session=str(nxt.date.date()),following_isin=nxt['isin'],
            neighbor_isins_agree=prev['isin']==r['isin']==nxt['isin'],provider_content_present=any(p['symbol']==r['symbol'] and p['session']==r['session'] for p in old),
            original_content_missing=True,source_content_recovered=True,historical_availability_qualified=False,reason_codes=';'.join(COMMON)))
    table(OUT/'gap_reconciliation_128.csv',gaprows)
    assert all(r['neighbor_isins_agree'] for r in gaprows)
    # Separate observation panel: one source per original slot plus the 128
    # missing-slot observations. Never replace any original source value.
    panel=[]
    for r in raw.to_dict('records'):
        day=str(r['date'].date());p=dict(symbol=r['symbol'],session=day,series=r['series'],isin=r['isin'])
        for field in FIELDS.values():p[field]=r[field]
        p.update(source_file=r['source_file'],source_sha256=r['source_sha256'],source_kind='PRESERVED_ANNUAL_EXCHANGE_DERIVED',
            source_member='',member_sha256='',source_row_sha256='',source_url='',source_url_confirmed=False,local_verified_at=now,
            historical_publication_at='',historical_availability_qualified=False,analysis_admitted=False,unit_segment=segment(r['symbol'],day,r['isin']))
        panel.append(p)
    panel.extend(official);panel=sorted(panel,key=lambda r:(r['session'],PILOT.index(r['symbol'])))
    assert len(panel)==27728 and len({(r['symbol'],r['session']) for r in panel})==27728
    table(DATA/'source_recovery_fact_panel_27728.csv',panel)
    actions=pd.read_parquet(ROOT/'research_data/free_sources/v1/actions/nse_2017_2023.parquet');actions=actions[actions.symbol.isin(PILOT)]
    actionkeys=Counter((r.symbol,str(pd.Timestamp(r.ex_date).date())) for r in actions.itertuples() if pd.notna(r.ex_date))
    actionconflicts=[]
    for r in actions.to_dict('records'):
        if pd.isna(r['ex_date']):continue
        day=pd.Timestamp(r['ex_date']);key=(r['symbol'],day)
        if key in index.index:
            quote=index.loc[key];agree=r['isin']==quote['isin']
            actionconflicts.append(dict(symbol=r['symbol'],ex_date=str(day.date()),type=r['type'],action_isin=r['isin'],quote_isin=quote['isin'],isin_match=agree,
                action_source_sha256=r['source_sha256'],quote_source_sha256=quote['source_sha256'],resolution='KEEP_POSITIVE_ACTION_FACT;DO_NOT_USE_ACTION_ISIN_AS_DATED_MASTER' if not agree else 'CONTENT_AGREEMENT_ONLY'))
    table(OUT/'action_identity_crosscheck.csv',actionconflicts)
    splitrows=[]
    for e in SPLITS:
        q=raw[raw.symbol==e['symbol']].sort_values('date');ex=q[q.date==pd.Timestamp(e['ex_date'])].iloc[0];rec=q[q.date==pd.Timestamp(e['record_date'])].iloc[0]
        splitrows.append(dict(**e,raw_ex_date_isin=ex['isin'],raw_record_date_isin=rec['isin'],ex_date_close=float(ex.close),record_date_close=float(rec.close),
            historical_broadcast_timestamp_verified=False,complete_action_scope=False,unit_policy='Separate ex-date/ISIN eras. No split-adjusted concatenation or factor application.'))
    table(OUT/'dated_split_identity_evidence.csv',splitrows,columns=list(dict.fromkeys(k for r in splitrows for k in r)))
    qualifications=[]
    for r in panel:
        day=r['session'];s=r['symbol'];i=sessions.get_loc(pd.Timestamp(day));codes=list(COMMON)
        e=dict(observed_at=now,completed_at=None,source_hash_verified=True,**{k:False for k in ['price_units_supported','volume_units_supported','identity_scope_supported','action_scope_supported','completion_supported']})
        # The real frozen checker is executed; an unknown completion or 2026
        # observation cannot qualify a 2017--2023 next-day cutoff.
        ok=qualified_observation(e,(pd.Timestamp(day,tz='Asia/Kolkata')+pd.Timedelta(days=1)).isoformat());assert not ok
        if i<190:codes.append('WARMUP_190_CLOSES_NOT_REACHED')
        if actionkeys[(s,day)]:codes.append('KNOWN_RETROSPECTIVE_ACTION_REQUIRES_SCOPE_AND_CUTOFF_CHECK')
        if any(e['symbol']==s and day in [e['ex_date'],e['record_date']] for e in SPLITS):codes.append('DOCUMENTED_SPLIT_BOUNDARY_DO_NOT_CONCATENATE_UNITS')
        if i+19>=len(sessions):codes.append('OUTCOME_20_SESSION_ENDPOINT_OUTSIDE_PANEL')
        qualifications.append(dict(symbol=s,session=day,content_present=True,new_official_gap_content=r['source_kind']=='STAGED_NSE_CM_BHAVCOPY',
            historical_available=False,correction_complete=False,identity_continuity_qualified=False,volume_unit_continuity_qualified=False,
            frozen_qualified_observation=ok,feature_qualified=False,outcome_qualified=False,reason_codes=';'.join(codes)))
    table(OUT/'per_stock_date_qualification_27728.csv',qualifications)
    perstock=[]
    for s in PILOT:
        perstock.append(dict(symbol=s,expected_sessions=1733,original_rows=1725,official_gap_rows=8,content_rows_now=1733,content_missing_now=0,
            provider_gap_positions=sum(r['symbol']==s for r in old),provider_conflicting_positions=sum(r['symbol']==s and not r['exact_match'] for r in comparisons),
            raw_and_official_isins=';'.join(sorted({r['isin'] for r in panel if r['symbol']==s})),historical_qualified_rows=0,
            feature_qualified_dates=0,outcome_qualified_dates=0,mandatory_gate_pass=False,reason_codes=';'.join(COMMON)))
    table(OUT/'pilot16_qualification.csv',perstock)
    diagnosis=pd.read_csv(ROOT/'outputs/rama_x_ax2_evidence/v1/eight_session_diagnosis.csv',keep_default_na=False).to_dict('records')
    for r in diagnosis:
        r.update(classification='GENUINE_SPECIAL_SESSION_SOURCE_COLLECTION_GAP_RECOVERED',recovered_content=16,remaining_content_missing=0,
            individual_stock_trading='All 16 EQ rows verified in staged exchange-format archive; prior annual snapshot remains unchanged')
    table(OUT/'eight_session_diagnosis.csv',diagnosis)
    inventory=[]
    for name in ['raw_exchange_derived_EQ40.parquet','adjusted_EQ40_REFERENCE_ONLY.parquet','exploratory_price_returns.parquet','return_quality_flags.parquet','broader_annual_identity_reference.parquet']:
        path=ROOT/'research_data/free_sources/v1/normalized'/name;d=pd.read_parquet(path)
        inventory.append(dict(path=str(path.relative_to(ROOT)),sha256=digest(path),rows=len(d),columns=list(d),modified=False,
            role='Original source facts' if name.startswith('raw_') else 'Preserved derived/reference panel; never substituted for raw source',
            pilot_nonmissing_returns=int(returns.count().sum()) if 'returns' in name else None))
    for name in ['outputs/rama_x_ax2/v1/pilot_gap_manifest.csv','outputs/rama_x_ax2_evidence/v1/per_stock_per_date_qualification.csv','research_data/rama_x_ax2_evidence/v1/recovered_gap_content_18.csv']:
        path=ROOT/name;inventory.append(dict(path=name,sha256=digest(path),modified=False,role='Prior gap/qualification/source observation; reconciled by stock and session'))
    save(OUT/'existing_panel_reconciliation.json',dict(inventory=inventory,old_screened_pilot_return_observations=int(returns.count().sum()),
        canonical_sessions=1733,existing_return_panel_rebuilt=False,original_source_slots_overwritten=0,provider_rows_spliced=0,
        raw_gap_positions=128,filled_in_separate_fact_panel=128,all_128_neighbor_isins_match=True,adjusted_reference_values_not_mixed=True))
    result=dict(decision='CONTENT_GAPS_CLOSED_EXPERIMENT_STILL_BLOCKED',created_at=now,pilot=list(PILOT),archives_verified=8,
        original_missing_positions=128,official_recovered_positions=128,prior_provider_recovered_positions=18,net_new_content_positions=110,
        still_missing_content_positions=0,source_panel_rows=27728,provider_exact_match_positions=sum(r['exact_match'] for r in comparisons),
        provider_conflicting_positions=sum(not r['exact_match'] for r in comparisons),action_identity_compared=len(actionconflicts),
        action_identity_mismatches=sum(not r['isin_match'] for r in actionconflicts),qualified_stocks=0,qualified_historical_rows=0,
        failed_mandatory_gates=COMMON,source_download_receipts_verified=0,historical_publication_timestamps_verified=0,
        frozen_specification_sha256=digest(specpath),frozen_qualification_sha256=digest(ROOT/'research/rama_x_ax2/core.py'),
        B2_executed=False,V1_executed=False,model_fits=0,predictions=0,incremental_IC=None,dependence_aware_CI=None,
        analytical_unit_concatenation=False,source_recovery_only=True,
        next_action='Obtain one versioned NSE CM original-release/revision manifest for the fixed16 2017--2023 panel, binding report identifiers/hashes to documented historical availability upper bounds; include complete dated action/ISIN/raw-share-unit scope. Start with the eight recovered report hashes. No more missing-price downloads needed for these 128 positions.')
    save(OUT/'qualification_result.json',result)
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
