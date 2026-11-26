"""One bounded explicit source probe; new private files only, no ledger writes.

Use the existing secure backend loader. Never print settings, headers, response
errors or transport exceptions. This is not a collector or provider refresh job.
"""
import gzip,hashlib,io,json,os,time
from datetime import datetime,timezone
from pathlib import Path
from paper_trading.b3_config import ROOT,Settings,load_settings,silence_upstream_logs
from research.prospective_b45.provider import HistoricalCandleSource,SourceFailure
from paper_trading.b3_universe import resolve
from research.prospective_b45.data import normalize

OUT=ROOT/'outputs/rama_live_signal_qualification/v1'
def now():return datetime.now(timezone.utc).isoformat()
def save(name,value):
    p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def private(raw,suffix):
    h=hashlib.sha256(raw).hexdigest();p=OUT/'private'/f'{h}.{suffix}';p.parent.mkdir(parents=True,exist_ok=True)
    if not p.exists():
        fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'wb') as f:f.write(raw)
    return str(p.relative_to(ROOT)),h
def main():
    save('acquisition_plan.json',dict(created_at=now(),mode='EXPLICIT_READ_ONLY_SHADOW_QUALIFICATION',
        maximum_logical_calls=dict(public_Upstox_master=1,pilot_daily=2,pilot_actions=1),pilot='ICICIBANK',
        selection='First symbol in existing B48 V3 evidence review, no score/outcome selection',
        requested_interval=['2026-01-16','2026-10-30'],maximum_attempts_per_call=2,existing_client_timeout_seconds=12,
        stop_on=['AUTHENTICATION_REJECTED','ACCESS_DENIED','RATE_LIMITED_STOP','SOURCE_CONFIGURATION_UNAVAILABLE'],
        no_retries_after_access_denial=True,no_feed_connection=True,no_background_jobs=True,
        limited_pilot_reason='Current complete-universe action/identity/basis extension is absent. A pilot tests access/completion without pretending to qualify the whole cross-section.',
        permission_scope='User-authorized existing private market-data GETs for local read-only research; no distribution or order entitlement inferred'))
    silence_upstream_logs()
    from paper_trading.live_strategies import catalog
    universe=catalog()['trained_rank_universe']
    from paper_trading.research_adapter import ResearchAdapter
    instruments=ResearchAdapter().instruments
    master=HistoricalCandleSource(Settings());master_receipt=dict(operation='public_master',started_at=now(),credential_used=False)
    current={}
    try:
        raw,meta=master.get('master');file,h=private(raw,'gz')
        with gzip.GzipFile(fileobj=io.BytesIO(raw)) as g:expanded=g.read(100_000_001)
        if len(expanded)>100_000_000:raise ValueError('MASTER_TOO_LARGE')
        current,report=resolve(json.loads(expanded),instruments)
        save('current_identity.json',dict(observed_at=meta['retrieved_at'],source_url=meta['url'],source_sha256=h,
            source_file=file,mapping=current,instruments=report,active_mapping_modified=False,
            historical_continuity_inferred=False,trained_universe=universe))
        master_receipt.update(meta,status='VALIDATED_PUBLIC_MASTER',file=file,sha256=h,mapped=len(current))
    except SourceFailure as exc:master_receipt.update(status=str(exc),finished_at=now())
    except (ValueError,OSError,KeyError,TypeError):master_receipt.update(status='PUBLIC_MASTER_VALIDATION_FAILED',finished_at=now())
    save('requests/master.json',master_receipt)
    settings=load_settings()  # Only this existing secure loader accesses .env.
    save('source_access.json',dict(checked_at=now(),secure_backend_loader_used=True,credential_values_logged=False,
        credential_file_modified=False,enabled=settings.enabled,configured=bool(settings.token),configuration_error=settings.error,
        authenticated_access_tested=False,permission_scope='Existing private read-only market-data access; endpoint-specific acceptance still required'))
    pilot=next(((key,row) for key,row in current.items() if row['symbol']=='ICICIBANK'),None)
    summary=dict(public_master=master_receipt['status'],secure_loader_used=True,
        new_daily_candles_received=0,new_action_records_received=0,logical_authenticated_requests=0,
        new_LTPC_observations=0,current_identity_resolved=bool(pilot),stop_reason=None)
    if not pilot:
        summary['stop_reason']='CURRENT_PILOT_IDENTITY_UNAVAILABLE';save('acquisition_summary.json',summary);print(json.dumps(summary));return
    if settings.error or not settings.enabled or not settings.token:
        summary['stop_reason']='SOURCE_CONFIGURATION_UNAVAILABLE';save('acquisition_summary.json',summary);print(json.dumps(summary));return
    key,row=pilot;source=HistoricalCandleSource(settings)
    snapshots=[]
    for kind,number in [('daily',1),('daily',2),('actions',1)]:
        receipt=dict(kind=kind,snapshot=number,symbol='ICICIBANK',instrument_key=key,started_at=now(),source_published_at=None)
        summary['logical_authenticated_requests']+=1
        try:
            raw,meta=source.get(kind,key,'2026-01-16','2026-10-30')
            body=json.loads(raw)
            if body.get('status')!='success':raise ValueError('INVALID_ENVELOPE')
            file,h=private(raw,'json');receipt.update(meta,file=file,sha256=h,status='RECEIVED_VALIDATED_ENVELOPE')
            if kind=='daily':
                bars=[normalize(r,key) for r in body['data']['candles']]
                dates=[r['session_date'] for r in bars]
                if len(dates)!=len(set(dates)) or any(d<'2026-01-16' or d>'2026-10-30' for d in dates):raise ValueError('DATE_SCOPE_OR_DUPLICATE')
                receipt.update(rows=len(bars),latest_session=max(dates) if dates else None)
                summary['new_daily_candles_received']+=len(bars)
                snapshots.append(dict(receipt=receipt,bars=bars))
            else:
                if not isinstance(body.get('data'),list):raise ValueError('ACTION_ENVELOPE')
                receipt['records']=len(body['data']);summary['new_action_records_received']=len(body['data'])
            # Keep genuine receive times, not inferred original publication.
        except SourceFailure as exc:
            receipt.update(status=str(exc),finished_at=now());summary['stop_reason']=str(exc)
        except (ValueError,KeyError,TypeError,OSError):
            receipt.update(status='RESPONSE_VALIDATION_FAILED',finished_at=now());summary['stop_reason']='RESPONSE_VALIDATION_FAILED'
        save(f'requests/ICICIBANK.{kind}.{number}.json',receipt)
        if summary['stop_reason']:break
        if kind=='daily' and number==1:time.sleep(2.1)
    save('pilot_snapshots.json',snapshots)
    save('acquisition_summary.json',summary)
    print(json.dumps(summary))
if __name__=='__main__':main()
