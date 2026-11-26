"""B3 adversarial fixtures are synthetic Protobuf, never claimed as live evidence."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta,timezone
import hashlib,json,logging
from pathlib import Path
import pytest
from paper_trading.b3_config import Settings,load_settings
from paper_trading.b3_connectivity import trusted_socket,probe,select_pilot,PILOT
from paper_trading.b3_provider import PilotProvider
from paper_trading.b3_account import ProviderAccount
from paper_trading.b2_api import AuthorizedOrder
from paper_trading.b2_provider import FeedResponse
from paper_trading.engine import DomainError,fee
from paper_trading.schemas import CreateAccount

KEY='NSE_EQ|INE002A01018'
MAPPING={KEY:dict(symbol='RELIANCE',isin='INE002A01018')}
INSTRUMENTS={'RELIANCE':dict(symbol='RELIANCE',isin='INE002A01018',series='EQ')}

@pytest.fixture
def ctx(tmp_path):
    time=[datetime(2026,10,23,6,tzinfo=timezone.utc)]
    p=PilotProvider(INSTRUMENTS,Settings(token='DUMMY_SECRET',enabled=True),MAPPING,clock=lambda:time[0])
    p.state='CONNECTED';p.connection_generation=1
    e=ProviderAccount(tmp_path/'authorized.sqlite3',INSTRUMENTS,p,clock=lambda:time[0]);e.create(CreateAccount())
    return p,e,time

def tick(ctx,price=100.25,status=2,ltt=None,iep=None):
    p,e,time=ctx;ms=int(time[0].timestamp()*1000)
    m=FeedResponse(currentTs=ms,type=1);m.marketInfo.segmentStatus['NSE_EQ']=status
    f=m.feeds[KEY].ltpc;f.ltp=price;f.cp=99;f.ltt=ltt or ms
    if iep is not None:f.iep.value=iep
    return p.decode(m.SerializeToString())[0]

def order(q,**kwargs):
    return AuthorizedOrder(**(dict(idempotency_key='b3-authorized-0001',epoch=1,symbol='RELIANCE',side='BUY',quantity=5,quote_id=q['id'],accepted_price_paise=q['price_paise'],acknowledge_synthetic=False,acknowledge_authorized=True)|kwargs))

def test_settings_never_repr_token_or_interpolate_and_require_0600(tmp_path):
    f=tmp_path/'.env';f.write_text('UPSTOX_ACCESS_TOKEN=SECRET_${UNDEFINED}\nUPSTOX_DATA_MODE=live\n');f.chmod(0o600)
    s=load_settings(tmp_path,environ={});assert s.token=='SECRET_${UNDEFINED}' and s.enabled
    assert 'SECRET' not in repr(s)
    f.chmod(0o644);assert not load_settings(tmp_path,environ={}).enabled
    f.unlink();f.symlink_to(tmp_path/'missing');assert not load_settings(tmp_path,environ={}).enabled

def test_environment_precedence_without_mutation(tmp_path):
    s=load_settings(tmp_path,environ={'UPSTOX_ACCESS_TOKEN':'DUMMY','UPSTOX_DATA_MODE':'synthetic'})
    assert s.token=='DUMMY' and not s.enabled
    assert load_settings(tmp_path,environ={}).error=='TOKEN_MISSING'

@pytest.mark.parametrize('url',['http://feed.upstox.com/x','wss://upstox.com.evil/x','wss://evil/x','wss://user:pass@feed.upstox.com/x','wss://feed.upstox.com:8443/x','wss://feed.upstox.com/x#fragment','wss://feed.upstox.com:bad/x',None])
def test_signed_url_validation(url):assert not trusted_socket(url)

def test_official_proto_hash_and_descriptor():
    f=Path('paper_trading/upstox_v3/MarketDataFeed.proto')
    assert hashlib.sha256(f.read_bytes()).hexdigest()=='3e1c939dce2c83a3fef91405c5ca268dfa089aae973319f56685f12a5afcf612'
    assert FeedResponse.DESCRIPTOR.full_name=='com.upstox.marketdatafeederv3udapi.rpc.proto.FeedResponse'

def test_official_mapping_does_not_guess_keys_and_rejects_ambiguity():
    rows=[dict(trading_symbol=s,segment='NSE_EQ',exchange='NSE',instrument_type='EQ',instrument_key='NSE_EQ|OFFICIAL-'+s,isin='INE002A01018',tick_size=5) for s in PILOT]
    assert len(select_pilot(rows))==5
    with pytest.raises(ValueError):select_pilot(rows+rows[:1])
    for r in rows:r['segment']='BSE_EQ'
    with pytest.raises(ValueError):select_pilot(rows)

def test_provider_identity_timestamps_units_and_metadata(ctx):
    p,e,time=ctx;q=tick(ctx)
    assert q['price_paise']==10025 and q['provider_timestamp_ms']==int(time[0].timestamp()*1000)
    assert q['source_type']=='LIVE_OR_DELAYED_AUTHORIZED' and not q['eligible_for_demo']
    assert q['bid_paise'] is None and q['ask_paise'] is None
    assert p.snapshot(['RELIANCE'])['RELIANCE']['eligible_for_paper']
    assert q['provider_timestamp']==q['market_timestamp']==q['receive_timestamp']
    with e.connection() as db:assert json.loads(db.execute('SELECT evidence_json FROM b3_quote_evidence').fetchone()[0])['instrument_key']==KEY

@pytest.mark.parametrize('status',[0,1,3,4,5])
def test_closed_preopen_auction_never_fill(ctx,status):
    p,e,t=ctx;q=tick(ctx,status=status)
    assert not p.eligible(q)
    before=e.account()['cash_paise']
    with pytest.raises(DomainError):e.submit(order(q))
    assert e.account()['cash_paise']==before and not e.activity()['orders']

def test_indicative_price_is_not_continuous_trade(ctx):
    p,e,t=ctx;q=tick(ctx,iep=100.5)
    assert q['indicative'] and not p.eligible(q)
    with pytest.raises(DomainError):e.submit(order(q))

@pytest.mark.parametrize('defect',['stale_trade','stale_feed','disconnect','generation','missing_status','wrong_isin'])
def test_execution_fail_closed(ctx,defect):
    p,e,time=ctx;q=tick(ctx)
    if defect=='stale_trade':time[0]+=timedelta(seconds=31);p.status_time=int(time[0].timestamp()*1000)
    if defect=='stale_feed':time[0]+=timedelta(seconds=31)
    if defect=='disconnect':p.state='DISCONNECTED'
    if defect=='generation':p.connection_generation+=1
    if defect=='missing_status':p.status_time=None
    if defect=='wrong_isin':p.mapping[KEY]['isin']='WRONG'
    assert not p.eligible(q)
    with pytest.raises(DomainError):e.submit(order(q))
    assert not e.activity()['orders']

def test_buy_partial_sell_fees_balanced_cash_and_idempotency(ctx):
    p,e,t=ctx;q=tick(ctx);initial=e.account()['cash_paise'];buy=e.submit(order(q))
    assert buy['status']=='FILLED' and buy['source_type']=='LIVE_OR_DELAYED_AUTHORIZED'
    assert e.account()['cash_paise']==initial-5*10025-fee(5*10025,10)
    t[0]+=timedelta(seconds=1);q2=tick(ctx,price=101)
    assert e.submit(order(q))==buy # Committed retry survives changed prices.
    sell=e.submit(order(q2,idempotency_key='b3-authorized-sell',side='SELL',quantity=2))
    assert sell['status']=='FILLED' and e.account()['positions'][0]['quantity']==3
    with e.connection() as db:
        assert all(r[0]==0 for r in db.execute('SELECT sum(amount_paise) FROM journal GROUP BY transaction_id'))
        assert db.execute('SELECT reserved_paise FROM account').fetchone()[0]==0
    assert e.account()['cash_paise']==initial-5*10025-buy['fee_paise']+2*10100-sell['fee_paise']
    restarted=ProviderAccount(e.path,INSTRUMENTS,p,clock=e.clock)
    assert restarted.account()['cash_paise']==e.account()['cash_paise'] and restarted.activity()==e.activity()

def test_requote_rejects_client_price_and_changed_server_price(ctx):
    p,e,t=ctx;q=tick(ctx)
    with pytest.raises(DomainError):e.submit(order(q,accepted_price_paise=1))
    t[0]+=timedelta(seconds=1);tick(ctx,price=101)
    with pytest.raises(DomainError):e.submit(order(q))
    assert not e.activity()['orders']

def test_missing_contract_and_synthetic_quote_cannot_enter_live_ledger(ctx):
    p,e,t=ctx;q=tick(ctx)
    from paper_trading.b2_api import ReviewedOrder
    with pytest.raises(DomainError):e.submit(ReviewedOrder(**(order(q).model_dump(exclude={'acknowledge_authorized'})|{'acknowledge_synthetic':True})))
    q['source_type']='DEMO_SYNTHETIC'
    with pytest.raises(DomainError):e.ingest(q)

def test_insufficient_funds_and_shares(ctx):
    p,e,t=ctx;q=tick(ctx)
    assert e.submit(order(q,quantity=1_000_000))['reason']=='INSUFFICIENT_CASH_INCLUDING_FEES'
    assert e.submit(order(q,idempotency_key='b3-no-shares-0001',side='SELL'))['reason']=='INSUFFICIENT_HOLDINGS'

def test_concurrent_idempotency(ctx):
    p,e,t=ctx;q=tick(ctx);req=order(q)
    with ThreadPoolExecutor(max_workers=8) as pool:results=list(pool.map(lambda _:e.submit(req),range(12)))
    assert len({r['id'] for r in results})==1 and e.account()['positions'][0]['quantity']==5

def test_operational_retention_bounds_preserve_fills(ctx):
    p,e,t=ctx;q=tick(ctx);e.submit(order(q))
    for n in range(270):t[0]+=timedelta(seconds=1);tick(ctx,price=101+n)
    with e.connection() as db:
        assert db.execute('SELECT count(*) FROM quotes').fetchone()[0]==257
        assert db.execute('SELECT count(*) FROM b3_quote_evidence').fetchone()[0]==257
        assert db.execute('SELECT 1 FROM quotes WHERE id=?',(q['id'],)).fetchone()
    assert len(p.history['RELIANCE'])==256

@pytest.mark.parametrize('code,expected',[(401,'AUTHENTICATION_REJECTED'),(403,'ACCESS_DENIED'),(429,'RATE_LIMITED')])
def test_probe_failure_sanitized_no_socket_or_retry(code,expected):
    calls=[]
    class Client:
        def __init__(self,**k):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*a):pass
        async def get(self,*a,**k):calls.append(a[0]);return type('R',(),{'status_code':code})()
    r=asyncio.run(probe(Settings(token='MUST_NOT_LEAK'),client_factory=Client,connector=lambda *a,**k:pytest.fail('unexpected socket')))
    assert r['error']==expected and len(calls)==1 and 'MUST_NOT_LEAK' not in json.dumps(r)

def test_missing_token_never_requests_network():
    r=asyncio.run(probe(Settings(),client_factory=lambda **k:pytest.fail('network')))
    assert r['error']=='TOKEN_MISSING'

def test_malformed_future_duplicate_unknown_and_out_of_order(ctx):
    p,e,t=ctx;q=tick(ctx)
    m=FeedResponse(currentTs=q['provider_timestamp_ms'],type=1);m.feeds[KEY].ltpc.ltp=100.25;m.feeds[KEY].ltpc.cp=99;m.feeds[KEY].ltpc.ltt=q['provider_ltt_ms']
    assert p.decode(m.SerializeToString())==[]
    m.currentTs-=1000;assert p.decode(m.SerializeToString())==[]
    m.currentTs+=10000
    with pytest.raises(ValueError):p.decode(m.SerializeToString())
    with pytest.raises(Exception):p.decode(b'\xff')
    with pytest.raises(ValueError):p.decode(b'x'*2_000_001)

def test_cas_status_blocks_even_if_normal_open(ctx):
    p,e,t=ctx;q=tick(ctx)
    m=FeedResponse(currentTs=q['provider_timestamp_ms'],type=2)
    m.marketInfo.segmentStatus['NSE_EQ']=2;m.marketInfo.casMarketStatus['NSE_EQ'].status='CAS_LM_START'
    p.decode(m.SerializeToString());assert not p.eligible(q)

def test_probe_transport_exception_never_serializes_sensitive_text():
    class Client:
        def __init__(self,**k):raise RuntimeError('Bearer DUMMY_SECRET wss://feed.upstox.com/?code=SECRET')
    r=asyncio.run(probe(Settings(token='DUMMY_SECRET'),client_factory=Client))
    assert 'SECRET' not in json.dumps(r) and r['error']=='NETWORK_OR_PROTOCOL_FAILURE'

def test_frozen_review_survives_stream_updates_at_same_price(ctx):
    p,e,t=ctx;q=tick(ctx)
    for _ in range(8):t[0]+=timedelta(seconds=1);tick(ctx)
    assert e.submit(order(q))['status']=='FILLED'

def test_recording_disabled_and_bounded_whitelisted_when_enabled(ctx):
    p,e,t=ctx;tick(ctx)
    with e.connection() as db:assert db.execute('SELECT count(*) FROM b3_forward_audit').fetchone()[0]==0
    p.audit_enabled=True
    with e.connection(True) as db:
        for _ in range(2003):e.audit(db,'TEST',{'symbol':'RELIANCE','token':'SECRET','url':'wss://SECRET','headers':'SECRET'})
        assert db.execute('SELECT count(*) FROM b3_forward_audit').fetchone()[0]==2000
        assert 'SECRET' not in db.execute('SELECT record_json FROM b3_forward_audit LIMIT 1').fetchone()[0]
    t[0]+=timedelta(hours=25)
    with e.connection(True) as db:
        e.audit(db,'TEST',{});assert db.execute('SELECT count(*) FROM b3_forward_audit').fetchone()[0]==1

@pytest.mark.parametrize('code,expected',[(401,'AUTHENTICATION_REJECTED'),(403,'ACCESS_DENIED')])
def test_pilot_auth_fail_does_not_open_socket_or_retry(ctx,code,expected):
    p,e,t=ctx
    class HTTP:
        def __init__(self,**k):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*a):pass
        async def get(self,*a,**k):return type('R',(),{'status_code':code})()
    asyncio.run(p.run(stop=asyncio.Event(),client_factory=HTTP,connector=lambda *a,**k:pytest.fail('socket')))
    assert p.state=='AUTH_EXPIRED' and p.error==expected and p.reconnects==0
    assert 'DUMMY_SECRET' not in json.dumps(p.public_status())

def test_pilot_reauthorizes_one_use_url_and_restores_subscription(ctx):
    p,e,t=ctx;calls=[];sends=[];urls=[];stop=asyncio.Event()
    class HTTP:
        def __init__(self,**k):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*a):pass
        async def get(self,url,**k):
            calls.append(url)
            class R:
                status_code=200
                def raise_for_status(self):pass
                def json(self):
                    if '/authorize' in url:return {'data':{'authorized_redirect_uri':f'wss://mock.upstox.com/feed?code=ONCE{len(calls)}'}}
                    return {'data':{'status':'NORMAL_OPEN'}}
            return R()
    class Socket:
        async def __aenter__(self):return self
        async def __aexit__(self,*a):pass
        async def send(self,payload):assert isinstance(payload,bytes);sends.append(json.loads(payload))
        async def recv(self):
            if len(urls)==1:raise OSError('DUMMY_SECRET wss://private/?code=SECRET')
            stop.set();m=FeedResponse(currentTs=int(t[0].timestamp()*1000));m.marketInfo.segmentStatus['NSE_EQ']=2
            return m.SerializeToString()
    def connect(url,**k):
        assert k['max_queue']==8 and k['max_size']==2_000_000
        urls.append(url);return Socket()
    asyncio.run(p.run(stop=stop,client_factory=HTTP,connector=connect))
    assert len(urls)==2 and urls[0]!=urls[1]
    assert [s['method'] for s in sends]==['sub','unsub','sub','unsub']
    assert all(s['data']['instrumentKeys']==[KEY] for s in sends)
    assert p.state=='DISCONNECTED' and not p.running and not p.continuous()
    assert 'SECRET' not in json.dumps(p.public_status())

def test_concurrent_distinct_buys_cannot_overdraw(ctx):
    p,e,t=ctx;q=tick(ctx)
    def submit(n):return e.submit(order(q,idempotency_key=f'b3-racing-{n:08d}',quantity=5000))
    with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(submit,range(6)))
    assert sum(r['status']=='FILLED' for r in results)==1
    a=e.account();assert a['cash_paise']>=0 and a['reserved_paise']==0 and a['positions'][0]['quantity']==5000

def test_api_contract_mode_separation_and_no_real_order_routes(tmp_path):
    from types import SimpleNamespace
    from fastapi.testclient import TestClient
    from paper_trading.api import create_app
    t=[datetime(2026,10,23,6,tzinfo=timezone.utc)]
    app=create_app(tmp_path/'app.sqlite3',adapter=SimpleNamespace(instruments=INSTRUMENTS),clock=lambda:t[0])
    h={'X-B0-Local':'1'}
    with TestClient(app) as c:
        p=app.state.provider;e=app.state.authorized_engine
        p.mapping={KEY:dict(MAPPING[KEY])};p.enabled=True;p._token='MOCK';p.state='CONNECTED'
        assert c.post('/api/v2/account?mode=AUTHORIZED_LIVE',headers=h,json={}).status_code==200
        assert not c.get('/api/v2/account').json()['initialized']
        q=tick((p,e,t));payload=order(q).model_dump()
        r=c.post('/api/v2/orders?mode=AUTHORIZED_LIVE',headers=h,json=payload)
        assert r.status_code==200 and r.json()['status']=='FILLED',r.text
        assert c.post('/api/v2/orders?mode=AUTHORIZED_LIVE',headers=h,json=payload).json()==r.json()
        assert c.post('/api/v2/orders',headers=h,json=payload).status_code==409
        assert c.get('/api/v2/activity').json()['orders']==[]
        wrong=payload|dict(acknowledge_synthetic=True)
        assert c.post('/api/v2/orders?mode=AUTHORIZED_LIVE',headers=h,json=wrong).status_code==422
        for path in ('/v2/order/place','/api/v3/broker/orders','/api/upstox/orders'):
            assert c.post(path,headers=h,json={}).status_code==404
        bad=c.options('/api/v2/status',headers={'Origin':'https://evil.example','Access-Control-Request-Method':'GET'})
        assert bad.status_code==400 and 'access-control-allow-origin' not in bad.headers

def test_optional_audit_needs_separate_permission_confirmation(tmp_path):
    base={'UPSTOX_ACCESS_TOKEN':'DUMMY','UPSTOX_AUDIT_RECORDING':'1'}
    assert not load_settings(tmp_path,environ=base).audit
    assert load_settings(tmp_path,environ=base|{'UPSTOX_AUDIT_PERMISSION_CONFIRMED':'1'}).audit
