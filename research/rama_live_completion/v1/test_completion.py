"""Positive inputs are isolated SYNTHETIC fixtures; never source admission."""
import asyncio,copy,gzip,json,shutil
from contextlib import asynccontextmanager
from datetime import datetime,timezone,timedelta
from types import SimpleNamespace
import httpx,numpy as np,pandas as pd,pytest
from fastapi.testclient import TestClient
from paper_trading.b3_config import ROOT,Settings
from paper_trading.live_strategies import Observation
from paper_trading.paper_strategy_bridge import bindings
from paper_trading.strategy_completion import LEGACY_IDENTITY,value_account,legacy_review,safe_preview
from paper_trading.strategy_quote_check import check,STATUS_URL,MASTER_URL,AUTH_URL
from paper_trading.rama_x_deployment import load_components,project_x4,current_inference
from .evidence import OUT

AT=datetime.fromisoformat('2026-11-02T04:30:00+00:00')
STATUS=dict(authentication_verified=True,live_connection_verified=True,market_state='MARKET_OPEN')

def account():return dict(initialized=True,epoch=1,revision=5,cash_paise=61388927,reserved_paise=0,available_paise=61388927,fee_bps=10,
    positions=[dict(symbol='APOLLOHOSP',quantity=50,cost_paise=38572500)])
def observation(symbol='APOLLOHOSP',**kwargs):
    i=(LEGACY_IDENTITY|bindings()['strategies']['S2']['identities'])[symbol]
    return Observation(**(dict(symbol=symbol,isin=i['isin'],instrument_key=i['instrument_key'],quote_id='SYNTHETIC_QUOTE',
        provider='Upstox',source_type='LIVE_OR_DELAYED_AUTHORIZED',price_paise=800000,eligible=True,
        market_timestamp=AT.isoformat(),provider_timestamp=AT.isoformat(),receive_timestamp=AT.isoformat())|kwargs))

def test_exact_NAV_and_pnl_with_eligible_identity():
    a=account();original=copy.deepcopy(a);v=value_account(a,{'APOLLOHOSP':observation()},STATUS,LEGACY_IDENTITY,AT)
    assert v['valuation_paise']==101388927 and v['equity_paise']==40000000
    assert v['positions'][0]['unrealized_paise']==1427500
    assert v['positions'][0]['current_weight']==40000000/101388927 and a==original
    t=bindings()['strategies']['S1'];r=legacy_review(a,v,t)
    assert r['selected_policy'] is None and len(r['options'])==3
    assert r['account_target_distance']==pytest.approx(.9)
    assert r['legacy_value_paise']==40000000
    assert r['options'][0]['maximum_cash_after_full_account_reserve_paise']==51250034

@pytest.mark.parametrize('case',['stale','future','synthetic','missing_id','wrong_isin','wrong_key','missing_quote','closed','disconnected','unauthenticated'])
def test_all_marks_fail_closed(case):
    q=observation();status=dict(STATUS)
    if case=='stale':q=q.model_copy(update=dict(market_timestamp=(AT-timedelta(seconds=31)).isoformat()))
    if case=='future':q=q.model_copy(update=dict(market_timestamp=(AT+timedelta(seconds=1)).isoformat()))
    if case=='synthetic':q=q.model_copy(update=dict(provider='Synthetic',source_type='DEMO_SYNTHETIC'))
    if case=='missing_id':q=q.model_copy(update=dict(quote_id=None))
    if case=='wrong_isin':q=q.model_copy(update=dict(isin='WRONG'))
    if case=='wrong_key':q=q.model_copy(update=dict(instrument_key=None))
    if case=='closed':status['market_state']='MARKET_CLOSED'
    if case=='disconnected':status['live_connection_verified']=False
    if case=='unauthenticated':status['authentication_verified']=False
    v=value_account(account(),{} if case=='missing_quote' else {'APOLLOHOSP':q},status,LEGACY_IDENTITY,AT)
    assert not v['valuation_qualified'] and v['valuation_paise'] is None
    assert v['positions'][0]['unrealized_paise'] is None

@pytest.mark.parametrize('at',['2026-11-01T04:30:00+00:00','2026-11-02T03:30:00+00:00','2026-11-03T04:30:00+00:00'])
def test_session_failure_never_exposes_instructions(at):
    t=bindings()['strategies']['S1'];quotes={s:observation(s) for s in t['weights']}
    a=dict(account(),holdings={s:1 for s in t['weights']},positions=[])
    r=safe_preview(t,quotes,a,STATUS,datetime.fromisoformat(at))
    assert r['orders']==[] and r['after'] is None and r['classification']=='BLOCKED_PENDING_SESSION'

def test_outside_holding_prevents_full_rebalance_even_with_marks():
    a=account();a['holdings']={'APOLLOHOSP':50}
    r=safe_preview(bindings()['strategies']['S2'],{'APOLLOHOSP':observation()},a,STATUS,AT)
    assert r['orders']==[] and 'HOLDINGS_IDENTITY_OR_LONG_ONLY' in r['reasons']

def test_whole_share_fee_and_actual_distance_fixture_only():
    from paper_trading.engine import fee
    t=bindings()['strategies']['S1'];prices={s:observation(s,price_paise=10000) for s in t['weights']}
    # Near target, with one 1% whole-share rebalance and a fee-safe cash surplus.
    a=dict(initialized=True,holdings={s:88 if w else 0 for s,w in t['weights'].items()},cash_paise=1205000,reserved_paise=0,fee_bps=10)
    r=safe_preview(t,prices,a,STATUS,AT)
    assert r['diagnostics'] and r['diagnostics']['target_distance']==pytest.approx(.9-8800000/10005000)
    assert r['diagnostics']['one_way_reallocation']==pytest.approx(200000/10005000)
    assert len(r['orders'])==10 and all(o['quantity']==2 and o['estimated_fee_paise']==fee(20000,10)==20 for o in r['orders'])
    assert r['after']['cash_paise']==1004800 and not r['executable']

def test_turnover_is_account_distance_not_saved_strategy_distance():
    t=bindings()['strategies']['S1'];a=dict(initialized=True,holdings={},cash_paise=10000000,reserved_paise=0,fee_bps=10)
    r=safe_preview(t,{s:observation(s,price_paise=10000) for s in t['weights']},a,STATUS,AT)
    assert 'TURNOVER_LIMIT' in r['reasons'] and not r['orders']
    assert r['account_distance_review']['target_distance']==pytest.approx(.9)

@pytest.mark.parametrize('status',['NORMAL_OPEN','CLOSING_END','UNKNOWN'])
def test_one_status_outside_target_never_subscribes(tmp_path,status):
    calls=[]
    def handler(request):
        calls.append(request);return httpx.Response(200,json={'status':'success','data':{'status':status}})
    factory=lambda **kw:httpx.AsyncClient(transport=httpx.MockTransport(handler),**kw)
    def forbidden(*a,**k):raise AssertionError('NO_WEBSOCKET_OUTSIDE_SESSION')
    r=asyncio.run(check(Settings(token='SYNTHETIC_SECRET',enabled=True),SimpleNamespace(account=account),tmp_path,
        client_factory=factory,connector=forbidden,clock=lambda:AT-timedelta(days=1)))
    assert len(calls)==1 and r['websocket_connections']==0 and r['observations_received']==0
    assert r['classification']=='BLOCKED_PENDING_SESSION' and 'SYNTHETIC_SECRET' not in str(r)

@pytest.mark.parametrize('code',[401,403,429,500])
def test_source_denial_is_not_mislabeled_session_failure(tmp_path,code):
    factory=lambda **kw:httpx.AsyncClient(transport=httpx.MockTransport(lambda _:httpx.Response(code)),**kw)
    r=asyncio.run(check(Settings(token='SYNTHETIC_SECRET',enabled=True),SimpleNamespace(account=account),tmp_path,
        client_factory=factory,clock=lambda:AT))
    assert r['classification']=='BLOCKED_PENDING_EXTERNAL_SOURCE' and r['http_requests']==1
    assert r['websocket_connections']==0

def test_bounded_16_security_wire_snapshot_synthetic_only(tmp_path):
    ids=bindings()['strategies']['S2']['identities']|LEGACY_IDENTITY;calls=[];sent=[]
    master=[dict(trading_symbol=s,isin=i['isin'],instrument_key=i['instrument_key'],exchange='NSE',segment='NSE_EQ',instrument_type='EQ',tick_size=5,lot_size=1) for s,i in ids.items()]
    def handler(request):
        calls.append(str(request.url))
        if str(request.url)==STATUS_URL:return httpx.Response(200,json={'status':'success','data':{'status':'NORMAL_OPEN'}})
        if str(request.url)==MASTER_URL:return httpx.Response(200,content=gzip.compress(json.dumps(master).encode()))
        if str(request.url)==AUTH_URL:return httpx.Response(200,json={'data':{'authorized_redirect_uri':'wss://fixture.upstox.com/'}})
        raise AssertionError('UNEXPECTED_NETWORK_REQUEST')
    class WS:
        async def send(self,raw):sent.append(json.loads(raw))
        async def recv(self):
            from paper_trading.b2_provider import FeedResponse
            ms=int(AT.timestamp()*1000);m=FeedResponse(currentTs=ms,type=0);m.marketInfo.segmentStatus['NSE_EQ']=2
            for i in ids.values():
                f=m.feeds[i['instrument_key']].ltpc;f.ltp=8000;f.cp=7999;f.ltt=ms
            return m.SerializeToString()
    @asynccontextmanager
    async def connector(*a,**k):yield WS()
    factory=lambda **kw:httpx.AsyncClient(transport=httpx.MockTransport(handler),**kw)
    r=asyncio.run(check(Settings(token='SYNTHETIC_SECRET',enabled=True),SimpleNamespace(account=account),tmp_path,
        client_factory=factory,connector=connector,clock=lambda:AT))
    assert not r.get('error') and len(calls)==3
    assert len(r['requested_keys'])==16 and r['eligible_quotes_at_observation']==16
    assert r['valuation_at_observation']['valuation_paise']==101388927
    assert all(not v['orders'] for v in r['previews_at_observation'].values())
    assert [m['method'] for m in sent]==['sub','unsub']
    assert not list(tmp_path.glob('*.protobuf'))  # Optional market audit remains OFF.
    assert r['connected_now'] is False and r['current_eligible_quotes']==0

@pytest.fixture
def app(tmp_path,monkeypatch):
    from paper_trading.strategy_terminal_api import create_app
    shutil.copy2(ROOT/'paper_trading/runtime/b0-authorized.sqlite3',tmp_path/'paper-authorized.sqlite3')
    app=create_app(db_path=tmp_path/'paper.sqlite3',provider_settings=Settings())
    def forbidden(*a,**k):raise AssertionError('EXECUTION_OR_UNATTENDED_FEED')
    app.state.authorized_engine.submit=forbidden;app.state.provider.run=forbidden
    return app

def test_real_account_projection_and_sources_stay_isolated(app,monkeypatch):
    def forbidden():raise AssertionError('CREDENTIALS_READ_ON_GET')
    monkeypatch.setattr('paper_trading.strategy_completion_api.load_settings',forbidden)
    with TestClient(app) as c:
        a=app.state.authorized_engine.account();d=c.get('/api/v2/strategy-terminal').json()
        assert d['account']['cash_paise']==61388927 and d['account']['positions'][0]['quantity']==50
        assert d['completion']['last_mission_check']['exchange_status']=='CLOSING_END'
        assert not d['provider']['live_connection_verified'] and d['completion']['latest_explicit_check'] is None
        assert d['completion']['current_master']['valid']
        assert 'APOLLOHOSP' in d['completion']['current_master']['identities']
        assert d['account']['positions'][0]['identity_scope']=='HASH_VERIFIED_CURRENT_MASTER'
        assert app.state.authorized_engine.account()==a

def test_current_master_expires_without_recertifying_identity_or_quotes(app,monkeypatch):
    monkeypatch.setattr(app.state.engine,'clock',lambda:AT+timedelta(days=2))
    from paper_trading.strategy_terminal_api import snapshot
    d=snapshot(app)
    assert not d['completion']['current_master']['valid']
    assert d['account']['valuation_paise'] is None

def test_explicit_request_local_guard_cache_and_account_epoch(app,monkeypatch):
    calls=[]
    async def fixture(*args,**kwargs):calls.append(1);return dict(classification='BLOCKED_PENDING_SESSION',finished_at=AT.isoformat(),connected_now=False)
    monkeypatch.setattr('paper_trading.strategy_completion_api.load_settings',lambda:Settings())
    monkeypatch.setattr('paper_trading.strategy_completion_api.bounded',fixture)
    with TestClient(app) as c:
        body=dict(request_id='SYNTHETIC_once',account_id='AUTHORIZED_LIVE',epoch=1,revision=5)
        assert c.post('/api/v2/strategy-readiness/check',json=body).status_code==403
        assert c.post('/api/v2/strategy-readiness/check',headers={'X-B0-Local':'1','Origin':'https://evil.test'},json=body).status_code==403
        for _ in range(2):assert c.post('/api/v2/strategy-readiness/check',headers={'X-B0-Local':'1'},json=body).status_code==200
        assert len(calls)==1
        assert c.post('/api/v2/strategy-readiness/check',headers={'X-B0-Local':'1'},json=body|dict(revision=6)).status_code==409

@pytest.mark.parametrize('path',['/api/v2/orders?mode=AUTHORIZED_LIVE','/api/v1/orders','/api/v2/strategy-readiness/execute','/api/v2/strategy-readiness/activate'])
def test_no_execution_path(app,path):
    with TestClient(app) as c:assert c.post(path,headers={'X-B0-Local':'1'},json={}).status_code==403

def test_hash_drift_suppresses_terminal(app,monkeypatch):
    monkeypatch.setattr('paper_trading.strategy_completion_api.MANIFEST_SHA','changed')
    with TestClient(app) as c:assert c.get('/api/v2/strategy-terminal').status_code==503

def test_HMM_finite_matrix_has_exact_original_universe_and_no_invented_clock():
    m=pd.read_csv(OUT/'HMM_30_STOCK_ELIGIBILITY.csv');r=json.loads((OUT/'hmm_resolution.json').read_text())
    assert set(m.symbol)==set(r['original_universe']) and len(m)==26748
    assert m[m.date.eq('2026-10-30')].eligible_return.sum()==15
    assert m[m.date.lt('2024-05-02')].date_kind.eq('CALENDAR_REVIEW_CANDIDATE_NOT_ASSERTED_SESSION').all()
    assert not m[m.date.lt('2024-05-02')].eligible_return.any()
    assert r['current_filter_calls']==0 and r['S3_weights'] is None

def test_X4_loaded_components_and_real_inference_denied_without_refitting():
    b=load_components();r=current_inference(b,None,dict(status='QUALIFIED'))
    assert r['forecast'] is None and r['inference_calls']==0
    assert b['research_components_complete'] and b['recovered_control_median']==pytest.approx(-8.217595208359068)
    assert b['hmm']['training_end']=='2021-12-31'  # Different from S3 HMM.
    recovery=json.loads((OUT/'x4_recovered_components.json').read_text())
    assert recovery['rows_replayed']==9112 and recovery['maximum_absolute_forecast_difference']<1e-18
    assert recovery['model_fits']==0 and not recovery['current_prediction']

@pytest.mark.parametrize('case',['order','missing','range','scale'])
def test_X4_feature_contract_rejects_unsafe_inputs(case):
    b=load_components();m=copy.deepcopy(b['model']);signals=np.array([[.2,-.1]]);c=np.array(m['scaler_mean']);order=b['feature_order']
    if case=='order':order=order[::-1]
    if case=='missing':c[0]=np.nan
    if case=='range':signals[0,0]=.8
    if case=='scale':m['scaler_scale'][0]=0
    with pytest.raises(ValueError):project_x4(m,signals,c,[.5,.5],b['hmm']['transition'],-8,
        feature_order=order,control_order=b['control_order'])

def test_X4_pure_numeric_algebra_fixture_only():
    b=load_components();m=copy.deepcopy(b['model']);m['coefficients']=[0.]*7
    s=np.array([[.2,-.1],[-.3,.4]])
    r=project_x4(m,s,m['scaler_mean'],[.5,.5],b['hmm']['transition'],0,
        feature_order=b['feature_order'],control_order=b['control_order'])
    np.testing.assert_allclose(r['forecast'],s@np.array(m['expert_coefficients'])*.1,rtol=0,atol=1e-19)
    assert r['full_gate']==1 and r['model_fits']==0

def test_X4_hash_drift_is_not_loadable(tmp_path):
    for path in (ROOT/'outputs/b4_2/v2').glob('*.json'):shutil.copy2(path,tmp_path/path.name)
    (tmp_path/'calibration_models.json').write_text('[]')
    with pytest.raises(ValueError):load_components(tmp_path)
