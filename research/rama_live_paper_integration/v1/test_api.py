"""Actual app composition with disabled credentials/network and isolated DBs."""
import pytest
from fastapi.testclient import TestClient
from paper_trading.live_strategy_api import create_app
from paper_trading.b3_config import Settings
from paper_trading.live_strategies import OUT
from research.rama_live_paper_integration.v1.test_shadow import NOW
@pytest.fixture
def client(tmp_path,monkeypatch):
    def prohibited(*a,**k):raise AssertionError('CREDENTIAL_OR_NETWORK_OR_EXECUTION_CALL')
    monkeypatch.setattr('paper_trading.b3_config.load_settings',prohibited)
    app=create_app(db_path=tmp_path/'paper.sqlite3',clock=lambda:NOW,provider_settings=Settings())
    monkeypatch.setattr(app.state.engine,'submit',prohibited)
    monkeypatch.setattr(app.state.authorized_engine,'submit',prohibited)
    monkeypatch.setattr(app.state.provider,'run',prohibited)
    with TestClient(app) as c:yield c
def test_actual_api_account_and_shadow_routes_coexist(client):
    assert client.get('/api/v1/health').status_code==200
    assert client.get('/api/v2/account?mode=AUTHORIZED_LIVE').status_code==200
    monitor=client.get('/api/v2/live-strategies').json()
    assert monitor['mode']=='SHADOW_ONLY' and monitor['evaluations']==0
    assert not monitor['execution_enabled'] and monitor['source']['observations']==0
    assert len(monitor['observations'])==40
def test_explicit_evaluation_only_and_idempotent_no_ledger_write(client):
    before=client.get('/api/v2/activity?mode=AUTHORIZED_LIVE').json()
    headers={'X-B0-Local':'1'};body={'request_id':'api_fixture_001'}
    first=client.post('/api/v2/live-strategies/evaluate',headers=headers,json=body);assert first.status_code==200
    assert first.json()==client.post('/api/v2/live-strategies/evaluate',headers=headers,json=body).json()
    result=first.json();assert result['actual_provider_observations_read']==result['virtual_orders_executed']==0
    assert all(s['status']=='BLOCKED_SOURCE_PROVENANCE' for s in result['strategies'])
    assert all(s['target_weights'] is None and not s['proposed_orders'] for s in result['strategies'])
    assert before==client.get('/api/v2/activity?mode=AUTHORIZED_LIVE').json()
    assert client.get('/api/v2/live-strategies').json()['evaluations']==1
@pytest.mark.parametrize('body',[{'request_id':'short'},{'request_id':'api_fixture_002','features':[1]},
    {'request_id':'api_fixture_002','execute':True},{'request_id':'api_fixture_002','model':'x'},
    {'request_id':'api_fixture_002','mode':'SYNTHETIC_STREAM'}])
def test_clients_cannot_supply_features_models_execution_or_modes(client,body):
    assert client.post('/api/v2/live-strategies/evaluate',headers={'X-B0-Local':'1'},json=body).status_code==422
@pytest.mark.parametrize('path',['execute','orders','activate','collect','approve'])
def test_no_strategy_execution_surface(client,path):
    assert client.post('/api/v2/live-strategies/'+path,headers={'X-B0-Local':'1'},json={}).status_code==403
def test_local_origin_guard_and_bounded_payload(client):
    path='/api/v2/live-strategies/evaluate'
    assert client.post(path,json={'request_id':'api_fixture_003'}).status_code==403
    assert client.post(path,headers={'X-B0-Local':'1','Origin':'https://invalid.example'},json={'request_id':'api_fixture_003'}).status_code==403
    assert client.post(path,headers={'X-B0-Local':'1'},content=b'x'*3000).status_code==413
def test_catalog_tamper_fails_closed_without_leaking_exception(client,monkeypatch):
    monkeypatch.setattr('paper_trading.live_strategies.CATALOG_SHA256','0'*64)
    result=client.get('/api/v2/live-strategies');assert result.status_code==503
    assert result.json()['error']['code']=='SHADOW_EVIDENCE_INVALID'
def test_pinned_model_tamper_refusal_without_touching_original(client,monkeypatch,tmp_path):
    import paper_trading.live_strategies as module
    monkeypatch.setattr(module,'ROOT',tmp_path)
    assert client.get('/api/v2/live-strategies').status_code==503
def test_existing_manual_order_workflow_not_removed(client):
    paths={route.path for route in client.app.routes}
    assert '/api/v2/orders' in paths and '/api/v2/stream' in paths
    assert not any('broker' in p for p in paths)

def test_prospective_state_drift_refuses_shadow_result(client,monkeypatch):
    monkeypatch.setattr('paper_trading.live_strategies.STATE_PINS_SHA256','0'*64)
    assert client.get('/api/v2/live-strategies').status_code==503
    assert client.post('/api/v2/live-strategies/evaluate',headers={'X-B0-Local':'1'},json={'request_id':'api_fixture_004'}).status_code==503

def test_blocked_decision_never_calls_numeric_model_or_order_adapters(client,monkeypatch):
    def prohibited(*a,**k):raise AssertionError('BLOCKED_INPUT_COMPUTATION')
    for name in ['rank_inference','filtered_regime','constrained_target','preview_orders']:
        monkeypatch.setattr('paper_trading.live_strategies.'+name,prohibited)
    result=client.post('/api/v2/live-strategies/evaluate',headers={'X-B0-Local':'1'},json={'request_id':'api_fixture_005'})
    assert result.status_code==200 and result.json()['virtual_orders_executed']==0
