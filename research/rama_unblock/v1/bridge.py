"""Single-date positive reconstruction and frozen fail-closed qualification.

No source dates are substituted for availability; no top100 is emitted when
the entire dated pool is unqualified. All calculations are evidence diagnostics.
"""
import base64
import io
import sys
import zipfile
from collections import Counter
from decimal import Decimal
import numpy as np
import pandas as pd
from common import *

sys.path.insert(0,str(ROOT/'research/rama_x_next_program/v1'))
import eligibility as frozen
sys.path.insert(0,str(ROOT/'research/rama_integrated_readiness/v1'))
from pilot import bhav,canonical_window,isin_valid


def receipts():
    return [r for name in ['new_fetch_receipts.json','new_circular_fetch_receipts.json','final_targeted_fetch_receipt.json'] for r in read(B/name)]


def exact_version_bound(raw,receipt):
    actual=base64.b32encode(hashlib.sha1(raw).digest()).decode().rstrip('=')
    if actual!=receipt['digest'] or hashlib.sha256(raw).hexdigest()!=receipt['sha256']:raise ValueError('ARCHIVE_VERSION_DIGEST_MISMATCH')
    return pd.Timestamp(receipt['timestamp'],tz='UTC') if False else pd.to_datetime(receipt['timestamp'],format='%Y%m%d%H%M%S',utc=True).isoformat()


def events():
    # Facts transcribed from dated primary notices and saved spreadsheet cells.
    # Availability remains unknown for exact modern-downloaded versions.
    specs=[
        ('GULPOLY','INE255D01024','SERIES_BE_TO_EQ','2021-12-31','2022-01-03','SURV50857.zip','NSE; Annexure I-A rows41/44/45',None),
        ('MICEL','INE287C01037','SERIES_BE_TO_EQ','2021-12-29','2022-01-03','MSE_11300_MICEL.pdf','MSE primary; does not authorize NSE status',None),
        ('SINTEX','INE429C01035','SERIES_BE_TO_EQ','2021-12-30','2022-01-04','SURV50843.zip','NSE; Annexure3 row65; not effective at3Jan cutoff',None),
        ('UNITEDPOLY','INE368U01011','SME_TO_MAIN_BOARD_EQ','2021-12-29','2021-12-31','CML50808.zip','NSE main-board fully-paid annexure',None),
        ('TATASTEEL','INE081A01012','FURTHER_ISSUE_FULLY_PAID_CONVERSION','2021-12-29','2021-12-30','CML50815.pdf','NSE; temporary ISIN IN8081A01011 distinct',None),
        ('RELIANCE','INE002A01018','FURTHER_ISSUE_FULLY_PAID_CONVERSION','2021-12-30','2021-12-31','CML50842.pdf','NSE; temporary ISIN IN8002A01017 distinct',None),
        ('CMSINFO','INE925R01014','FORTHCOMING_LISTING_DATE_UNSPECIFIED','2021-12-29',None,'CML50825.pdf','NSE expressly defers listing date to separate circular',None),
        ('WINPRO',None,'CANCELLATION_OF_PLANNED_BZ_SHIFT','2021-12-30',None,'CML50827.pdf','Raw effective text says January03,2021; no silent year correction; earlier name Jump Networks',None),
        ('NTL','INE333I01036','SUSPENSION_LIQUIDATION','2021-12-29','2022-01-06','CML50803.pdf','NSE; terminal payoff unknown',None),
        ('GTNTEX','INE302H01017','SUSPENSION_THEN_DELISTING','2021-12-29','2022-01-12','CML50811.pdf','NSE; delisting19Jan; no exit entitlement/cash here','2022-01-19'),
        ('PATSPINLTD','INE790C01014','SUSPENSION_THEN_DELISTING','2021-12-29','2022-01-12','CML50806.pdf','NSE; delisting19Jan; no exit entitlement/cash here','2022-01-19'),
        ('GDL',None,'SUSPENSION_AMALGAMATION','2022-01-03','2022-01-05','CML50882.pdf','NSE;3Jan release clock absent, no09:00 knowledge assumed',None),
        ('MANGTIMBER',None,'SUSPENSION_AMALGAMATION','2022-01-03','2022-01-05','CML50866.pdf','NSE;3Jan release clock absent, no09:00 knowledge assumed',None)]
    byname={r['name']:r for r in receipts()};out=[]
    for symbol,isin,kind,docdate,effective,name,scope,delist in specs:
        r=byname[name]
        out.append(dict(symbol=symbol,isin=isin,event=kind,embedded_document_date=docdate,effective_date=effective,delisting_date=delist,
            source_file=r['file'],sha256=r['sha256'],source_url=r['url'],retrieved_at_utc=r['retrieved_at_utc'],
            scope=scope,original_publication_at=None,exact_version_available_by_cutoff='UNKNOWN',
            may_change_past_membership=False,payoff=None,payoff_status='UNKNOWN' if 'SUSPENSION' in kind else 'NOT_A_PAYOFF_RECORD'))
    return out


def load_bhav(path,day):
    rows,meta=bhav(Path(path).read_bytes(),day)
    return rows,meta


def load_pr(path):
    with zipfile.ZipFile(path) as z:
        if z.testzip():raise ValueError('PR_CRC')
        out={}
        for prefix in ['pd','etf','sme','bc']:
            name=next(n for n in z.namelist() if n.lower().startswith(prefix) and n.lower().endswith('.csv'))
            import csv
            rows=[{str(k).strip():v.strip() for k,v in r.items()} for r in csv.DictReader(io.StringIO(z.read(name).decode('latin1'))) if None not in r]
            out[prefix]=rows
        return out


def main():
    cfgpath=ROOT/'outputs/rama_x_next_program/v1/proposed_protocol_config.json';cfg=read(cfgpath)
    cal=read(ROOT/'outputs/rama_x_exploratory_b2_v1/v1/protocol_config.json')['permitted_sessions']
    info,window=canonical_window(cal,DAY)
    save(B/'proof_specification.json',dict(frozen_source=str(cfgpath.relative_to(ROOT)),sha256=digest(cfgpath),cutoff=CUTOFF,
        master_capture_utc='2022-01-02T15:49:32Z',bridge_end_utc='2022-01-03T03:30:00Z',bridge_seconds=42028,
        complete_pool_scope_required=True,ordinary_fully_paid_EQ_only=True,exclusions=cfg['universe']['exclude'],
        top_k=100,minimum_listing_sessions=252,minimum_median_INR=20000000,information_session=info,
        exact60_sessions=window,stable_identity_tie_break=True,no_assumed_publication_lag=True,
        action_unit_and_exit_scope_required=True,momentum_intervals=231,model_fits_authorized=False))
    arc=next(r for r in read(PRIOR/'archived_master_replay_receipts.json') if r.get('cdx_sha1_match'))
    master_path=ROOT/arc['file'];bound=exact_version_bound(master_path.read_bytes(),arc)
    master=pd.read_csv(master_path,dtype=str,keep_default_na=False);master.columns=master.columns.str.strip()
    for c in master.columns:master[c]=master[c].str.strip()
    eq=master[master.SERIES.eq('EQ')]
    if master.duplicated(['SYMBOL','SERIES']).any():raise ValueError('DUPLICATE_MASTER_SYMBOL_SERIES')
    original=[]
    for line,r in enumerate(master.to_dict('records'),2):
        original.append(dict(csv_line=line,source_file=arc['file'],source_sha256=arc['sha256'],capture_bound_utc=bound,
            observed_retrieval_at_utc=arc['retrieved_at_utc'],**r,identity_effective_from='',status_effective_from='',original_publication_at='',
            reconstructed_as_positive_row=True,qualified_cutoff_member=False))
    table(B/'archived_master_reconstruction.csv',original)
    evt=events();table(B/'dated_effective_event_facts.csv',evt)
    allsources=[]
    for r in receipts():
        if r.get('http_status')==200:
            assert digest(ROOT/r['file'])==r['sha256']
            allsources.append(dict(r,retrieval_class='MODERN_DOWNLOAD; EMBEDDED_DATE_IS_NOT_BYTE_AVAILABILITY'))
    allsources.append(dict(arc,retrieval_class='EXACT_ARCHIVED_BYTES_WITH_CAPTURE_BOUND',capture_availability_upper_bound=bound))
    for name in ['initial_fetch_receipts.json','confirmed_pr_and_archival_index_receipts.json']:
        allsources.extend(dict(r,reused_this_mission=True,original_receipt=str((PRIOR/name).relative_to(ROOT))) for r in read(PRIOR/name) if r.get('http_status')==200 and r.get('date')==DAY)
    # Preserve the complete60-session panel without merging incompatible ISINs.
    annual=ROOT/'research_data/free_sources/v1/raw/tejhq/nse/year=2021/nse_2021.parquet'
    bars=pd.read_parquet(annual);bars['session']=pd.to_datetime(bars.date).dt.strftime('%Y-%m-%d');bars=bars[bars.series.eq('EQ')].copy()
    scope=bars[bars.session.isin(window)].copy()
    scope['source_file']=str(annual.relative_to(ROOT));scope['source_sha256']=digest(annual)
    scope['source_kind']='ANNUAL_DERIVED_CONTENT_MODERN_VERSION';scope['historical_version_qualified']=False
    special=next(r for r in read(PRIOR/'special_session_reuse_manifest.json')['archives'] if r['session']=='2021-11-04')
    sp,spmeta=load_bhav(ROOT/special['file'],'2021-11-04')
    extra=[dict(session='2021-11-04',symbol=r['SYMBOL'],isin=r['ISIN'],volume=int(r['TOTTRDQTY']),turnover=float(r['TOTTRDVAL']),
        open=float(r['OPEN']),high=float(r['HIGH']),low=float(r['LOW']),close=float(r['CLOSE']),series=r['SERIES'],
        source_file=special['file'],source_sha256=special['sha256'],source_kind='OFFICIAL_SPECIAL_SESSION_CURRENT_DOWNLOAD',historical_version_qualified=False) for r in sp if r['SERIES']=='EQ']
    scope=pd.concat([scope,pd.DataFrame(extra)],ignore_index=True)
    assert len(set(scope.session))==60 and not scope.duplicated(['symbol','isin','session']).any()
    allsources.append(dict(file=str(annual.relative_to(ROOT)),sha256=digest(annual),source_kind='EXISTING_ANNUAL_PROVIDER_PARQUET',
        source_observed_time='Prior free_sources receipts; no historical exact-version bound',historical_version_qualified=False))
    allsources.append(dict(special,reused_this_mission=True))
    fields=['session','symbol','series','isin','open','high','low','close','volume','turnover','source_file','source_sha256','source_kind','historical_version_qualified']
    table(B/'exact60_source_content_NOT_QUALIFIED.csv',scope[fields].to_dict('records'))
    groups=scope.groupby(['symbol','isin']).agg(slots=('session','nunique'),rows=('session','size'),minimum_volume=('volume','min'),median_turnover=('turnover','median'))
    listings={r['ISIN NUMBER']:r['DATE OF LISTING'] for r in master.to_dict('records')}
    listing_sessions={i:sum(pd.Timestamp(d)>=pd.to_datetime(day,format='%d-%b-%Y') and d<=info for d in cal) for i,day in listings.items()}
    master_counts=Counter(master['ISIN NUMBER']);qualification=[]
    for r in master.to_dict('records'):
        key=(r['SYMBOL'],r['ISIN NUMBER']);g=groups.loc[key] if key in groups.index else None
        slots=int(g.slots) if g is not None else 0
        positive=slots==60 and int(g.rows)==60 and float(g.minimum_volume)>0
        median=float(g.median_turnover) if positive else None
        paid=Decimal(r['PAID UP VALUE'])==Decimal(r['FACE VALUE'])
        reasons=['COMPLETE_MASTER_CHANGE_SCOPE_UNKNOWN','EXACT_BAR_VERSION_AVAILABILITY_UNKNOWN','COMPLETE_ACTION_UNIT_SCOPE_UNKNOWN','FULL_EXIT_PAYOFF_SCOPE_UNKNOWN','STABLE_SECURITY_LINEAGE_NOT_CERTIFIED']
        if r['SERIES']!='EQ':reasons.append('REPORTED_NON_EQ_SERIES')
        if not paid:reasons.append('PARTLY_PAID_SOURCE_FIELDS')
        if master_counts[r['ISIN NUMBER']]>1:reasons.append('MULTIPLE_MASTER_SERIES_SAME_ISIN')
        if listing_sessions[r['ISIN NUMBER']]<252:reasons.append('LESS_THAN252_SUPPORTED_LOCAL_LISTING_SESSIONS')
        if not positive:reasons.append('MISSING_EXACT60_POSITIVE_EQ_OBSERVATIONS')
        if median is not None and median<20000000:reasons.append('BELOW_PREDECLARED_LIQUIDITY')
        qualification.append(dict(symbol=r['SYMBOL'],reported_series=r['SERIES'],source_isin=r['ISIN NUMBER'],source_listing_date=r['DATE OF LISTING'],
            listing_session_count_content_only=listing_sessions[r['ISIN NUMBER']],paid_equals_face_as_reported=paid,
            identical_ISIN_exact60_slots=slots,positive60_content=positive,median_turnover_INR_content_only=median,
            source_isin_checksum_ok=isin_valid(r['ISIN NUMBER']),source_capture_available_before_cutoff=True,
            effective_cutoff_status='UNKNOWN',stable_security_lineage_qualified=False,qualified=False,reason=';'.join(reasons)))
    table(B/'security_qualification_matrix.csv',qualification)
    daily,daymeta=load_bhav(PRIOR/'raw/cm03JAN2022bhav.csv.zip',DAY)
    pr=load_pr(PRIOR/'raw/PR030122.zip')
    etfs={r.get('SYMBOL') for r in pr['etf']};smeseq={r.get('SYMBOL') for r in pr['sme']}
    observed=[r for r in daily if r['SERIES']=='EQ'];byday={r['SYMBOL']:r for r in observed};byisin={r['ISIN']:r for r in observed}
    recons=[];mastereq=set(eq.SYMBOL);traded=set(byday);allmaster=set(master.SYMBOL)
    for symbol in sorted(mastereq|traded):
        m=master[master.SYMBOL.eq(symbol)];d=byday.get(symbol)
        recons.append(dict(symbol=symbol,archived_master_series=';'.join(m.SERIES),archived_master_ISINs=';'.join(m['ISIN NUMBER']),
            daily_EQ_observed=d is not None,daily_isin=d['ISIN'] if d else None,
            listed_in_postsession_ETF_file=symbol in etfs,listed_in_postsession_SME_file=symbol in smeseq,
            isin_conflict=bool(d and not m.empty and d['ISIN'] not in set(m['ISIN NUMBER'])),
            note='Daily traded fact is not a complete preopen status certificate; keep source observations separate'))
    table(B/'master_vs_daily_EQ_reconciliation.csv',recons)
    daily_only=traded-mastereq;instrument_extra=traded-allmaster
    save(B/'reconstruction_counts.json',dict(master_rows=len(master),master_distinct_ISINs=master['ISIN NUMBER'].nunique(),
        master_distinct_symbols=master.SYMBOL.nunique(),master_series=master.SERIES.value_counts().to_dict(),
        reported_master_EQ_rows=len(eq),daily_traded_EQ_rows=len(observed),same_symbol_master_EQ_daily_EQ=len(mastereq&traded),
        master_EQ_not_traded_EQ=len(mastereq-traded),daily_EQ_not_master_EQ=len(daily_only),
        daily_EQ_only_postsession_ETF_count=len(daily_only&etfs),daily_EQ_only_nonETF=sorted(daily_only-etfs),
        daily_EQ_symbols_absent_all_master_series=len(instrument_extra),duplicate_master_ISINs=[i for i,n in master_counts.items() if n>1],
        master_EQ_partly_paid_rows=sum(r['reported_series']=='EQ' and not r['paid_equals_face_as_reported'] for r in qualification),
        information_session=info,exact60_sessions=window,source_rows_in60=len(scope),
        content_EQ_master_names_with60=int(sum(r['reported_series']=='EQ' and r['positive60_content'] for r in qualification)),
        content_EQ_master_names_with60_listing252_liquidity=int(sum(r['reported_series']=='EQ' and r['paid_equals_face_as_reported'] and r['positive60_content'] and r['listing_session_count_content_only']>=252 and r['median_turnover_INR_content_only']>=20000000 for r in qualification)),
        historically_qualified_securities=0,certified_selected100=[],performance_used=False))
    # Invoke the unchanged diagnostic with the actual empty/unknown full-pool
    # scope; it must deny before individual-member ranking can occur.
    result=frozen.liquid_universe([],[],decision_session=DAY,cutoff=CUTOFF,information_session=info,lookback_sessions=window,
        universe_scope=dict(source_hash_verified=True,source_sha256=arc['sha256'],source_version=arc['timestamp'],
            observed_at=arc['retrieved_at_utc'],availability_upper_bound=bound,bound_documented=True,
            contemporaneous_version_supported=True,completed_at=None,membership_export_complete=False))
    assert not result['selected'];save(B/'frozen_eligibility_denial.json',result)
    # All source comparisons are content-only and preserve both exact values.
    reconciliation=[]
    for day,path in [('2021-12-30',B/'raw/cm30DEC2021bhav.csv.zip'),('2021-12-31',B/'raw/cm31DEC2021bhav.csv.zip'),(DAY,PRIOR/'raw/cm03JAN2022bhav.csv.zip')]:
        content,_=load_bhav(path,day)
        if day==DAY:
            p=ROOT/'research_data/free_sources/v1/raw/tejhq/nse/year=2022/nse_2022.parquet';frame=pd.read_parquet(p)
            frame['session']=pd.to_datetime(frame.date).dt.strftime('%Y-%m-%d')
        else:frame=bars
        q=frame[frame.session.eq(day)&frame.series.eq('EQ')].set_index('symbol')
        for r in content:
            if r['SERIES']!='EQ' or r['SYMBOL'] not in q.index:continue
            provider=q.loc[r['SYMBOL']];bad=[]
            for raw,field in [('OPEN','open'),('HIGH','high'),('LOW','low'),('CLOSE','close'),('TOTTRDQTY','volume'),('TOTTRDVAL','turnover')]:
                if Decimal(r[raw])!=Decimal(str(provider[field])):bad.append(field)
            if r['ISIN']!=provider['isin']:bad.append('isin')
            if bad:reconciliation.append(dict(session=day,symbol=r['SYMBOL'],fields=';'.join(bad),official_row=json.dumps(r),provider_row=provider.to_json(),resolution='KEEP_BOTH_NO_OVERWRITE'))
    save(B/'adjacent_official_provider_reconciliation.json',dict(conflicts=reconciliation,all_conflicting_values_retained=True,source_overwrites=0,
        d_minus1_and_decision_day_used_only_for_identity_audit_not_liquidity=True))
    # Include positive non-survivors and terminal events regardless of whether
    # they would pass liquidity; no future survivor filter or payoff fallback.
    exits=[]
    for symbol in ['DHFL','LAKSHVILAS','SINTEX','GDL','MANGTIMBER','NTL','GTNTEX','PATSPINLTD','WINPRO']:
        m=master[master.SYMBOL.eq(symbol)];observed_series=sorted({r['SERIES'] for r in daily if r['SYMBOL']==symbol})
        exits.append(dict(symbol=symbol,archived_master_series=';'.join(m.SERIES),cutoff_day_observed_series=';'.join(observed_series),
            retained_events=';'.join(r['event'] for r in evt if r['symbol']==symbol),excluded_because_later_disappeared=False,
            status_by_cutoff='UNKNOWN_UNLESS_SEPARATELY_QUALIFIED',cash_or_conversion_payoff='UNKNOWN',
            terminal_treatment='NO_ZERO_NO_LAST_PRICE_NO_SURVIVOR_REMOVAL; UNKNOWN_LABEL_COUNTS_AGAINST_GATE'))
    table(B/'exit_and_non_survivor_coverage.csv',exits)
    # Bind reused positive action/identity sources; they do not establish a
    # complete no-action/no-exit history for every candidate.
    for p in [ROOT/'outputs/rama_x_ax2_official_recovery/v1/dated_split_identity_evidence.csv',
        ROOT/'research_data/free_sources/v1/actions/nse_2017_2023.parquet',
        PRIOR/'raw/DHFL_SUSPENSION.pdf',PRIOR/'raw/DHFL_DELISTING.pdf',PRIOR/'raw/LAKSHVILAS_SUSPENSION.pdf',PRIOR/'raw/SINTEX_CANCELLATION_ISSUER_PA.pdf']:
        allsources.append(dict(file=str(p.relative_to(ROOT)),sha256=digest(p),source_kind='REUSED_PRIOR_POSITIVE_ACTION_EXIT_EVIDENCE',
            provenance='Prior sealed source receipts; retain original retrieval clocks',complete_scope=False))
    save(B/'raw_evidence_manifest.json',dict(created_at_utc=now(),artifacts=allsources,new_requests=20,paid_cost=0,
        raw_originals_retained=True,original_publication_times_not_inferred=True,independent_bound_only_for_exact_archived_master=True))
    print(json.dumps(read(B/'reconstruction_counts.json'),indent=2))


if __name__=='__main__':main()
