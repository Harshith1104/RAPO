"""One explicit private Upstox check; bounded subscription, no account callback."""
import asyncio,gzip,json,hashlib,uuid
from datetime import datetime,timezone,timedelta
from pathlib import Path
import httpx
from paper_trading.b3_config import ROOT,load_settings,Settings,silence_upstream_logs
from paper_trading.b3_connectivity import MASTER_URL,STATUS_URL,AUTH_URL,SafeConnect,trusted_socket,http_failure
from paper_trading.b3_universe import resolve
from paper_trading.b3_provider import PilotProvider
from paper_trading.paper_strategy_bridge import bindings
OUT=ROOT/'outputs/rama_live_paper_operational_readiness/v1'
def stamp():return datetime.now(timezone.utc).isoformat()
def digest(raw):return hashlib.sha256(raw).hexdigest()
async def probe(settings,*,client_factory=httpx.AsyncClient,connector=SafeConnect):
    silence_upstream_logs();b=bindings();ids=b['strategies']['S2']['identities']
    result=dict(started_at=stamp(),provider='Upstox',authentication='NOT_ATTEMPTED',authorization='NOT_ATTEMPTED',
        websocket='NOT_ATTEMPTED',master_status='NOT_ATTEMPTED',requested_keys=[],subscription_messages=0,
        frames_received=0,observations_received=0,individual_quotes_eligible_at_observation=0,
        quotes_usable_for_virtual_review=0,quotes=[],mapping_checks=[],retries=0,
        maximum_subscription_keys=15,maximum_receive_seconds=10,maximum_frames=32,
        provider_loop_started=False,account_callback_attached=False,orders=0,credentials_exposed=False)
    if not settings.enabled or not settings.token or settings.error:
        return result|dict(error='AUTHORIZED_DATA_SETTINGS_UNAVAILABLE',finished_at=stamp())
    stage='instrument_master';provider=None
    try:
        async with client_factory(timeout=12,follow_redirects=False) as client:
            async with client.stream('GET',MASTER_URL) as response:
                response.raise_for_status();parts=[];size=0
                async for chunk in response.aiter_bytes():
                    size+=len(chunk)
                    if size>32000000:raise ValueError('oversize')
                    parts.append(chunk)
            raw=b''.join(parts)
            import io
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as gz:expanded=gz.read(100000001)
            if len(expanded)>100000000:raise ValueError('oversize')
            mapping,report=resolve(json.loads(expanded),ids)
            result.update(master_status='RECEIVED',master_url=MASTER_URL,master_retrieved_at=stamp(),master_sha256=digest(raw))
            # Public master only, content-addressed in this new workspace.
            p=OUT/('NSE.'+digest(raw)+'.json.gz')
            if not p.exists():p.write_bytes(raw)
            for s,i in ids.items():
                cur=report[s]['current_identity'];same=bool(cur and cur['isin']==i['isin'] and cur['instrument_key']==i['instrument_key'])
                result['mapping_checks'].append(dict(symbol=s,expected=i,current=cur,qualified=same))
            matching={r['current']['instrument_key']:r['current'] for r in result['mapping_checks'] if r['qualified']}
            headers={'Authorization':'Bearer '+settings.token,'Accept':'application/json'}
            stage='authentication';r=await client.get(STATUS_URL,headers=headers)
            result['status_http']=r.status_code
            if r.status_code!=200:return result|dict(error=http_failure(r.status_code),failed_stage=stage,finished_at=stamp())
            status=r.json().get('data',{}).get('status')
            result.update(authentication='SUCCESS',exchange_status=status if status in ['NORMAL_OPEN','NORMAL_CLOSE','PRE_OPEN_START','PRE_OPEN_END','CLOSING_START','CLOSING_END'] else 'UNKNOWN',status_observed_at=stamp())
            stage='authorization';r=await client.get(AUTH_URL,headers=headers);result['authorization_http']=r.status_code
            if r.status_code!=200:return result|dict(error=http_failure(r.status_code),failed_stage=stage,finished_at=stamp())
            url=r.json()['data']['authorized_redirect_uri']
            if not trusted_socket(url):raise ValueError('endpoint')
            result['authorization']='SUCCESS'
            if not matching:return result|dict(error='NO_IDENTITY_MATCHED_KEYS',finished_at=stamp())
            provider=PilotProvider(ids,Settings(token=settings.token,enabled=True),matching)
            provider.mapping_report={s:dict(mapping_expires_at=(datetime.now(timezone.utc)+timedelta(hours=24)).isoformat()) for s in ids}
            assert provider.on_quote is None
            provider.auth_verified=True
            stage='websocket'
            async with connector(url,open_timeout=12,close_timeout=3,ping_interval=None,max_size=2000000,max_queue=8) as ws:
                keys=sorted(matching);assert 1<=len(keys)<=15
                await ws.send(json.dumps(dict(guid=str(uuid.uuid4()),method='sub',data=dict(mode='ltpc',instrumentKeys=keys))).encode())
                result.update(websocket='CONNECTED',requested_keys=keys,subscription_messages=1,subscription_acknowledgment='No success acknowledgment inferred; only actual observations confirm delivery')
                provider.state='CONNECTED';provider.socket_verified=True;provider.connection_generation=uuid.uuid4().hex
                provider.market_state={'NORMAL_OPEN':'MARKET_OPEN','NORMAL_CLOSE':'MARKET_CLOSED'}.get(status,'UNKNOWN')
                provider.status_time=int(datetime.now(timezone.utc).timestamp()*1000)
                end=asyncio.get_running_loop().time()+10
                for _ in range(32):
                    left=end-asyncio.get_running_loop().time()
                    if left<=0:break
                    try:payload=await asyncio.wait_for(ws.recv(),timeout=left)
                    except asyncio.TimeoutError:break
                    result['frames_received']+=1
                    if isinstance(payload,bytes):provider.decode(payload)
                    if len(provider.latest)==len(keys):break
                result['observations_received']=provider.observations
                fields=['symbol','isin','instrument_key','provider','source_type','quality','series','id','price_paise','previous_close_paise','market_timestamp','provider_timestamp','receive_timestamp','generation','indicative']
                for s,q in sorted(provider.latest.items()):
                    eligible=provider.eligible(q)
                    result['quotes'].append({k:q.get(k) for k in fields}|dict(eligible_at_observation=eligible,
                        age_at_observation_seconds=(datetime.now(timezone.utc)-datetime.fromisoformat(q['market_timestamp'])).total_seconds(),
                        market_state=provider.public_status()['market_state'],usable_for_virtual_review=False,
                        rejection_reasons=[] if eligible else ['PROVIDER_SESSION_AGE_OR_CONNECTION_PREFLIGHT_REFUSED']))
                result['individual_quotes_eligible_at_observation']=sum(q['eligible_at_observation'] for q in result['quotes'])
                result['provider_status_at_observation']={k:provider.public_status()[k] for k in ['status','market_state','authentication_verified','live_connection_verified','connection_generation']}
                await ws.send(json.dumps(dict(guid=str(uuid.uuid4()),method='unsub',data=dict(instrumentKeys=keys))).encode())
            result.update(websocket_after_check='CLOSED',clean_disconnect=True)
    except Exception:
        result.update(error='NETWORK_OR_PROTOCOL_FAILURE',failed_stage=stage)
    finally:
        if provider:provider.state='DISCONNECTED';provider.status_time=None
    return result|dict(finished_at=stamp(),quotes_usable_for_virtual_review=0,
        review_reason='Verification snapshot only; connection closed, execution disabled, current intended-session and account gates still apply')
async def bounded(settings):
    try:return await asyncio.wait_for(probe(settings),timeout=55)
    except asyncio.TimeoutError:return dict(error='BOUNDED_CHECK_TIMED_OUT',authentication='UNVERIFIED',observations_received=0,quotes=[],quotes_usable_for_virtual_review=0,finished_at=stamp(),retries=0)
def main():
    silence_upstream_logs();result=asyncio.run(bounded(load_settings()))
    with (OUT/'actual_provider_verification.json').open('x') as f:json.dump(result,f,indent=2);f.write('\n')
    print(json.dumps({k:result.get(k) for k in ['authentication','authorization','websocket','observations_received','individual_quotes_eligible_at_observation','quotes_usable_for_virtual_review','error']}))
if __name__=='__main__':main()
