"""Positive states are synthetic fixtures. Real closed-market receipt is separate."""
from copy import deepcopy
from datetime import datetime,timezone,timedelta
from contextlib import asynccontextmanager
import asyncio,gzip,json
import pytest,httpx
from fastapi.testclient import TestClient
from paper_trading.b3_config import Settings
from paper_trading.live_strategies import fingerprint
from paper_trading.operational_review_guard import review_safety
from paper_trading.operational_readiness_api import create_app
from paper_trading.paper_strategy_bridge import bindings
from research.rama_live_paper_operational_readiness.v1 import probe as mod
NOW=datetime.now(timezone.utc)
@pytest.fixture
def review():
    order=dict(symbol='FIXTURE',isin='INE000A01018',instrument_key='NSE_EQ|INE000A01018',side='BUY',quantity=1,
        quote_id='fixture_quote',accepted_price_paise=10000,fee_paise=10,idempotency_key='fixture_order')
    batch=dict(epoch=1,revision=3,provider_generation='fixture_g1',orders=[order])
    confirmation=dict(batch_hash=fingerprint(batch),orders=deepcopy(batch['orders']))
    quote=dict(symbol='FIXTURE',id='fixture_quote',isin=order['isin'],instrument_key=order['instrument_key'],
        price_paise=10000,eligible=True,generation='fixture_g1',provider='Upstox',source_type='LIVE_OR_DELAYED_AUTHORIZED',
        market_timestamp=NOW.isoformat(),provider_timestamp=NOW.isoformat(),receive_timestamp=NOW.isoformat())
    current=dict(epoch=1,revision=3,provider_generation='fixture_g1',quotes={'FIXTURE':quote},market_state='MARKET_OPEN',
        continuous_verified=True,portfolio_guards_pass=True,available_paise=100000,holdings={},fee_bps=10)
    return batch,confirmation,current
def test_even_fully_confirmed_review_cannot_commit(review):
    b,c,s=review;before=deepcopy(review);r=review_safety(b,c,s,NOW)
    assert r['reasons']==['EXECUTION_AUTHORITY_DISABLED'] and not r['eligible_for_commit'] and not r['orders_executed']
    assert review==before
@pytest.mark.parametrize('case,reason',[
 ('batch','BATCH_CONFIRMATION_MISMATCH'),('order','PER_ORDER_CONFIRMATION_REQUIRED'),
 ('price','REQUOTE_REQUIRED'),('epoch','ACCOUNT_CHANGED'),('revision','ACCOUNT_CHANGED'),
 ('generation','RECONNECT_REVIEW_REQUIRED'),('closed','SESSION_UNQUALIFIED'),('continuous','SESSION_UNQUALIFIED'),
 ('cash','INSUFFICIENT_FUNDS'),('holdings','INSUFFICIENT_HOLDINGS'),('uncertain','UNCERTAIN_SETTLEMENT_RECONCILE_FIRST'),
 ('quote','QUOTE_NOT_ELIGIBLE'),('identity','QUOTE_IDENTITY_OR_REFERENCE_CHANGED'),('age','QUOTE_EXPIRED_OR_FUTURE'),
 ('future','QUOTE_EXPIRED_OR_FUTURE'),('timestamp','QUOTE_TIMESTAMP_INVALID'),('idempotency','IDEMPOTENCY_KEY_INVALID'),
 ('fee','FEE_REVALIDATION_REQUIRED'),('guards','PORTFOLIO_PREFLIGHT_REFUSED'),('quantity','ORDER_UNITS_INVALID')])
def test_contract_guards(review,case,reason):
    b,c,s=review;q=s['quotes']['FIXTURE']
    if case=='batch':c['batch_hash']='wrong'
    if case=='order':c['orders']=[]
    if case=='price':q['price_paise']+=1
    if case in ['epoch','revision']:s[case]+=1
    if case=='generation':s['provider_generation']='reconnected'
    if case=='closed':s['market_state']='MARKET_CLOSED'
    if case=='continuous':s['continuous_verified']=False
    if case=='cash':s['available_paise']=0
    if case=='holdings':b['orders'][0]['side']='SELL'
    if case=='uncertain':s['uncertain_previous_response']=True
    if case=='quote':q['eligible']=False
    if case=='identity':q['isin']='WRONG'
    if case in ['age','future']:q['market_timestamp']=(NOW+timedelta(seconds=-31 if case=='age' else 1)).isoformat()
    if case=='timestamp':q['receive_timestamp']='bad'
    if case=='idempotency':b['orders'][0]['idempotency_key']=''
    if case=='fee':b['orders'][0]['fee_paise']=0
    if case=='guards':s['portfolio_guards_pass']=False
    if case=='quantity':b['orders'][0]['quantity']=True
    assert reason in review_safety(b,c,s,NOW)['reasons']

def test_bounded_probe_synthetic_wire_only(tmp_path,monkeypatch):
    b=bindings();ids=b['strategies']['S2']['identities'];calls=[];sent=[]
    master=[dict(trading_symbol=s,segment='NSE_EQ',exchange='NSE',instrument_type='EQ',isin=i['isin'],instrument_key=i['instrument_key'],tick_size=5,lot_size=1) for s,i in ids.items()]
    def handler(request):
        calls.append(request.url.path)
        if str(request.url)==mod.MASTER_URL:return httpx.Response(200,content=gzip.compress(json.dumps(master).encode()))
        if str(request.url)==mod.STATUS_URL:return httpx.Response(200,json={'data':{'status':'NORMAL_OPEN'}})
        if str(request.url)==mod.AUTH_URL:return httpx.Response(200,json={'data':{'authorized_redirect_uri':'wss://fixture.upstox.com/'}})
        raise AssertionError('unexpected request')
    class WS:
        async def send(self,payload):sent.append(json.loads(payload))
        async def recv(self):
            from paper_trading.b2_provider import FeedResponse
            ms=int(datetime.now(timezone.utc).timestamp()*1000);m=FeedResponse(currentTs=ms,type=0)
            m.marketInfo.segmentStatus['NSE_EQ']=2
            for key in [i['instrument_key'] for i in ids.values()]:
                f=m.feeds[key].ltpc;f.ltp=100;f.cp=99;f.ltt=ms
            return m.SerializeToString()
    @asynccontextmanager
    async def connector(*a,**k):yield WS()
    monkeypatch.setattr(mod,'OUT',tmp_path)
    factory=lambda **kw:httpx.AsyncClient(transport=httpx.MockTransport(handler),**kw)
    r=asyncio.run(mod.probe(Settings(token='SYNTHETIC_TEST_TOKEN',enabled=True),client_factory=factory,connector=connector))
    assert len(calls)==3 and len(sent)==2 and len(sent[0]['data']['instrumentKeys'])==15
    assert r['observations_received']==15 and r['individual_quotes_eligible_at_observation']==15
    assert r['quotes_usable_for_virtual_review']==0 and r['clean_disconnect']
    assert not r['account_callback_attached'] and not r['provider_loop_started']
    assert 'SYNTHETIC_TEST_TOKEN' not in json.dumps(r)
def test_probe_disabled_never_requests():
    def fail(**kw):raise AssertionError('network')
    r=asyncio.run(mod.probe(Settings(),client_factory=fail))
    assert r['authentication']=='NOT_ATTEMPTED' and r['observations_received']==0
def test_real_receipt_is_closed_and_rejected():
    r=json.loads((mod.OUT/'actual_provider_verification.json').read_text())
    assert r['observations_received']==15 and r['individual_quotes_eligible_at_observation']==0
    assert r['authentication']==r['authorization']=='SUCCESS'
    assert all(not q['usable_for_virtual_review'] for q in r['quotes'])

@pytest.fixture(scope='module')
def client(tmp_path_factory):
    def fail(*a,**k):raise AssertionError('order or collector')
    app=create_app(db_path=tmp_path_factory.mktemp('op')/'paper.sqlite3',provider_settings=Settings())
    app.state.provider.run=fail;app.state.authorized_engine.submit=fail
    with TestClient(app,headers={'X-B0-Local':'1'}) as c:yield c
def test_actual_api_evidence_and_read_only(client):
    before=client.get('/api/v2/activity?mode=AUTHORIZED_LIVE').json()
    r=client.get('/api/v2/paper-operational-readiness');assert r.status_code==200
    assert r.json()['snapshot_only'] and not r.json()['live_connection']
    assert r.json()['verification']['observations_received']==15
    assert client.post('/api/v2/paper-operational-readiness',json={}).status_code==403
    assert client.get('/api/v2/activity?mode=AUTHORIZED_LIVE').json()==before
@pytest.mark.parametrize('path',['/api/v1/orders','/api/v2/orders?mode=AUTHORIZED_LIVE','/api/v2/paper-strategy-bridge/activate','/api/v2/paper-strategy-bridge/execute'])
def test_no_settlement(client,path):assert client.post(path,json={}).status_code==403
def test_evidence_tamper_fails_closed(client,monkeypatch):
    import paper_trading.operational_readiness_api as api
    monkeypatch.setattr(api,'VERIFY_SHA','wrong')
    assert client.get('/api/v2/paper-operational-readiness').status_code==503
