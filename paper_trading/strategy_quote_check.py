"""One explicitly requested, bounded Upstox verification; no feed loop or callback."""
import asyncio,gzip,io,json,hashlib,uuid
from datetime import datetime,timezone,timedelta
from pathlib import Path
import httpx
from .b3_config import Settings,silence_upstream_logs
from .b3_connectivity import STATUS_URL,MASTER_URL,AUTH_URL,SafeConnect,trusted_socket,http_failure
from .b3_provider import PilotProvider
from .b3_universe import resolve
from .live_strategies import ShadowEvaluator
from .paper_strategy_bridge import bindings,strategy_window
from .strategy_completion import LEGACY_IDENTITY,value_account,legacy_review,safe_preview

def now():return datetime.now(timezone.utc)
def store(directory,name,raw):
    path=Path(directory)/name;path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)
    path.chmod(0o600)
    return dict(file=name,sha256=hashlib.sha256(raw).hexdigest(),received_at=now().isoformat())

async def check(settings, account, directory, *, client_factory=httpx.AsyncClient, connector=SafeConnect, clock=now):
    silence_upstream_logs();b=bindings();raw_account=account.account();at=clock()
    r=dict(started_at=at.isoformat(),provider='Upstox',authentication='NOT_ATTEMPTED',
        exchange_status='UNKNOWN',session_confirmed=False,http_requests=0,websocket_connections=0,
        requested_keys=[],observations_received=0,eligible_quotes_at_observation=0,retries=0,
        maximum_keys=16,maximum_frames=32,maximum_receive_seconds=10,maximum_total_seconds=55,
        connected_now=False,quotes=[],sources=[],execution_enabled=False,mode='PREVIEW_ONLY',
        account_id='AUTHORIZED_LIVE',epoch=raw_account.get('epoch'),revision=raw_account.get('revision'),
        account_mutation=False,virtual_orders=0,brokerage_orders=0)
    def finish():
        r['finished_at']=clock().isoformat();r['current_eligible_quotes']=0
        r['session_reasons']=strategy_window(b['strategies']['S2'],clock())
        r['classification']=('BLOCKED_PENDING_EXTERNAL_SOURCE' if r.get('error') else
            'BLOCKED_PENDING_SESSION' if r['session_reasons'] or not r['session_confirmed'] else
            'BLOCKED_PENDING_EXTERNAL_SOURCE' if r['eligible_quotes_at_observation']<len(r['requested_keys']) else
            'BLOCKED_PENDING_HUMAN_AUTHORIZATION' if r.get('legacy_review',{}).get('positions') else 'RESOLVED_BY_ADMISSIBLE_EVIDENCE')
        r['connection_note']='Bounded check is closed. Observation-time eligibility never represents a currently connected provider.'
        return r
    if not settings.enabled or not settings.token or settings.error:
        r.update(error='AUTHORIZED_SETTINGS_UNAVAILABLE',classification='BLOCKED_PENDING_EXTERNAL_SOURCE')
        return finish()|dict(classification='BLOCKED_PENDING_EXTERNAL_SOURCE')
    try:
        async with client_factory(timeout=httpx.Timeout(8),follow_redirects=False) as c:
            headers={'Authorization':'Bearer '+settings.token,'Accept':'application/json'}
            r['http_requests']+=1;response=await c.get(STATUS_URL,headers=headers)
            r['status_http']=response.status_code
            if response.status_code!=200:r['error']=http_failure(response.status_code);return finish()
            body=response.json()
            if body.get('status')!='success':raise ValueError('status')
            status=body.get('data',{}).get('status')
            r.update(authentication='SUCCESS',exchange_status=status if status in ['NORMAL_OPEN','NORMAL_CLOSE','PRE_OPEN_START','PRE_OPEN_END','CLOSING_START','CLOSING_END'] else 'UNKNOWN',
                status_observed_at=clock().isoformat(),session_confirmed=status=='NORMAL_OPEN')
            r['sources'].append(store(directory,'status.json',response.content)|dict(url=STATUS_URL))
            r['session_reasons']=strategy_window(b['strategies']['S2'],clock())
            if not r['session_confirmed'] or r['session_reasons']:return finish()
            # Exact strategy identities plus held legacy identity; no symbol-only routing.
            ids=dict(b['strategies']['S2']['identities'])
            for p in raw_account.get('positions',[]):
                if p['symbol'] not in ids:
                    if p['symbol'] not in LEGACY_IDENTITY:r['error']='HELD_SECURITY_IDENTITY_REVIEW_REQUIRED';return finish()
                    ids[p['symbol']]=LEGACY_IDENTITY[p['symbol']]
            if len(ids)>16:r['error']='BOUNDED_UNIVERSE_EXCEEDED';return finish()
            r['http_requests']+=1
            async with c.stream('GET',MASTER_URL) as response:
                response.raise_for_status();parts=[];size=0
                async for chunk in response.aiter_bytes():
                    size+=len(chunk)
                    if size>32000000:raise ValueError('master size')
                    parts.append(chunk)
            raw=b''.join(parts)
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:expanded=f.read(100000001)
            if len(expanded)>100000000:raise ValueError('expanded size')
            mapping,report=resolve(json.loads(expanded),ids)
            r['sources'].append(store(directory,'NSE.json.gz',raw)|dict(url=MASTER_URL))
            r['identity_checks']={s:dict(expected=ids[s],current=v['current_identity'],
                qualified=bool(v['current_identity'] and all(v['current_identity'][k]==ids[s][k] for k in ['isin','instrument_key']))) for s,v in report.items()}
            if not all(x['qualified'] for x in r['identity_checks'].values()):r['error']='CURRENT_IDENTITY_CONFLICT';return finish()
            r['http_requests']+=1;response=await c.get(AUTH_URL,headers=headers)
            if response.status_code!=200:r['error']=http_failure(response.status_code);return finish()
            url=response.json()['data']['authorized_redirect_uri']
            if not trusted_socket(url):raise ValueError('socket')
            provider=PilotProvider(ids,Settings(token=settings.token,enabled=True),mapping,clock=clock)
            provider.mapping_report={s:dict(mapping_expires_at=(clock()+timedelta(hours=24)).isoformat()) for s in ids}
            assert provider.on_quote is None
            evaluator=ShadowEvaluator(provider,account,ids,clock)
            try:
                async with connector(url,open_timeout=8,close_timeout=3,ping_interval=None,max_size=2000000,max_queue=8) as ws:
                    r['websocket_connections']=1
                    provider.state='CONNECTED';provider.socket_verified=True;provider.auth_verified=True
                    provider.market_state='MARKET_OPEN';provider.status_time=int(datetime.fromisoformat(r['status_observed_at']).timestamp()*1000)
                    keys=sorted(mapping);r['requested_keys']=keys
                    await ws.send(json.dumps(dict(guid=str(uuid.uuid4()),method='sub',data=dict(mode='ltpc',instrumentKeys=keys))).encode())
                    end=asyncio.get_running_loop().time()+10
                    for i in range(32):
                        left=end-asyncio.get_running_loop().time()
                        if left<=0:break
                        try:payload=await asyncio.wait_for(ws.recv(),timeout=left)
                        except asyncio.TimeoutError:break
                        if isinstance(payload,bytes):
                            # Raw market-feed audit is a separate existing opt-in
                            # permission. Private display alone never enables it.
                            if settings.audit:r['sources'].append(store(directory,f'frame_{i:02}.protobuf',payload))
                            provider.decode(payload)
                        if len(provider.latest)==len(keys):break
                    at,status,quotes,portfolio=evaluator.snapshot();portfolio['fee_bps']=raw_account['fee_bps']
                    r.update(observed_at=at.isoformat(),provider_at_observation=status,
                        observations_received=provider.observations,eligible_quotes_at_observation=sum(q.eligible for q in quotes),quotes=[q.model_dump() for q in quotes])
                    current=account.account()
                    if current!=raw_account:r['error']='ACCOUNT_CHANGED_DURING_CHECK';return finish()
                    values=value_account(raw_account,{q.symbol:q for q in quotes},status,ids,at)
                    r['valuation_at_observation']=values
                    r['legacy_review']=legacy_review(raw_account,values,b['strategies']['S2'])
                    r['previews_at_observation']={s:safe_preview(b['strategies'][s],{q.symbol:q for q in quotes},portfolio,status,at) for s in ['S1','S2']}
                    await ws.send(json.dumps(dict(guid=str(uuid.uuid4()),method='unsub',data=dict(instrumentKeys=keys))).encode())
            finally:
                provider.state='DISCONNECTED';provider.socket_verified=False;provider.status_time=None
    except Exception:
        r['error']='BOUNDED_NETWORK_OR_PROTOCOL_FAILURE'
    return finish()

async def bounded(*args,**kwargs):
    try:return await asyncio.wait_for(check(*args,**kwargs),timeout=55)
    except asyncio.TimeoutError:return dict(classification='BLOCKED_PENDING_EXTERNAL_SOURCE',error='BOUNDED_CHECK_TIMEOUT',
        connected_now=False,current_eligible_quotes=0,execution_enabled=False,mode='PREVIEW_ONLY',virtual_orders=0,brokerage_orders=0,finished_at=now().isoformat())
