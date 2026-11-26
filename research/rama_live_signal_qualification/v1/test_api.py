"""Actual app, isolated accounts, no credential loading or provider connection."""
from datetime import datetime,timezone
import pytest
from fastapi.testclient import TestClient
from paper_trading.b3_config import Settings
from paper_trading.qualified_rank_api import create_app
@pytest.fixture
def client(tmp_path,monkeypatch):
    def forbidden(*a,**k):raise AssertionError('NO_CREDENTIAL_NETWORK_ORDER_OR_FIT_CALL')
    monkeypatch.setattr('paper_trading.b3_config.load_settings',forbidden)
    app=create_app(db_path=tmp_path/'isolated.sqlite3',provider_settings=Settings())
    monkeypatch.setattr(app.state.provider,'run',forbidden)
    monkeypatch.setattr(app.state.authorized_engine,'submit',forbidden)
    monkeypatch.setattr('research.qualification_b48.core.frozen_preview',forbidden)
    with TestClient(app) as c:yield c
def test_current_get_is_admission_only_and_real_inputs_blocked(client):
    result=client.get('/api/v2/qualified-rank')
    assert result.status_code==200 and result.json()['status']=='BLOCKED'
    assert result.json()['scores'] is None and result.json()['eligible_count']==0
def test_explicit_attempt_idempotent_no_execution_or_source_polling(client):
    path='/api/v2/qualified-rank/evaluate';body=dict(request_id='test_qualification_01');headers={'X-B0-Local':'1'}
    first=client.post(path,headers=headers,json=body)
    assert first.status_code==200 and first.json()['status']=='BLOCKED'
    assert first.json()==client.post(path,headers=headers,json=body).json()
    assert first.json()['orders_executed']==0 and not first.json()['current_signal_computed']
@pytest.mark.parametrize('extra',[{'execute':True},{'features':[1]},{'cutoff':'2026-10-23'},{'model':'override'}])
def test_client_cannot_inject_evidence_or_execution(client,extra):
    result=client.post('/api/v2/qualified-rank/evaluate',headers={'X-B0-Local':'1'},json=dict(request_id='test_qualification_02',**extra))
    assert result.status_code==422
def test_local_guard_and_no_activation_endpoint(client):
    assert client.post('/api/v2/qualified-rank/evaluate',json={'request_id':'test_qualification_03'}).status_code==403
    assert client.post('/api/v2/qualified-rank/execute',headers={'X-B0-Local':'1'},json={}).status_code==403
    assert client.post('/api/v2/qualified-rank/evaluate',headers={'X-B0-Local':'1'},content=b'x'*3000).status_code==413
