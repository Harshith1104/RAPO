"""Fourteen-date source-content/qualification pilot; no universe coercion.

The daily traded set is exported as observations, never certified as a complete
pre-open eligible universe. Archive capture bounds apply only to exact bytes.
"""
import base64
import csv
import io
import json
import subprocess
import zipfile
from collections import Counter
from datetime import datetime,timezone
from decimal import Decimal
import hashlib
from functools import lru_cache

import numpy as np
import pandas as pd
from common import *


@lru_cache(maxsize=1)
def isin_checker():
    return module('readonly_isin_checker',ROOT/'research/ax2_official_recovery/integrate.py').isin_valid


def isin_valid(value):return isin_checker()(value)


def bhav(blob,day):
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        if z.testzip() is not None:raise ValueError('ZIP_CRC')
        if len(z.infolist())!=1:raise ValueError('SINGLE_CSV_REQUIRED')
        member=z.infolist()[0];expected='cm'+pd.Timestamp(day).strftime('%d%b%Y').upper()+'bhav.csv'
        if member.filename!=expected:raise ValueError('MEMBER_DATE_MISMATCH')
        raw=z.read(member)
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')));rows=list(reader)
    if reader.fieldnames!=['SYMBOL','SERIES','OPEN','HIGH','LOW','CLOSE','LAST','PREVCLOSE','TOTTRDQTY','TOTTRDVAL','TIMESTAMP','TOTALTRADES','ISIN','']:raise ValueError('HEADERS')
    if {pd.Timestamp(r['TIMESTAMP']).strftime('%Y-%m-%d') for r in rows}!={day}:raise ValueError('CONTENT_DATE')
    if len({(r['SYMBOL'],r['SERIES']) for r in rows})!=len(rows):raise ValueError('DUPLICATE_SYMBOL_SERIES')
    return rows,dict(member=member.filename,member_sha256=hashlib.sha256(raw).hexdigest(),csv_headers=reader.fieldnames,rows=len(rows),zip_crc_ok=True)


def fetch_receipts():
    rows=[]
    for name in ['initial_fetch_receipts.json','master_archive_exit_fetch_receipts.json','confirmed_pr_and_archival_index_receipts.json','archived_master_replay_receipts.json']:
        for r in read(B/name):rows.append(dict(r,receipt_file=name))
    return rows


def historic_capture_valid(receipt,cutoff):
    if receipt.get('http_status')!=200 or receipt.get('cdx_sha1_match') is not True:return False
    stamp=pd.Timestamp(datetime.strptime(receipt['timestamp'],'%Y%m%d%H%M%S'),tz='UTC')
    return stamp<pd.Timestamp(cutoff).tz_convert('UTC')


def canonical_window(calendar, day):
    pos=calendar.index(day)
    if pos<61:raise ValueError('PRIOR_CANONICAL_CALENDAR_BEFORE2017_MISSING')
    window=calendar[pos-61:pos-1]
    if len(window)!=60 or len(set(window))!=60:raise ValueError('EXACT60_SESSION_BOUNDARY')
    return calendar[pos-2],window


def content_feasibility(extra_bars=None):
    """Price/quantity content only; no inference of listing/status or alpha."""
    calendar=read(ROOT/'outputs/rama_x_exploratory_b2_v1/v1/protocol_config.json')['permitted_sessions']
    frames=[]
    for p in sorted((ROOT/'research_data/free_sources/v1/raw/tejhq/nse').glob('year=*/*.parquet')):
        d=pd.read_parquet(p,columns=['date','symbol','series','isin','turnover','volume'])
        d=d[d.series.eq('EQ')].copy();d['session']=pd.to_datetime(d.date).dt.strftime('%Y-%m-%d');frames.append(d)
    if extra_bars is not None:frames.append(extra_bars)
    allbars=pd.concat(frames,ignore_index=True);out=[]
    if allbars.duplicated(['session','symbol','isin']).any():raise ValueError('DUPLICATE_CONTENT_IDENTITY_SESSION')
    for day in dates():
        pos=calendar.index(day)
        if pos<2 or pos-2<59:
            out.append(dict(pilot_date=day,information_through='',lookback60_source_keys=0,content_securities_60slots=0,content_securities_252observations=0,
                above_liquidity_threshold_content_only=0,reason='PRIOR_CANONICAL_CALENDAR_AND_SOURCE_SCOPE_BEFORE2017_MISSING',historical_eligibility_qualified=False));continue
        info,lookback=canonical_window(calendar,day)
        q=allbars[allbars.session.isin(lookback)]
        groups=q.groupby(['symbol','isin'])
        summary=groups.agg(rows=('session','size'),sessions=('session','nunique'),median_turnover=('turnover','median'),minimum_volume=('volume','min'))
        valid=summary.rows.eq(60)&summary.sessions.eq(60)&summary.minimum_volume.gt(0)
        history=allbars[allbars.session.le(info)].groupby(['symbol','isin']).session.nunique()
        old=history.reindex(summary.index).ge(252)
        out.append(dict(pilot_date=day,information_through=info,lookback60_source_keys=len(q),content_securities_60slots=int(valid.sum()),
            content_securities_252observations=int((valid&old).sum()),above_liquidity_threshold_content_only=int((valid&old&summary.median_turnover.ge(20000000)).sum()),
            reason='CONTENT_ONLY; NO_COMPLETE_MASTER_OR_HISTORICAL_VERSION_STATUS; OBSERVED_HISTORY_IS_NOT_LISTING_AGE',historical_eligibility_qualified=False))
    return out


def main():
    allreceipts=fetch_receipts();verified=[]
    for r in allreceipts:
        if r.get('http_status')==200 and r.get('file'):
            p=ROOT/r['file']
            if digest(p)!=r['sha256']:raise ValueError('FETCHED_BYTES_CHANGED:'+str(p))
            verified.append(dict(file=r['file'],sha256=r['sha256'],url=r['url'],retrieved_at_utc=r['retrieved_at_utc'],bytes=r['bytes'],source_kind=r['kind'] if 'kind' in r else 'ARCHIVED_MASTER'))
    save(B/'retrieved_source_manifest.json',dict(verified_at_utc=now(),files=verified,
        modern_retrieval_is_not_historical_publication=True,failed_attempts_preserved=True))
    archive_receipts=read(B/'archived_master_replay_receipts.json');mapping={r['pilot_date']:r for r in read(B/'archived_master_cutoff_mapping.json')}
    observations=[];actions=[];reconciliation=[];date_rows=[];changes=[];last=set();lastdate=None
    for day in dates():
        rec=next(r for r in allreceipts if r.get('kind')=='BHAVCOPY' and r.get('date')==day and r.get('http_status')==200)
        source=ROOT/rec['file'];rows,meta=bhav(source.read_bytes(),day);index={(r['SYMBOL'],r['SERIES']):r for r in rows}
        eq=[r for r in rows if r['SERIES']=='EQ'];sourcekeys={(r['SYMBOL'],r['SERIES'],r['ISIN']) for r in eq}
        if lastdate is not None:changes.append(dict(previous_pilot=lastdate,pilot_date=day,traded_EQ_identities_added=len(sourcekeys-last),traded_EQ_identities_absent=len(last-sourcekeys),
            interpretation='CHANGE_IN_OBSERVED_TRADED_SET_ONLY; NOT_LISTING_OR_DELISTING_CERTIFICATE'))
        last,lastdate=sourcekeys,day
        for line,r in enumerate(rows,2):
            observations.append(dict(pilot_date=day,symbol=r['SYMBOL'],series=r['SERIES'],isin=r['ISIN'],
                **{k.lower():r[k] for k in ['OPEN','HIGH','LOW','CLOSE','TOTTRDQTY','TOTTRDVAL']},source_file=rec['file'],source_sha256=rec['sha256'],source_csv_sha256=meta['member_sha256'],csv_line=line,
                retrieved_at_utc=rec['retrieved_at_utc'],historical_publication_at='',observation_class='DATED_OFFICIAL_POST_SESSION_CONTENT_MODERN_FETCH',
                preopen_master_eligibility_qualified=False,original_row_json=json.dumps(r,sort_keys=True,separators=(',',':'))))
        pr=next(r for r in allreceipts if r.get('date')==day and r.get('http_status')==200 and r.get('kind') in ['PR_ALTERNATE_PROBE','CONFIRMED_PR_ROUTE'])
        extracted=B/'extracted'/day;extracted.mkdir(parents=True,exist_ok=False)
        with zipfile.ZipFile(ROOT/pr['file']) as z:
            if z.testzip() is not None:raise ValueError('PR_CRC')
            members=[];pdrows=[];bcrows=[]
            for name in z.namelist():
                if Path(name).name!=name:raise ValueError('UNSAFE_ZIP_PATH')
                body=z.read(name);members.append(dict(member=name,bytes=len(body),sha256=hashlib.sha256(body).hexdigest()))
                if name.lower().startswith(('pd','bc','an','bm','readme')):
                    with (extracted/name).open('xb') as f:f.write(body)
                if name.lower().startswith('pd'):
                    pdrows=[{k:v.strip() for k,v in r.items()} for r in csv.DictReader(io.StringIO(body.decode('latin1')))];pdrows=[r for r in pdrows if r.get('SYMBOL') and r.get('MKT')=='N']
                if name.lower().startswith('bc'):
                    bcrows=list(csv.DictReader(io.StringIO(body.decode('latin1'))))
                    for r in bcrows:actions.append(dict(pilot_date=day,series=r.get('SERIES','').strip(),symbol=r.get('SYMBOL','').strip(),
                        ex_date_as_reported=r.get('EX_DT','').strip(),record_date_as_reported=r.get('RECORD_DT','').strip(),purpose=r.get('PURPOSE','').strip(),
                        source_file=pr['file'],source_member=name,member_sha256=hashlib.sha256(body).hexdigest(),retrieved_at_utc=pr['retrieved_at_utc'],
                        historical_announcement_time='',complete_action_scope=False,original_row_json=json.dumps(r,sort_keys=True,separators=(',',':'))))
            save(extracted/'member_manifest.json',dict(archive=pr['file'],archive_sha256=pr['sha256'],members=members))
        compared=0;conflicts=0
        fieldmap={'OPEN_PRICE':'OPEN','HIGH_PRICE':'HIGH','LOW_PRICE':'LOW','CLOSE_PRICE':'CLOSE','NET_TRDQTY':'TOTTRDQTY','NET_TRDVAL':'TOTTRDVAL'}
        for r in pdrows:
            key=(r['SYMBOL'],r['SERIES'])
            if key not in index:continue
            b=index[key];changed=[]
            for src,dest in fieldmap.items():
                try:equal=Decimal(r[src])==Decimal(b[dest])
                except Exception:equal=False
                if not equal:changed.append(dest)
            compared+=1;conflicts+=bool(changed)
            if changed:reconciliation.append(dict(pilot_date=day,symbol=key[0],series=key[1],conflicting_fields=';'.join(changed),
                bhav_values=json.dumps({dest:b[dest] for dest in fieldmap.values()}),pr_values=json.dumps({src:r[src] for src in fieldmap}),resolution='KEEP_BOTH_EXACT_SOURCE_VALUES; NO_OVERWRITE'))
        capture=mapping[day]['nearest_prior_capture'];arch=next(r for r in archive_receipts if r['timestamp']==capture)
        prior_ok=historic_capture_valid(arch,day+'T09:00:00+05:30')
        invalid_isin=sum(not isin_valid(r['ISIN']) for r in eq)
        duplicate_isin=sum(v>1 for v in Counter(r['ISIN'] for r in eq).values())
        blockers=['COMPLETE_PREOPEN_MASTER_AND_CHANGE_SCOPE_MISSING','LISTING_STATUS_AND_INSTRUMENT_TYPE_SCOPE_UNRESOLVED','HISTORICAL_BAR_VERSION_AVAILABILITY_UNQUALIFIED',
            'COMPLETE_ACTION_UNIT_CHAIN_MISSING','FULL_EXIT_PAYOFF_COVERAGE_MISSING']
        if not prior_ok:blockers.append('INDEXED_ARCHIVE_PAYLOAD_UNRETRIEVED_OR_UNVERIFIED')
        date_rows.append(dict(pilot_date=day,cutoff=day+'T09:00:00+05:30',bhav_status='PASS_CONTENT',bhav_rows=len(rows),EQ_traded_rows=len(eq),EQ_checksum_invalid=invalid_isin,
            EQ_duplicate_ISINs=duplicate_isin,pr_status='PASS_CONTENT',pr_normal_market_comparisons=compared,pr_value_conflicts=conflicts,
            positive_action_rows=len(bcrows),master_route_status=404,nearest_indexed_master_capture=capture,archived_master_bytes_verified_before_cutoff=prior_ok,
            original_publication_time_known=False,complete_master_qualified=False,qualified_dynamic100_members=0,full_protocol_qualification='FAIL',
            exact_missing_evidence=';'.join(blockers)))
    table(B/'dated_traded_security_observations.csv',observations)
    table(B/'positive_action_observations.csv',actions)
    table(B/'traded_set_changes_NOT_MEMBERSHIP.csv',changes)
    table(B/'pilot_14_date_qualification.csv',date_rows)
    if reconciliation:table(B/'PR_bhav_value_conflicts.csv',reconciliation)
    save(B/'PR_bhav_reconciliation_summary.json',dict(compared=sum(r['pr_normal_market_comparisons'] for r in date_rows),
        conflicting_positions=sum(r['pr_value_conflicts'] for r in date_rows),both_sources_preserved=True,original_sources_overwritten=0))
    # Normalize the one independently captured version without backdating its
    # current ISIN or series to the issuer's much earlier listing date.
    captured=[]
    for r in archive_receipts:
        if r.get('cdx_sha1_match') and r.get('file'):
            with (ROOT/r['file']).open(newline='') as f:
                for row in csv.DictReader(f):
                    clean={k.strip():v.strip() for k,v in row.items()}
                    captured.append(dict(symbol=clean['SYMBOL'],series=clean['SERIES'],isin=clean['ISIN NUMBER'],listing_date_as_reported=clean['DATE OF LISTING'],
                        company=clean['NAME OF COMPANY'],face_value_as_reported=clean['FACE VALUE'],capture_upper_bound_utc=pd.Timestamp(datetime.strptime(r['timestamp'],'%Y%m%d%H%M%S'),tz='UTC').isoformat(),
                        observed_download_at_utc=r['retrieved_at_utc'],source_sha256=r['sha256'],cdx_payload_sha1=r['digest'],
                        original_publication_at='',identity_effective_from='',status_effective_from='',full_cutoff_master_qualified=False))
    if captured:table(B/'archived_master_positive_fields.csv',captured)
    exits=[];example_symbols=['DHFL','LAKSHVILAS','SINTEX']
    for day in dates():
        for symbol in example_symbols:
            rows=[r for r in observations if r['pilot_date']==day and r['symbol']==symbol]
            exits.append(dict(pilot_date=day,symbol=symbol,all_observed_series=';'.join(sorted({r['series'] for r in rows})),
                EQ_observed=any(r['series']=='EQ' for r in rows),BE_observed=any(r['series']=='BE' for r in rows),
                reported_ISINs=';'.join(sorted({r['isin'] for r in rows})),
                interpretation='POSITIVE_TRADED_FACTS_ONLY; ABSENCE_ALONE_NOT_EXIT_PROOF; BONDS_NOT_EQUITY_MEMBERSHIP',historical_selection_qualified=False))
    table(B/'non_survivor_and_series_coverage.csv',exits)
    docs=[]
    for name in ['DHFL_SUSPENSION','DHFL_DELISTING','LAKSHVILAS_SUSPENSION','SINTEX_CANCELLATION_ISSUER_PA']:
        p=B/'raw'/(name+'.pdf');text=subprocess.run(['pdftotext',str(p),'-'],check=True,capture_output=True,text=True).stdout
        with (B/'raw'/(name+'.txt')).open('x') as f:f.write(text)
        docs.append(dict(id=name,pdf=str(p.relative_to(ROOT)),sha256=digest(p),text_sha256=digest(B/'raw'/(name+'.txt')),
            evidence_class='DATED_OFFICIAL_OR_NSE_HOSTED_PRIMARY_RECORD; MODERN_DOWNLOAD',complete_issuer_or_market_exit_scope=False))
    save(B/'exit_document_manifest.json',docs)
    table(B/'past_content_liquidity_feasibility_NOT_QUALIFICATION.csv',content_feasibility())
    save(B/'pilot_result.json',dict(finished_at_utc=now(),pilot_dates=dates(),dates_replaced=0,bhavcopies_verified=14,PR_archives_verified=14,
        master_route_payloads_verified=0,archival_index_records=7,archived_master_payloads_verified=sum(r.get('cdx_sha1_match',False) for r in archive_receipts),
        archived_master_positive_rows=len(captured),archive_replays_rate_limited=sum(r.get('http_status')==429 for r in archive_receipts),
        dates_with_verified_prior_archived_master_bytes=sum(r['archived_master_bytes_verified_before_cutoff'] for r in date_rows),
        qualified_dates=0,total_dates=14,dynamic100_memberships_verified=0,positive_action_observations=len(actions),
        dated_exit_documents=4,non_survivor_examples=3,full_pilot_status='FAIL_FULL_PROTOCOL_QUALIFICATION',
        content_acquisition_status='PASS_REPRODUCIBLE_DATED_CONTENT',archive_master_acquisition_status='PARTIAL_PASS; NO_COMPLETE_CHANGE_BRIDGE',
        full_experiment_expansion='NO_GO',model_fits=0,features_tuned=0,performance_selection=False,
        provenance_rule='Current download, dated document and independently captured old payload are distinct; no original publication time invented'))
    print(json.dumps(read(B/'pilot_result.json'),indent=2))


if __name__=='__main__':main()
