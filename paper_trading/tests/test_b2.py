"""B2 synthetic/account/provider/research adversarial integration tests."""
import asyncio,hashlib,json
from datetime import datetime,timedelta,timezone
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from paper_trading.api import create_app
from paper_trading.engine import DomainError,Engine
from paper_trading.b2_market import SyntheticStream,STREAM_NAME
from paper_trading.b2_provider import UpstoxV3,FeedResponse,paise,load_mapping
from paper_trading.b2_api import ReviewedOrder,AuthorizedEngine
from paper_trading.research_adapter import ResearchAdapter
from paper_trading.schemas import CreateAccount

H={'X-B0-Local':'1'};ORIGIN={'Origin':'http://127.0.0.1:5174'}
@pytest.fixture(scope='module')
def research():return ResearchAdapter()
@pytest.fixture
def ctx(tmp_path,research):
    time=[datetime(2026,10,22,5,0,tzinfo=timezone.utc)]
    app=create_app(tmp_path/'demo.db',research,clock=lambda:time[0])
    with TestClient(app) as client:yield client,app,time

def request(q,**kwargs):
    return ReviewedOrder(**(dict(idempotency_key='b2-order-0001',epoch=1,symbol=q['symbol'],side='BUY',quantity=5,quote_id=q['id'],accepted_price_paise=q['price_paise'],acknowledge_synthetic=True)|kwargs))

def test_synthetic_seed_independence_and_restart(ctx,tmp_path,research):
    _,app,_=ctx;s=app.state.stream
    first=s.tick('RELIANCE');other=s.tick('TCS');second=s.tick('RELIANCE')
    e=Engine(tmp_path/'separate.db',research.instruments,clock=s.engine.clock);t=SyntheticStream(e)
    assert t.tick('RELIANCE')['price_paise']==first['price_paise'];assert t.tick('RELIANCE')['price_paise']==second['price_paise']
    resumed=SyntheticStream(Engine(s.engine.path,research.instruments,clock=s.engine.clock))
    assert resumed.tick('RELIANCE')['sequence']==second['sequence']+1
    assert first['source_type']=='DEMO_SYNTHETIC' and first['last_actual_trade_timestamp'] is None
    assert first['previous_close_paise'] is None and first['market_state']=='SYNTHETIC'

def test_existing_demo_quote_is_used_only_as_synthetic_anchor_not_rebased(ctx):
    _,app,_=ctx;e=app.state.engine;q=e.issue_quote('TCS');new=app.state.stream.tick('TCS')
    assert new['reference_paise']==q['price_paise']
    assert abs(new['price_paise']/q['price_paise']-1)<.0041

@pytest.mark.parametrize('interval,volatility',[(0,.001),(31,.001),(3,0),(3,.02)])
def test_invalid_generator_parameters(ctx,interval,volatility):
    with pytest.raises(ValueError):SyntheticStream(ctx[1].state.engine,interval,volatility)

def test_buffer_bound_and_fill_quote_preserved(ctx):
    _,app,_=ctx;e,s=app.state.engine,app.state.stream;e.create(CreateAccount());q=s.tick('RELIANCE');e.submit(request(q))
    for _ in range(280):
        fresh=s.tick('RELIANCE');assert fresh['price_paise']>0
    with e.connection() as db:
        assert db.execute('SELECT 1 FROM quotes WHERE id=?',(q['id'],)).fetchone()
        assert db.execute('SELECT count(*) FROM quotes WHERE symbol=? AND source_name=?',('RELIANCE',STREAM_NAME)).fetchone()[0]<=257
    assert len(s.history('RELIANCE'))==256

def test_accepted_price_is_validated_atomically_and_retry_remains_idempotent(ctx):
    _,app,_=ctx;e,s=app.state.engine,app.state.stream;e.create(CreateAccount());q=s.tick('RELIANCE');old=e.account()
    with pytest.raises(DomainError,match='Price changed'):e.submit(request(q,accepted_price_paise=q['price_paise']+1))
    assert e.account()==old and not e.activity()['orders']
    latest=s.tick('RELIANCE')
    if latest['price_paise']!=q['price_paise']:
        with pytest.raises(DomainError,match='Price changed'):e.submit(request(q))
    order=e.submit(request(latest));s.tick('RELIANCE')
    assert e.submit(request(latest))==order and len(e.activity()['orders'])==1

def test_reviewed_quote_expiry_and_funds_unchanged(ctx):
    _,app,time=ctx;e,s=app.state.engine,app.state.stream;e.create(CreateAccount());q=s.tick('RELIANCE');before=e.account()['cash_paise'];time[0]+=timedelta(seconds=31)
    with pytest.raises(DomainError,match='expired'):e.submit(request(q))
    assert e.account()['cash_paise']==before and not e.activity()['orders']

def test_b2_websocket_quotes_and_snapshot_account(ctx):
    c,app,_=ctx
    with c.websocket_connect('/api/v2/stream',headers=ORIGIN) as ws:
        ws.send_json(dict(mode='SYNTHETIC_STREAM',symbols=['RELIANCE','WIPRO']))
        frame=ws.receive_json();assert frame['mode']=='SYNTHETIC_STREAM' and len(frame['quotes'])==2
        assert 'NOT NSE MARKET DATA' in frame['label']
        assert not frame['account']['initialized']
    assert app.state.stream.clients==0

@pytest.mark.parametrize('symbols,mode',[(['NOPE'],'SYNTHETIC_STREAM'),(['TCS','TCS'],'SYNTHETIC_STREAM'),([], 'SYNTHETIC_STREAM'),(['TCS'],'FAKE_LIVE')])
def test_bad_subscriptions_close(ctx,symbols,mode):
    from starlette.websockets import WebSocketDisconnect
    with ctx[0].websocket_connect('/api/v2/stream',headers=ORIGIN) as ws:
        ws.send_json(dict(mode=mode,symbols=symbols))
        with pytest.raises(WebSocketDisconnect):ws.receive_json()

def test_unauthorized_websocket_origin_denied(ctx):
    from starlette.websockets import WebSocketDisconnect
    with pytest.raises(WebSocketDisconnect):
        with ctx[0].websocket_connect('/api/v2/stream',headers={'Origin':'https://evil.invalid'}):pass

def test_watchlist_persistence_and_unknown_symbol(ctx,research):
    c,app,_=ctx
    assert c.post('/api/v2/watchlist',headers=H,json=dict(symbol='RELIANCE',enabled=True)).json()==['RELIANCE']
    c.post('/api/v2/watchlist',headers=H,json=dict(symbol='RELIANCE',enabled=True))
    restarted=create_app(app.state.engine.path,research)
    with TestClient(restarted) as d:assert d.get('/api/v2/watchlist').json()==['RELIANCE']
    assert c.post('/api/v2/watchlist',headers=H,json=dict(symbol='UNKNOWN',enabled=True)).status_code==404
    assert c.post('/api/v2/watchlist',headers=H,json=dict(symbol='RELIANCE',enabled=False)).json()==[]

def test_modes_never_relabel_synthetic_account_or_execute_when_unconfigured(ctx):
    c,app,_=ctx;app.state.engine.create(CreateAccount());q=app.state.stream.tick('RELIANCE')
    assert c.get('/api/v2/account?mode=AUTHORIZED_LIVE').json()['initialized'] is False
    assert c.get('/api/v2/activity?mode=AUTHORIZED_LIVE').json()['orders']==[]
    assert c.post('/api/v2/orders?mode=AUTHORIZED_LIVE',headers=H,json=request(q).model_dump()).status_code==503
    assert c.post('/api/v2/account?mode=AUTHORIZED_LIVE',headers=H,json={}).status_code==503
    assert c.get('/api/v2/account?mode=HISTORICAL_RESEARCH').status_code==409
    with c.websocket_connect('/api/v2/stream',headers=ORIGIN) as ws:
        ws.send_json(dict(mode='AUTHORIZED_LIVE',symbols=['RELIANCE']));frame=ws.receive_json()
        assert frame['quotes']=={} and frame['provider']['status']=='NOT_CONFIGURED'
    assert app.state.engine.account()['cash_paise']==100_000_000

def test_hmm_stored_filtering_and_forward_abstention(ctx):
    c,_,_=ctx;h=c.get('/api/v2/research/hmm');assert h.status_code==200,h.text
    d=h.json()['data'];assert d['current_signal']=='ABSTAIN' and len(d['models'])==2 and not d['automatic_trading']
    for model in d['models']:
        assert model['states'] in (2,3)
        for p in model['parameters']:assert p['refit']['uses_smoothing'] is False
        for r in model['records']:
            assert r['information_through']<r['forecast_session']
            assert abs(sum(r[f'filtered_{i}'] for i in range(model['states']))-1)<1e-7
    s=c.get('/api/v2/strategy/status').json();assert not s['automated_forward_orders'] and s['status']=='ABSTAIN'

@pytest.mark.parametrize('method',['equal_weight','minimum_variance','regularized_mvo','shrinkage_mvo'])
def test_allocation_stored_only_no_orders(ctx,method):
    c,app,_=ctx;r=c.get('/api/v2/strategy/preview?method='+method);assert r.status_code==200,r.text
    d=r.json()['data'];assert not d['order_conversion_enabled'] and not d['refitted']
    assert abs(sum(x['weight'] for x in d['weights'])-1)<1e-7
    assert max(x['weight'] for x in d['weights'] if x['symbol']!='CASH')<=.1000001
    assert not app.state.engine.activity()['orders']

def test_status_does_not_invent_market_calendar_or_indices(ctx):
    d=ctx[0].get('/api/v2/status').json();assert d['timezone']=='Asia/Kolkata'
    assert d['exchange_session'].startswith('UNVERIFIED') and d['top_movers'] is None
    assert not d['authorized_paper_enabled'] and not d['broker']

def test_uninitialized_b2_account_has_safe_response_shape(ctx):
    for mode in ('SYNTHETIC_STREAM','AUTHORIZED_LIVE'):
        d=ctx[0].get('/api/v2/account?mode='+mode).json()
        assert d['initialized'] is False and d['positions']==[]
        assert d['cash_paise'] is None and d['valuation_paise'] is None

def packet(now,*,key='NSE_EQ|INE002A01018',ltp=100.25,status=2,ltt=None):
    p=FeedResponse(currentTs=int(now.timestamp()*1000),type=1);p.marketInfo.segmentStatus['NSE_EQ']=status
    p.feeds[key].ltpc.ltp=ltp;p.feeds[key].ltpc.cp=99;p.feeds[key].ltpc.ltt=ltt or p.currentTs
    return p.SerializeToString()

def provider(now):return UpstoxV3({},token='MOCK_SECRET_NOT_REAL',permission=True,mapping={'NSE_EQ|INE002A01018':dict(symbol='RELIANCE',isin='INE002A01018')},clock=lambda:now[0])

def test_real_protobuf_wire_mock_precision_clock_and_market_closed():
    now=[datetime(2026,10,22,5,tzinfo=timezone.utc)];p=provider(now)
    q=p.decode(packet(now[0]))[0];assert q['price_paise']==10025 and q['source_type']=='LIVE_OR_DELAYED_AUTHORIZED'
    assert q['market_timestamp']==now[0].isoformat() and p.market_state=='MARKET_OPEN'
    now[0]+=timedelta(seconds=1);p.decode(packet(now[0],status=3));assert p.market_state=='MARKET_CLOSED'
    assert not q['eligible_for_demo']

def test_provider_duplicates_out_of_order_unknown_keys_gaps():
    now=[datetime(2026,10,22,5,tzinfo=timezone.utc)];p=provider(now);frame=packet(now[0]);assert len(p.decode(frame))==1;assert p.decode(frame)==[]
    assert p.decode(packet(now[0]-timedelta(seconds=1)))==[]
    assert p.decode(packet(now[0],key='FAKE|key'))==[]
    now[0]+=timedelta(seconds=40);p.decode(packet(now[0],ltp=101));assert p.gaps==1 and p.dropped>=3

@pytest.mark.parametrize('value',[0,-1,float('nan'),float('inf'),10000001])
def test_invalid_provider_prices(value):
    with pytest.raises(ValueError):paise(value)

def test_paise_rounding_and_future_timestamp_rejection():
    assert paise('1.005')==101
    now=[datetime(2026,10,22,5,tzinfo=timezone.utc)];p=provider(now)
    with pytest.raises(ValueError):p.decode(packet(now[0]+timedelta(seconds=5)))

def test_instrument_mapping_hash_eq_isin_and_duplicate_safety(tmp_path):
    p=tmp_path/'mock-instruments.json';row=dict(segment='NSE_EQ',instrument_type='EQ',trading_symbol='RELIANCE',isin='INE002A01018',instrument_key='NSE_EQ|INE002A01018')
    p.write_text(json.dumps([row]));h=hashlib.sha256(p.read_bytes()).hexdigest()
    assert load_mapping(p,h,{'RELIANCE':{'isin':row['isin']}})
    with pytest.raises(ValueError):load_mapping(p,'BAD',{'RELIANCE':{'isin':row['isin']}})
    with pytest.raises(ValueError):load_mapping(p,h,{'RELIANCE':{'isin':'DIFFERENT'}})
    p.write_text(json.dumps([row,row]));h=hashlib.sha256(p.read_bytes()).hexdigest()
    with pytest.raises(ValueError):load_mapping(p,h,{'RELIANCE':{'isin':row['isin']}})

def test_mocked_upstream_authorize_subscribe_binary_decode_and_unsubscribe():
    now=[datetime(2026,10,22,5,tzinfo=timezone.utc)];p=provider(now);sent=[];stop=asyncio.Event()
    class HTTP:
        def __init__(self,**kwargs):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def get(self,url,headers):
            assert url=='https://api.upstox.com/v3/feed/market-data-feed/authorize' and headers['Authorization'].startswith('Bearer ')
            class Response:
                status_code=200
                def raise_for_status(self):pass
                def json(self):return {'data':{'authorized_redirect_uri':'wss://mock.upstox.com/feed?SECRET_REDACTED'}}
            return Response()
    class Socket:
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def send(self,value):assert isinstance(value,bytes);sent.append(json.loads(value))
        async def recv(self):stop.set();return packet(now[0])
    asyncio.run(p.run(stop=stop,client_factory=HTTP,connector=lambda *a,**k:Socket()))
    assert [x['method'] for x in sent]==['sub','unsub'];assert sent[0]['data']['mode']=='ltpc'
    assert not p.public_status()['live_connection_verified']
    assert 'SECRET' not in json.dumps(p.public_status())

def test_missing_credentials_never_attempts_network(monkeypatch):
    monkeypatch.delenv('UPSTOX_ACCESS_TOKEN',raising=False);p=UpstoxV3({})
    asyncio.run(p.run(stop=asyncio.Event(),client_factory=lambda **k:pytest.fail('network attempted')))
    assert p.state=='NOT_CONFIGURED'

@pytest.mark.parametrize('market_status,expected',[(0,'PRE_OPEN'),(1,'PRE_OPEN_ENDED'),(2,'MARKET_OPEN'),(3,'MARKET_CLOSED'),(4,'CLOSING_AUCTION'),(5,'MARKET_CLOSED')])
def test_provider_market_status_not_weekday_guess(market_status,expected):
    clock=[datetime(2026,10,22,5,tzinfo=timezone.utc)];p=provider(clock);p.decode(packet(clock[0],status=market_status));assert p.market_state==expected

def test_provider_staleness_requires_genuine_timestamp_progress():
    clock=[datetime(2026,10,22,5,tzinfo=timezone.utc)];p=provider(clock);p.decode(packet(clock[0]));p.state='CONNECTED';clock[0]+=timedelta(seconds=31)
    assert p.public_status()['status']=='STALE' and not p.public_status()['live_connection_verified']

def test_auth_expiry_never_connects_or_exposes_secrets():
    p=provider([datetime(2026,10,22,5,tzinfo=timezone.utc)])
    class HTTP:
        def __init__(self,**kwargs):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def get(self,*a,**kw):return type('Response',(),{'status_code':401})()
    asyncio.run(p.run(stop=asyncio.Event(),client_factory=HTTP,connector=lambda *a,**k:pytest.fail('expired auth connected')))
    assert p.state=='AUTH_EXPIRED' and 'MOCK_SECRET' not in json.dumps(p.public_status())

def test_reconnect_after_mock_transport_error_is_bounded_and_no_fallback():
    clock=[datetime(2026,10,22,5,tzinfo=timezone.utc)];p=provider(clock);stop=asyncio.Event();attempts=[]
    class HTTP:
        def __init__(self,**kwargs):pass
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def get(self,*a,**kw):
            attempts.append(1)
            if len(attempts)==1:raise OSError('MOCK_SECRET_IN_TRANSPORT_ERROR')
            class Response:
                status_code=200
                def raise_for_status(self):pass
                def json(self):return {'data':{'authorized_redirect_uri':'wss://mock.upstox.com/feed'}}
            return Response()
    class Socket:
        async def __aenter__(self):return self
        async def __aexit__(self,*args):pass
        async def send(self,value):pass
        async def recv(self):stop.set();return packet(clock[0])
    asyncio.run(p.run(stop=stop,client_factory=HTTP,connector=lambda *a,**k:Socket()))
    assert len(attempts)==2 and p.reconnects==1 and not p.latest and p.state=='DISCONNECTED'
    assert 'MOCK_SECRET' not in json.dumps(p.public_status())
