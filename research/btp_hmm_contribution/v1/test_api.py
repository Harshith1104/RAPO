import pytest
from fastapi.testclient import TestClient
import paper_trading.hmm_contribution_api as api

@pytest.fixture(scope='module')
def client():
 with TestClient(api.create_app()) as c:yield c

def test_sealed_source_label_and_counts(client):
 r=client.get('/api/v1/research/hmm-contribution');assert r.status_code==200
 d=r.json();assert d['source_label']=='HISTORICAL_EXPLORATORY'
 assert d['summary']['valid_archived_computational_pairs']==33 and len(d['per_date'])==33
 assert d['summary']['independent_realized_risk_reduction']=='NOT_ESTIMABLE'
 assert d['new_signals'] is d['new_model_fits'] is False

@pytest.mark.parametrize('method',['POST','PUT','PATCH','DELETE'])
def test_readonly_mutations_denied(client,method):
 for p in ['/api/v1/research/hmm-contribution','/api/v1/research/strategies','/api/v1/orders']:
  assert client.request(method,p,json={}).status_code==405

@pytest.mark.parametrize('name',['allocation_distance.svg','common_risk_difference.png','state_probability_vs_distance.svg','one_date_weights.svg','concentration_comparison.svg'])
def test_chart_artifacts_are_readonly_and_source_labeled(client,name):
 r=client.get('/api/v1/research/hmm-contribution/chart/'+name);assert r.status_code==200
 if name.endswith('svg'):assert b'Historical exploratory' in r.content and b'33/33' in r.content

def test_old_five_view_payload_and_strict_refusal_still_work(client):
 r=client.get('/api/v1/research/strategies');assert r.status_code==200 and len(r.json()['snapshot']['strategies'])==4
 assert client.get('/api/v1/research/strategies?strict=true').json()['snapshot']['status']=='NOT_ESTIMABLE'
 assert client.get('/research/hmm-contribution').status_code==200
 assert not hasattr(client.app.state,'engine')

def test_unavailable_or_changed_analysis_is_not_recomputed(client,monkeypatch):
 def changed(*a,**k):raise ValueError('SEALED_SOURCE_CHANGED')
 monkeypatch.setattr(api,'read_analysis',changed)
 r=client.get('/api/v1/research/hmm-contribution');assert r.status_code==503 and r.json()['detail']['status']=='NOT_ESTIMABLE'

def test_manifest_hash_failure_and_allowlisted_downloads(client,monkeypatch):
 old=api.digest
 monkeypatch.setattr(api,'digest',lambda p:'0'*64 if str(p).endswith('SUMMARY_METRICS.json') else old(p))
 assert client.get('/api/v1/research/hmm-contribution').status_code==503
 assert client.get('/api/v1/research/hmm-contribution/file/.env').status_code==404
 assert client.get('/api/v1/research/hmm-contribution/chart/unknown.svg').status_code==404

def test_all_endpoint_methods_are_nonmutating(client):
 assert all(not(set(getattr(r,'methods',[]))&{'POST','PUT','DELETE','PATCH'}) for r in client.app.routes)
 assert client.get('/api/v1/health').json()['credentials_loaded'] is False
