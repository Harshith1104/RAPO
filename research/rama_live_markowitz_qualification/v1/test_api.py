"""Read-only actual-app endpoints with isolated accounts and disabled provider."""
import pytest
from fastapi.testclient import TestClient
from paper_trading.b3_config import Settings
from paper_trading.live_markowitz_api import create_app
@pytest.fixture
def client(tmp_path,monkeypatch):
    def forbidden(*a,**k):raise AssertionError('CREDENTIAL_NETWORK_ORDER_OR_FIT_CALL')
    monkeypatch.setattr('paper_trading.b3_config.load_settings',forbidden)
    app=create_app(db_path=tmp_path/'paper.sqlite3',provider_settings=Settings())
    monkeypatch.setattr(app.state.provider,'run',forbidden)
    monkeypatch.setattr(app.state.authorized_engine,'submit',forbidden)
    monkeypatch.setattr('research.nse_mvo_stability.optimizer.allocate',forbidden)
    with TestClient(app) as c:yield c
def test_saved_rank_and_blocked_s2_s3_visible_in_actual_app(client):
    r=client.get('/api/v2/live-markowitz');assert r.status_code==200
    p=r.json();assert len(p['rank']['scores'])==15 and p['s2']['weights'] is p['s3']['weights'] is None
    assert p['controls']['optimizer_calls']==0 and not p['portfolio_snapshot']['initialized']
    assert client.get('/api/v2/status').status_code==200 and client.get('/api/v1/health').status_code==200
@pytest.mark.parametrize('path',['','/evaluate','/execute','/orders','/activate','/collect'])
def test_no_new_mutating_routes(client,path):
    assert client.post('/api/v2/live-markowitz'+path,headers={'X-B0-Local':'1'},json={}).status_code==403
def test_integrity_drift_refuses_weights_and_no_upstream_exception_leak(client,monkeypatch):
    monkeypatch.setattr('paper_trading.live_markowitz_api.PAYLOAD_SHA256','0'*64)
    r=client.get('/api/v2/live-markowitz');assert r.status_code==503
    assert r.json()['error']['code']=='QUALIFICATION_EVIDENCE_INVALID'
def test_no_account_or_activity_mutation_on_reads(client):
    a=client.get('/api/v2/activity?mode=AUTHORIZED_LIVE').json()
    first=client.get('/api/v2/live-markowitz').json();second=client.get('/api/v2/live-markowitz').json()
    for p in [first,second]:p.pop('served_at')
    assert first==second and client.get('/api/v2/activity?mode=AUTHORIZED_LIVE').json()==a
