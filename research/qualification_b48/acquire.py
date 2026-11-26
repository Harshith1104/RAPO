"""Bounded original-byte GETs. No market/broker mutations or secret output."""
import gzip,hashlib,io,json,os,time
from pathlib import Path
import httpx
from paper_trading.b3_config import ROOT,Settings,load_settings,silence_upstream_logs
from research.prospective_b45.provider import HistoricalCandleSource,SourceFailure
from research.prospective_b45.ledger import clock
from research.nse_data_recovery.controls import json_new,digest
from .prepare import OUT

def private(raw,suffix):
    h=hashlib.sha256(raw).hexdigest();p=OUT/'private'/f'{h}.{suffix}';p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists():assert digest(p)==h
    else:
        fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb') as f:f.write(raw)
    return str(p.relative_to(ROOT)),h

def official():
    # Ordinary public exchange URLs, no cookies/headers impersonation/proxy or
    # retry. URLs are templates, never proof of acquisition without actual bytes.
    targets=[('equity_master','https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv'),
        ('cutoff_bhavcopy','https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_20261023_F_0000.csv.zip'),
        ('window_anchor_bhavcopy','https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_20260116_F_0000.csv.zip')]
    for name,url in targets:
        p=OUT/'requests'/f'{name}.json'
        if p.exists():continue
        rec=dict(kind=name,url=url,started_at=clock().isoformat(),attempts=1,authorized_public_get=True)
        try:
            with httpx.Client(timeout=12,follow_redirects=False) as c:
                with c.stream('GET',url) as response:
                    rec['http_status']=response.status_code
                    if response.status_code!=200:rec['status']='UNAVAILABLE_HTTP_'+str(response.status_code)
                    else:
                        chunks=[];size=0
                        for part in response.iter_bytes():
                            size+=len(part)
                            if size>8_000_000:raise ValueError('bounded response limit')
                            chunks.append(part)
                        raw=b''.join(chunks);rec['file'],rec['sha256']=private(raw,'zip' if 'bhavcopy' in name else 'csv');rec['bytes']=len(raw);rec['status']='BYTES_RECEIVED_NOT_YET_VALIDATED'
        except (httpx.HTTPError,ValueError):rec['status']='UNAVAILABLE_TIMEOUT_OR_TRANSFER_VALIDATION'
        rec['retrieved_at']=clock().isoformat();json_new(p,rec);print(name,rec['status'],flush=True);time.sleep(.5)

def provider_master():
    p=OUT/'requests/upstox_master.json'
    if p.exists():return
    silence_upstream_logs();source=HistoricalCandleSource(Settings());rec=dict(kind='master',started_at=clock().isoformat())
    try:
        raw,meta=source.get('master');file,h=private(raw,'gz')
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as z:expanded=z.read(100_000_001)
        if len(expanded)>100_000_000:raise ValueError('expanded master limit')
        body=json.loads(expanded);assert isinstance(body,list)
        rec.update(meta,file=file,sha256=h,status='VALIDATED_MASTER_BYTES',records=len(body))
    except SourceFailure as e:rec.update(status=str(e),retrieved_at=clock().isoformat())
    except (ValueError,OSError,AssertionError):rec.update(status='MASTER_VALIDATION_FAILED',retrieved_at=clock().isoformat())
    json_new(p,rec);print('Upstox master',rec['status'],flush=True)

def refresh(expand=False):
    # Only the existing credential loader reads .env. No token, exception string,
    # request headers, account state or provider error body is ever journaled.
    silence_upstream_logs();plan=json.loads((OUT/'evidence_plan.json').read_text());source=HistoricalCandleSource(load_settings())
    if (OUT/'provider_stop.json').exists():print('Provider stopped previously; no retry');return
    rows={r['symbol']:r for r in json.loads((ROOT/'outputs/b4_7/v1/eligibility_matrix.json').read_text())}
    symbols=plan['expansion_order'] if expand else plan['primary_cohort']
    if expand and not (OUT/'expansion_decision.json').exists():
        json_new(OUT/'expansion_decision.json',dict(recorded_at=clock().isoformat(),rule_unchanged=True,order=symbols,
            reason='Primary cohort current bars refreshed; independent full-window identity/basis not established by sampled anchor. Assess remaining frozen candidates without performance selection.',
            additional_calls_bound=36,additional_official_queries=0,scope='Same existing authorized GETs; no new search budget or model changes'))
    for symbol in symbols:
        key=rows[symbol]['instrument_key']
        for kind,n in [('daily',1),('daily',2),('actions',1)]:
            p=OUT/'requests'/f'{symbol}.{kind}.{n}.json'
            if p.exists():continue
            started=clock().isoformat()
            try:
                raw,meta=source.get(kind,key,'2026-10-13','2026-10-23');body=json.loads(raw)
                if body.get('status')!='success':raise ValueError('invalid envelope')
                file,h=private(raw,'json');json_new(p,dict(meta,symbol=symbol,instrument_key=key,kind=kind,snapshot=n,file=file,sha256=h,started_at=started,requested_start='2026-10-13',requested_end='2026-10-23',status='RECEIVED_FOR_VALIDATION',source_published_at=None))
                print(symbol,kind,n,'received',flush=True);time.sleep(2.1 if kind=='daily' else .5)
            except SourceFailure as e:
                reason=str(e);json_new(p,dict(symbol=symbol,kind=kind,status=reason,started_at=started,retrieved_at=clock().isoformat()))
                if reason in plan['fixed_budget']['stop_provider_on']:
                    json_new(OUT/'provider_stop.json',dict(reason=reason,at=clock().isoformat(),symbol=symbol,operation=kind,no_further_provider_requests=True,user_action='Refresh authorized market-data credentials through the existing secure setup; never paste a token into chat. No acquisition or inference success claimed.'))
                    print('Provider stopped:',reason,flush=True);return
            except (ValueError,OSError):
                json_new(p,dict(symbol=symbol,kind=kind,status='VALIDATION_FAILED',started_at=started,retrieved_at=clock().isoformat()));return

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('command',choices=['official','master','refresh','expand']);a=p.parse_args()
    if a.command=='official':official()
    elif a.command=='master':provider_master()
    else:refresh(a.command=='expand')
