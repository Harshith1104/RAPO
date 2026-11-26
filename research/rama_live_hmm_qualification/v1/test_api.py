"""Current read-only HMM endpoint inside actual app; credentials never loaded."""
import pytest
from fastapi.testclient import TestClient
from paper_trading.b3_config import Settings
from paper_trading.live_hmm_api import create_app

@pytest.fixture
def client(tmp_path,monkeypatch):
    def no(*a,**k):raise AssertionError('CREDENTIAL_NETWORK_MODEL_OR_EXECUTION_CALL')
    monkeypatch.setattr('paper_trading.b3_config.load_settings',no)
    app=create_app(db_path=tmp_path/'paper.sqlite3',provider_settings=Settings())
    monkeypatch.setattr(app.state.provider,'run',no);monkeypatch.setattr(app.state.authorized_engine,'submit',no)
    monkeypatch.setattr('research.nse_alpha_repair.filtering.forward_filter',no)
    monkeypatch.setattr('research.nse_mvo_stability.optimizer.allocate',no)
    with TestClient(app)as result:yield result

def test_current_S2_and_blocked_S3_are_separate(client):
    r=client.get('/api/v2/live-hmm');assert r.status_code==200
    p=r.json();assert len(p['s2']['weights'])==15 and p['s2']['input_covariance_rows']==537
    assert p['s3']['weights']is p['hmm']['filtered_probabilities']is None
    assert p['hmm']['last_supported_feature_input_cutoff']=='2026-10-23'
    assert client.get('/api/v1/health').status_code==200

@pytest.mark.parametrize('method',['post','put','patch','delete'])
@pytest.mark.parametrize('path',['','/evaluate','/orders','/execute','/collect'])
def test_all_new_mutations_denied(client,method,path):
    assert client.request(method.upper(),'/api/v2/live-hmm'+path,headers={'X-B0-Local':'1'},json={}).status_code==403

def test_GET_is_read_only_and_no_new_inference_or_account_change(client):
    before=client.get('/api/v2/activity?mode=AUTHORIZED_LIVE').json()
    a=client.get('/api/v2/live-hmm').json();b=client.get('/api/v2/live-hmm').json()
    for p in [a,b]:p.pop('served_at')
    assert a==b and client.get('/api/v2/activity?mode=AUTHORIZED_LIVE').json()==before

def test_evidence_drift_returns_no_probabilities_or_weight_payload(client,monkeypatch):
    monkeypatch.setattr('paper_trading.live_hmm_api.PAYLOAD_SHA256','0'*64)
    r=client.get('/api/v2/live-hmm');assert r.status_code==503
    assert r.json()['error']['code']=='HMM_QUALIFICATION_EVIDENCE_INVALID'

def test_addon_and_React_workspace_are_served_without_new_build(client):
    r=client.get('/live-strategies');assert r.status_code==200
    assert '/hmm-assets/current-hmm.js'in r.text and '/markowitz-assets/assets/live-markowitz-'in r.text
    assert client.get('/hmm-assets/current-hmm.js').status_code==200
