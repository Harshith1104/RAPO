"""Bounded cohort GETs through the existing secure loader; no writes elsewhere."""
import hashlib,json,os,time
from datetime import datetime,timezone
from paper_trading.b3_config import ROOT,load_settings,silence_upstream_logs
from research.prospective_b45.provider import HistoricalCandleSource,SourceFailure
from research.prospective_b45.data import normalize

OUT=ROOT/'outputs/rama_live_cutoff_extension/v1'
PRIOR=ROOT/'outputs/rama_live_signal_qualification/v1'
def now():return datetime.now(timezone.utc).isoformat()
def read(path):return json.loads(path.read_text())
def save(name,value):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def private(raw):
    h=hashlib.sha256(raw).hexdigest();p=OUT/'private'/f'{h}.json';p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():
        fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb') as f:f.write(raw)
    return str(p.relative_to(ROOT)),h
def main():
    plan=read(OUT/'cohort_plan.json');save('provider_run_started.json',dict(started_at=now(),cohort=plan['cohort'],
        maximum_new_logical_GETs=42,existing_pilot='ICICIBANK',secure_loader_only=True,
        publication_timestamps_inferred=False,private_local_read_only_scope=True,provider_permissions_modified=False))
    mapping=read(PRIOR/'current_identity.json');cut=plan['cutoff']
    if (datetime.now(timezone.utc)-datetime.fromisoformat(mapping['observed_at'])).total_seconds()>86400:
        save('provider_summary.json',dict(status='BLOCKED_CURRENT_MASTER_EXPIRED',requests=0));return
    silence_upstream_logs();settings=load_settings();source=HistoricalCandleSource(settings)
    summary=dict(started_at=now(),requests=0,new_candle_observations=0,new_action_records=0,completed_symbols=[],
        reused_pilot='ICICIBANK',secure_loader_used=True,credentials_logged=False,orders=0,stop_reason=None)
    snapshots={'ICICIBANK':read(PRIOR/'pilot_snapshots.json')}
    if settings.error or not settings.enabled or not settings.token:
        summary['stop_reason']='SOURCE_CONFIGURATION_UNAVAILABLE';save('provider_summary.json',summary);return
    for symbol in plan['cohort']:
        if symbol=='ICICIBANK':continue
        identity=mapping['instruments'][symbol]['current_identity']
        if not identity:summary['stop_reason']='CURRENT_IDENTITY_MISSING:'+symbol;break
        key=identity['instrument_key'];snapshots[symbol]=[]
        for kind,number in [('daily',1),('daily',2),('actions',1)]:
            rec=dict(symbol=symbol,instrument_key=key,kind=kind,snapshot=number,started_at=now(),source_published_at=None)
            summary['requests']+=1
            try:
                raw,meta=source.get(kind,key,'2026-01-16',cut);body=json.loads(raw)
                if body.get('status')!='success':raise ValueError('UNSUCCESSFUL_ENVELOPE')
                file,h=private(raw);rec.update(meta,file=file,sha256=h,status='RECEIVED_FOR_VALIDATION')
                if kind=='daily':
                    bars=[normalize(r,key) for r in body['data']['candles']]
                    dates=[b['session_date'] for b in bars]
                    if len(dates)!=len(set(dates)) or any(d<'2026-01-16' or d>cut for d in dates):raise ValueError('DATE_SCOPE')
                    rec.update(rows=len(bars),latest_session=max(dates) if dates else None)
                    snapshots[symbol].append(dict(receipt=rec,bars=bars));summary['new_candle_observations']+=len(bars)
                else:
                    if not isinstance(body['data'],list):raise ValueError('ACTION_SCHEMA')
                    rec['records']=len(body['data']);summary['new_action_records']+=len(body['data'])
            except SourceFailure as exc:rec.update(status=str(exc),finished_at=now());summary['stop_reason']=str(exc)
            except (ValueError,KeyError,TypeError,OSError):rec.update(status='RESPONSE_VALIDATION_FAILED',finished_at=now());summary['stop_reason']='RESPONSE_VALIDATION_FAILED'
            save(f'requests/{symbol}.{kind}.{number}.json',rec)
            print(symbol,kind,number,rec['status'],flush=True)
            if summary['stop_reason']:break
            if kind=='daily' and number==1:time.sleep(2.1)
        if summary['stop_reason']:break
        summary['completed_symbols'].append(symbol)
    summary['finished_at']=now();save('cohort_snapshots.json',snapshots);save('provider_summary.json',summary)
    print(json.dumps(summary),flush=True)
if __name__=='__main__':main()
