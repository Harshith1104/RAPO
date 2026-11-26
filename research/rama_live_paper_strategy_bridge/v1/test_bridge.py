"""Admission, integer accounting and disabled execution; all quotes synthetic fixtures."""
from copy import deepcopy
from datetime import datetime,timedelta,timezone
from types import SimpleNamespace
from threading import RLock
import pytest
from fastapi.testclient import TestClient
from paper_trading import paper_strategy_bridge as m
from paper_trading.live_strategies import Observation
from paper_trading.b3_config import Settings
from paper_trading.paper_strategy_bridge_api import create_app

NOW=datetime.fromisoformat('2026-11-02T04:30:00+00:00')
@pytest.fixture(scope='module')
def bound():return m.bindings()
@pytest.fixture
def sample(bound):
    t=deepcopy(bound['strategies']['S1'])
    quotes={s:Observation(symbol=s,isin=i['isin'],instrument_key=i['instrument_key'],quote_id='fixture-'+s,
        provider='Upstox',source_type='LIVE_OR_DELAYED_AUTHORIZED',price_paise=10000,
        market_timestamp=NOW.isoformat(),provider_timestamp=NOW.isoformat(),receive_timestamp=NOW.isoformat(),eligible=True)
        for s,i in t['identities'].items()}
    # Fixture only: no provider bytes or ingest. A small feasible adjustment.
    a=dict(initialized=True,epoch=1,revision=1,cash_paise=110000,available_paise=110000,reserved_paise=0,fee_bps=0,
        holdings={s:8 for s,w in t['weights'].items() if w>0})
    return t,quotes,a

def test_exact_binding(bound):
    a,b=bound['strategies']['S1'],bound['strategies']['S2']
    assert len([w for w in a['weights'].values() if w==.09])==10
    assert a['cash']==b['cash']==.1 and sum(b['weights'].values())==pytest.approx(.9)
    assert a['model_hash']==b['model_hash'] and a['cutoff']==b['cutoff']=='2026-10-30'
    assert set(a['identities'])==set(b['weights'])
    assert a['signal_session']=='2026-11-02'

def test_tampered_binding(monkeypatch):
    monkeypatch.setattr(m,'BINDING_SHA','bad')
    with pytest.raises(ValueError,match='TARGET_BINDING_CHANGED'):m.bindings()

@pytest.mark.parametrize('stamp,reason',[
    ('2026-10-31T10:00:00+00:00','BEFORE_INTENDED_SESSION'),
    ('2026-11-02T03:30:00+00:00','BEFORE_CONTINUOUS_SESSION'),
    ('2026-11-02T10:00:00+00:00','DATED_STRATEGY_SESSION_EXPIRED'),
    ('2026-11-03T04:30:00+00:00','DATED_STRATEGY_SESSION_EXPIRED'),
    ('2026-10-30T04:30:00+00:00','STRATEGY_NOT_YET_AVAILABLE')])
def test_session(sample,stamp,reason):
    t,q,a=sample;assert reason in m.strategy_window(t,datetime.fromisoformat(stamp))

def test_rounding_and_no_mutation(sample):
    t,q,a=sample;before=deepcopy((t,q,a));r=m.calculate(t,q,a,NOW)
    assert (t,q,a)==before and r['after']['cash_paise']==110000
    assert all(o['quantity']==0 for o in r['orders']) # 8 shares each already rounded target
    assert r['diagnostics']['nav_paise']==910000
    assert r['reasons']==['EXECUTION_AUTHORITY_DISABLED']

def test_fee_cash_and_before_after(sample):
    t,q,a=sample;a['cash_paise']=120000;a['fee_bps']=50
    r=m.calculate(t,q,a,NOW);assert len(r['orders'])==0 # still floor8
    a['cash_paise']=210000;r=m.calculate(t,q,a,NOW)
    assert len(r['orders'])==10 and all(o['quantity']==1 for o in r['orders'])
    assert r['diagnostics']['estimated_fee_paise']==500
    assert r['after']['cash_paise']==109500 and r['after']['valuation_paise']==1009500
    assert r['orders'][0]['estimated_fee_paise']==50
    assert sum(r['after']['holdings'][s]*q[s].price_paise for s in t['weights'])+r['after']['cash_paise']==r['after']['valuation_paise']

@pytest.mark.parametrize('case,reason',[
 ('uninitialized','VIRTUAL_ACCOUNT_NOT_INITIALIZED'),('reserved','VIRTUAL_ACCOUNT_UNAVAILABLE_OR_RESERVED'),
 ('negative_cash','INVALID_VIRTUAL_CASH'),('invalid_fee','INVALID_COST_SCENARIO'),
 ('outside','HOLDINGS_IDENTITY_OR_LONG_ONLY'),('short','HOLDINGS_IDENTITY_OR_LONG_ONLY'),
 ('empty_nav','INVALID_NAV'),('all_cash','TURNOVER_LIMIT'),('missing_quote','MISSING_AUTHORIZED_QUOTE'),
 ('stale','STALE_OR_FUTURE_QUOTE'),('future_quote','STALE_OR_FUTURE_QUOTE'),('identity','FROZEN_CURRENT_IDENTITY_MISMATCH'),
 ('source','QUOTE_SOURCE_PROVENANCE'),('ineligible','INELIGIBLE_QUOTE'),('zero_price','INVALID_PRICE'),
 ('closed','MARKET_CLOSED_OR_SESSION_UNQUALIFIED'),('bad_target','TARGET_BOUNDS_OR_CASH_RESERVE'),
 ('big_order','ORDER_SIZE_LIMIT'),('low_nav','INSUFFICIENT_CASH_OR_FEE_RESERVE')])
def test_guards(sample,case,reason):
    t,q,a=sample;s=next(iter(q));extra=[]
    if case=='uninitialized':a['initialized']=False
    if case=='reserved':a['reserved_paise']=10
    if case=='negative_cash':a['cash_paise']=-1
    if case=='invalid_fee':a['fee_bps']=-1
    if case=='outside':a['holdings']['OUTSIDE']=1
    if case=='short':a['holdings'][s]=-1
    if case=='empty_nav':a.update(cash_paise=0,holdings={})
    if case=='all_cash':a['holdings']={}
    if case=='missing_quote':q.pop(s)
    if case in ['stale','future_quote']:q[s]=q[s].model_copy(update={'market_timestamp':(NOW+timedelta(seconds=-31 if case=='stale' else 1)).isoformat()})
    if case=='identity':q[s]=q[s].model_copy(update={'isin':'WRONG'})
    if case=='source':q[s]=q[s].model_copy(update={'provider':'SYNTHETIC'})
    if case=='ineligible':q[s]=q[s].model_copy(update={'eligible':False})
    if case=='zero_price':q[s]=q[s].model_copy(update={'price_paise':0})
    if case=='closed':extra=['MARKET_CLOSED_OR_SESSION_UNQUALIFIED']
    if case=='bad_target':t['weights'][s]=.2
    if case=='big_order':a.update(cash_paise=1000000000,holdings={})
    if case=='low_nav':
        t['weights']={s:.1 if i<9 else 0 for i,s in enumerate(t['weights'])}
        a.update(cash_paise=110000,fee_bps=100,holdings={s:10 for s,w in t['weights'].items() if w>0})
        a['holdings'][next(iter(a['holdings']))]=9
    r=m.calculate(t,q,a,NOW,session_reasons=extra)
    assert any(reason in v for v in r['reasons']),r
    assert not r['executable'] and not r['virtual_orders_executed']

def test_post_cost_concentration(sample):
    t,q,a=sample;t['weights']={s:.1 if i<9 else 0 for i,s in enumerate(t['weights'])}
    a.update(cash_paise=100000,holdings={s:10 for s,w in t['weights'].items() if w>0},fee_bps=100)
    # Change one holding so actual trading costs push otherwise 10% names above cap.
    s=next(iter(a['holdings']));a['holdings'][s]=9;a['cash_paise']+=10000
    r=m.calculate(t,q,a,NOW);assert 'POST_COST_CONCENTRATION' in r['reasons']

@pytest.mark.parametrize('sid',['S3','S4'])
def test_blocked_strategies(bound,sample,sid):
    _,q,a=sample;r=m.calculate(bound['strategies'][sid],q,a,NOW)
    assert r['status']=='BLOCKED' and r['after'] is None and r['orders']==[]

def test_replay_and_conflicts(monkeypatch,bound,sample):
    t,q,a=sample;state={'now':NOW};a['snapshot_at']='ignored'
    class Shadow:
        provider=SimpleNamespace(lock=RLock())
        def snapshot(self):return state['now'],{'market_state':'MARKET_OPEN'},list(q.values()),deepcopy(a)
    account=SimpleNamespace(account=lambda:deepcopy(a));bridge=m.Bridge(Shadow(),account)
    monkeypatch.setattr(m,'bindings',lambda:deepcopy(bound))
    req=m.PreviewRequest(request_id='test_replay1',strategy='S1',epoch=1,revision=1)
    first=bridge.preview(req);assert bridge.preview(req)==first
    assert not first['execution_enabled'] and a['cash_paise']==110000
    state['now']+=timedelta(seconds=31)
    with pytest.raises(ValueError,match='QUOTE_OR_SESSION_CHANGED'):bridge.preview(req)
    state['now']=NOW;a['cash_paise']+=1
    with pytest.raises(ValueError,match='IDEMPOTENCY_CONFLICT'):bridge.preview(req)
    a['epoch']=2
    with pytest.raises(ValueError,match='ACCOUNT_EPOCH'):bridge.preview(req)

@pytest.fixture(scope='module')
def client(tmp_path_factory):
    app=create_app(db_path=tmp_path_factory.mktemp('bridge')/'paper.sqlite3',provider_settings=Settings(),clock=lambda:datetime(2026,10,31,10,tzinfo=timezone.utc))
    # No inference/fit/order/collection may be reached by a bridge request.
    def fail(*a,**k):raise AssertionError('forbidden operation')
    app.state.authorized_engine.submit=fail;app.state.provider.run=fail
    with TestClient(app,headers={'X-B0-Local':'1'}) as c:yield c

def test_actual_app_status_and_no_mutation(client):
    a=client.get('/api/v2/activity?mode=AUTHORIZED_LIVE').json()
    r=client.get('/api/v2/paper-strategy-bridge');assert r.status_code==200
    assert r.json()['execution_contract']['live_broker_endpoint'] is None
    p=client.post('/api/v2/paper-strategy-bridge/preview',json={'request_id':'actual_test1','strategy':'S2'})
    assert p.status_code==200 and p.json()['preview']['orders']==[]
    assert 'VIRTUAL_ACCOUNT_NOT_INITIALIZED' in p.json()['preview']['reasons']
    assert p.json()['actual_provider_observations_read']==0
    assert client.get('/api/v2/activity?mode=AUTHORIZED_LIVE').json()==a
    assert client.post('/api/v2/paper-strategy-bridge/preview',json={'request_id':'actual_test1','strategy':'S2'}).json()==p.json()

@pytest.mark.parametrize('path',['/api/v1/orders','/api/v2/orders?mode=AUTHORIZED_LIVE','/api/v2/paper-strategy-bridge/execute','/api/v2/paper-strategy-bridge/activate'])
def test_disabled_execution(client,path):assert client.post(path,json={}).status_code==403

@pytest.mark.parametrize('body',[{'request_id':'x','strategy':'S1'},{'request_id':'test_req1','strategy':'S1','price':1},
 {'request_id':'test_req1','strategy':'S1','account_id':'SYNTHETIC_STREAM'},{'request_id':'test_req1','strategy':'S5'}])
def test_request_contract(client,body):assert client.post('/api/v2/paper-strategy-bridge/preview',json=body).status_code==422

def test_origin_size_and_tamper(client,monkeypatch):
    path='/api/v2/paper-strategy-bridge/preview';body={'request_id':'test_req1','strategy':'S1'}
    assert client.post(path,json=body,headers={'Origin':'https://outside.invalid'}).status_code==403
    assert client.post(path,content='x'*2049).status_code==413
    monkeypatch.setattr(m,'BINDING_SHA','changed')
    assert client.get('/api/v2/paper-strategy-bridge').status_code==503
    assert client.post(path,json=body).status_code==503

@pytest.mark.parametrize('sid',['S1','S2'])
def test_complete_api_preview_synthetic_only(client,monkeypatch,sample,sid):
    t,q,a=sample;a['cash_paise']=210000;a['fee_bps']=50
    app=client.app;original=deepcopy(a)
    monkeypatch.setattr(app.state.shadow,'snapshot',lambda:(NOW,{'market_state':'MARKET_OPEN'},list(q.values()),deepcopy(a)))
    monkeypatch.setattr(app.state.authorized_engine,'account',lambda:deepcopy(a))
    result=client.post('/api/v2/paper-strategy-bridge/preview',json=dict(request_id='fixture_api_'+sid,strategy=sid,epoch=1,revision=1))
    assert result.status_code==200
    p=result.json()['preview'];assert p['after'] is not None and not p['executable']
    assert p['diagnostics']['nav_paise']==1010000 and all(type(o['quantity'])==int for o in p['orders'])
    assert a==original and result.json()['virtual_orders_executed']==0
    assert result.json()['paired_previews']['S1']['diagnostics']['nav_paise']==result.json()['paired_previews']['S2']['diagnostics']['nav_paise']

@pytest.mark.parametrize('patch,reason',[
    ({'source_type':'DEMO_SYNTHETIC'},'QUOTE_SOURCE_PROVENANCE'),
    ({'quality':'SYNTHETIC_TEST_ONLY'},'QUOTE_SOURCE_PROVENANCE'),
    ({'series':'BE'},'QUOTE_IDENTITY_MISMATCH'),
    ({'instrument_key':'WRONG'},'QUOTE_IDENTITY_MISMATCH')])
def test_existing_shadow_quote_port_revalidates(sample,patch,reason):
    from paper_trading.live_strategies import ShadowEvaluator
    from research.rama_live_paper_integration.v1.test_shadow import FixtureProvider
    t,q,a=sample;p=FixtureProvider()
    p.mapping={i['instrument_key']:dict(symbol=s,isin=i['isin']) for s,i in t['identities'].items()}
    p.latest={s:dict(id=o.quote_id,symbol=s,isin=o.isin,instrument_key=o.instrument_key,
        provider='Upstox',source_type=o.source_type,quality='AUTHORIZED_PRIVATE_LTPC',series='EQ',
        price_paise=o.price_paise,market_timestamp=o.market_timestamp,provider_timestamp=o.provider_timestamp,receive_timestamp=o.receive_timestamp) for s,o in q.items()}
    s=next(iter(q));p.latest[s].update(patch)
    account=SimpleNamespace(account=lambda:dict(a,positions=[]))
    snapshot=ShadowEvaluator(p,account,t['identities'],lambda:NOW).snapshot()
    observation=next(o for o in snapshot[2] if o.symbol==s)
    assert not observation.eligible and reason in observation.reasons

def test_no_quote_id_and_small_rebalance(sample):
    t,q,a=sample;s=next(iter(q));q[s]=q[s].model_copy(update={'quote_id':None})
    assert any('MISSING_PROVIDER_QUOTE_ID' in r for r in m.calculate(t,q,a,NOW)['reasons'])
    q[s]=q[s].model_copy(update={'quote_id':'fixture'})
    # Very small share price creates a nonzero below-threshold rebalance.
    for s in q:q[s]=q[s].model_copy(update={'price_paise':100})
    a['holdings']={s:900 for s,w in t['weights'].items() if w>0};a['cash_paise']=100100
    first=next(iter(a['holdings']));a['holdings'][first]-=1;a['cash_paise']+=100
    r=m.calculate(t,q,a,NOW)
    assert 'REBALANCE_BELOW_THRESHOLD' in r['reasons']

def test_local_header_required(client):
    # Preserve the inherited explicit-local write guard, including preview POSTs.
    r=client.post('/api/v2/paper-strategy-bridge/preview',headers={'X-B0-Local':'0'},json={'request_id':'header_test1','strategy':'S1'})
    assert r.status_code==403 and r.json()['error']['code']=='LOCAL_WRITE_GUARD'
