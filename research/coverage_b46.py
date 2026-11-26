"""Bounded authorized coverage inspection; never writes B4.5 state or forecasts.

python -m research.coverage_b46 plan|acquire|report
"""
import argparse,gzip,json,hashlib,os,time
from datetime import date,timedelta
from pathlib import Path
from paper_trading.b3_config import ROOT,load_settings,silence_upstream_logs
from research.prospective_b45.provider import HistoricalCandleSource,SourceFailure
from research.prospective_b45.data import normalize
from research.prospective_b45.ledger import clock
from research.nse_data_recovery.controls import digest,json_new

OUT=ROOT/'outputs/b4_6/v1'
OLD=ROOT/'outputs/b4_5/v1'
START='2026-01-02';END='2026-10-23'
HOLIDAYS={'2026-'+x for x in ['01-26','03-03','03-26','03-31','04-03','04-14','05-01','05-28','06-26','09-14','10-02','10-20','11-10','11-24','12-25']}
def sessions():
    d=date.fromisoformat(START);result=[]
    while str(d)<=END:
        if d.weekday()<5 and str(d) not in HOLIDAYS:result.append(str(d))
        d+=timedelta(days=1)
    return result
def universe():
    return json.loads((OLD/'snapshots/final-v1/current_master_resolution.json').read_text())['report']
def ordered():return ['ICICIBANK','INFY']+sorted(set(universe())-{'ICICIBANK','INFY'})
def plan():
    OUT.mkdir(parents=True,exist_ok=True)
    seal=json.loads((OLD/'completion_receipt.json').read_text())['sha256']
    assert all((ROOT/p).is_file() and digest(ROOT/p)==h for p,h in seal.items()),'B4.5 seal changed'
    if not (OUT/'before.json').exists():
        st=(ROOT/'.env').stat()
        json_new(OUT/'before.json',dict(files=seal,env_metadata=dict(mode=st.st_mode,size=st.st_size,mtime_ns=str(st.st_mtime_ns),inode=st.st_ino),runtime={str(p.relative_to(ROOT)):digest(p) for p in (ROOT/'paper_trading/runtime').glob('*') if p.is_file()}))
    p=dict(version='B46_BOUNDED_COVERAGE_V1',start=START,end=END,order=ordered(),daily_requests=80,additional_action_requests=38,
        max_initial_requests=118,max_total_attempts=236,concurrency=1,timeout_seconds=12,minimum_spacing_seconds=.5,retry='Existing client max2 attempts; stop401/403/429; no automatic whole-job retry',
        calendar_source='https://nsearchives.nseindia.com/content/circulars/CMTR71775.pdf',scheduled_regular_sessions=sessions(),
        calendar_status='BASE_SCHEDULE_ONLY_ADDITIONAL_CLOSURES_AND_SPECIAL_SESSIONS_REQUIRE_RECONCILIATION',
        prior_daily_window='2026-10-13..2026-10-23; intentional10-calendar-day pilot',minimum_closes=127,minimum_returns=126,minimum_stocks=15,mode='OFF',prediction_authorization=False)
    if not (OUT/'plan.json').exists():json_new(OUT/'plan.json',p)
    return p
def fetch(source,symbol,kind,key,snapshot):
    target=OUT/'requests'/f'{symbol}.{kind}.{snapshot}.json'
    if target.exists():
        r=json.loads(target.read_text());raw=(OUT/r['file']).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=r['sha256']:raise ValueError('cached response hash mismatch')
        return json.loads(raw),r
    started=clock().isoformat();raw,meta=source.get(kind,key,START,END);h=hashlib.sha256(raw).hexdigest();p=OUT/'private'/f'{h}.json';p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():
        fd=os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
        with os.fdopen(fd,'wb') as f:f.write(raw)
    r=meta|dict(symbol=symbol,instrument_key=key,kind=kind,snapshot=snapshot,started_at=started,sha256=h,file=str(p.relative_to(OUT)),requested_start=START,requested_end=END,source_published_at=None)
    json_new(target,r);return json.loads(raw),r
def inspect(body,key):
    if body.get('status')!='success' or not isinstance(body.get('data',{}).get('candles'),list):raise ValueError('invalid provider envelope')
    bars={};rejected=[]
    for row in body['data']['candles']:
        try:
            b=normalize(row,key);d=b['session_date']
            if not START<=d<=END:raise ValueError('out-of-request session')
            if d in bars and bars[d]!=b:raise ValueError('conflicting duplicate')
            bars[d]=b
        except (ValueError,TypeError,KeyError):rejected.append('INVALID_OR_CONFLICTING_DAILY_RECORD')
    return bars,rejected
def acquire():
    plan();silence_upstream_logs();source=HistoricalCandleSource(load_settings());u=universe()
    for index,symbol in enumerate(ordered()):
        key=u[symbol]['current_identity']['instrument_key']
        try:
            a,ra=fetch(source,symbol,'daily',key,1);ba,errors=inspect(a,key)
            if index<2 and len(ba)<127:
                json_new(OUT/f'{symbol}.pilot-stop.json',dict(reason='PILOT_RAW_COVERAGE_BELOW127',rows=len(ba)));break
            time.sleep(2.1);b,rb=fetch(source,symbol,'daily',key,2)
            if symbol not in ('ICICIBANK','INFY'):fetch(source,symbol,'actions',key,1)
            print(symbol,len(ba),'validated raw dates; not certified',flush=True)
        except SourceFailure as e:
            json_new(OUT/'failures'/f'{symbol}.{clock().strftime("%H%M%S%f")}.json',dict(symbol=symbol,reason=str(e),observed_at=clock().isoformat()))
            if str(e) in ('AUTHENTICATION_REJECTED','ACCESS_DENIED','RATE_LIMITED_STOP','SOURCE_CONFIGURATION_UNAVAILABLE'):break
    report()
def report():
    rows=[];expected=set(sessions());u=universe()
    for symbol in ordered():
        key=u[symbol]['current_identity']['instrument_key'];paths=[OUT/'requests'/f'{symbol}.daily.{n}.json' for n in (1,2)];bars=[];receipts=[];errors=[]
        for p in paths:
            if p.exists():
                r=json.loads(p.read_text());raw=(OUT/r['file']).read_bytes();assert hashlib.sha256(raw).hexdigest()==r['sha256'];b,err=inspect(json.loads(raw),key);bars.append(b);receipts.append(r);errors+=err
        b=bars[-1] if bars else {};dates=sorted(b);missing=sorted(expected-set(dates));jumps=[d for a,d in zip(dates,dates[1:]) if abs(b[d]['close']/b[a]['close']-1)>.30]
        same=len(bars)==2 and bars[0]==bars[1] and (date.fromisoformat(END)>=date.fromisoformat(dates[-1]) if dates else False)
        row=dict(symbol=symbol,instrument_key=key,raw_closes=len(dates),numeric_valid_closes=len(dates),at_least127=len(dates)>=127,missing_base_schedule=missing,unexpected_dates=sorted(set(dates)-expected),
            latest_returned=dates[-1] if dates else None,missing_latest=END not in b,identical_snapshots=same,revisions=len(bars)==2 and bars[0]!=bars[1],rejected_records=errors,large_unit_jumps=jumps,
            price_basis='UNKNOWN',identity_history='UNSUPPORTED',action_coverage='UNSUPPORTED',qualified_returns=0,qualified_features=False,
            reasons=['IDENTITY_INTERVAL_UNSUPPORTED','ACTION_ABSENCE_AND_ADJUSTMENT_BASIS_UNSUPPORTED','VENDOR_TO_PROVIDER_FEATURE_SEMANTICS_UNVERIFIED','CALENDAR_ADDITIONAL_NOTICES_NOT_RECONCILED']+(['LATEST_CUTOFF_MISSING'] if END not in b else [])+(['INSUFFICIENT_RAW_HISTORY'] if len(dates)<127 else []))
        rows.append(row)
    result=dict(version='B46_COVERAGE_V1',stocks_requested=len({p.name.split('.')[0] for p in (OUT/'requests').glob('*.daily.*.json')}),daily_successes=len(list((OUT/'requests').glob('*.daily.*.json'))),unique_candles=sum(r['raw_closes'] for r in rows),stocks_with127_raw=sum(r['at_least127'] for r in rows),
        calendar_qualified=0,identity_action_qualified=0,feature_qualified=0,mode='OFF',genuine_predictions=0,genuine_outcomes=0,inference='ABSTAIN',rows=rows)
    target=OUT/('coverage.'+hashlib.sha256(json.dumps(result,sort_keys=True).encode()).hexdigest()+'.json')
    if not target.exists():json_new(target,result)
    print(json.dumps({k:v for k,v in result.items() if k!='rows'},indent=2));return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('command',choices=['plan','acquire','report']);a=p.parse_args()
    print(json.dumps(plan(),indent=2)) if a.command=='plan' else acquire() if a.command=='acquire' else report()
