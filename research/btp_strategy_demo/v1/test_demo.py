"""Focused offline evidence/strategy/API tests. Never creates an operational store."""
import copy,json,sqlite3
from pathlib import Path
import numpy as np
import pytest
from fastapi.testclient import TestClient
from research.btp_strategy_demo.v1 import core
from research.btp_strategy_demo.v1.core import *
from paper_trading.strategy_demo_api import create_app,EvidenceReader

@pytest.fixture(scope='module')
def demo():
 manifest=json.loads((OUT/'strategy_manifest.json').read_bytes())
 return ResearchStrategies(Artifacts(manifest['inputs_sha256']))
@pytest.fixture(scope='module')
def bundle():return json.loads((OUT/'strategy_bundle.json').read_bytes())
@pytest.fixture(scope='module')
def client():
 with TestClient(create_app()) as c:yield c

def test_stable_rank_order_and_ties():
 rows=[dict(symbol='B',score=.2),dict(symbol='A',score=.2),dict(symbol='C',score=.1)]
 assert stable_ranks(rows).symbol.tolist()==['A','B','C']
 assert stable_ranks(list(reversed(rows))).symbol.tolist()==['A','B','C']

@pytest.mark.parametrize('date',['2021-01-01','2022-01-03','2023-11-01'])
def test_frozen_ridge_reproduces_archived_scores(demo,date):
 rows,_=demo.rank_rows(date)
 assert rows.score.notna().all() and rows.information_through.lt(date).all()
 assert rows['rank'].tolist()==list(range(1,len(rows)+1))

def test_all_displayed_dates_bind_calibration_and_preoutcome_inputs(bundle):
 for date,s in bundle['snapshots'].items():
  assert s['calibration']['training_end']<date and s['calibration']['calibration_end']<date
  assert all(r['information_through']<date for r in s['rank_rows'])
  assert not any('future_return' in key or 'target_rank' in key for r in s['rank_rows'] for key in r)
  if s['hmm']['status']=='AVAILABLE':assert s['hmm']['last_training_observation']<=s['hmm']['information_through']<date

def test_future_outcomes_do_not_enter_new_allocations(demo):
 before=demo.snapshot('2023-11-01');original=demo.pred.copy()
 try:
  demo.pred['future_return20']=1e6;demo.pred['target_rank']=-1e6
  after=demo.snapshot('2023-11-01')
  assert before==after
 finally:demo.pred=original

def test_future_prices_do_not_enter_earlier_decision(demo):
 date='2022-06-01';before=demo.snapshot(date);original=demo.returns.copy()
 try:
  demo.returns.loc[demo.returns.index>=pd.Timestamp(date)]=.8
  after=demo.snapshot(date)
  assert before==after
 finally:demo.returns=original

@pytest.mark.parametrize('p,info,date,fit',[([.2,.2],'2023-10-31','2023-11-01','2022-12-30'),([-.1,1.1],'2023-10-31','2023-11-01','2022-12-30'),([.4,.6],'2023-11-01','2023-11-01','2022-12-30'),([.4,.6],'2023-10-31','2023-11-01','2023-11-01')])
def test_hmm_probability_and_alignment_reject_invalid(p,info,date,fit):
 with pytest.raises(ValueError):validate_hmm(p,info,date,fit)

def test_hmm_evaluation_timeline_and_statistics_are_training_only(bundle):
 for s in bundle['snapshots'].values():
  h=s['hmm']
  if h['status']!='AVAILABLE':continue
  np.testing.assert_allclose(sum(h['filtered']),1,atol=1e-8);np.testing.assert_allclose(sum(h['next_session']),1,atol=1e-8)
  for r in h['timeline']:
   assert h['fit_end']<r['information_through']<=h['information_through'] and r['information_through']<r['forecast_session']
   assert abs(r['filtered_0']+r['filtered_1']-1)<1e-8
  for r in h['statistics']:assert r['training_end']==h['fit_end'] and r['classification']=='TRAINING_DESCRIPTIVE_NOT_FORECAST'

def test_markowitz_all_dates_conserve_cash_and_bounds(bundle):
 for s in bundle['snapshots'].values():
  for p in s['strategies']+s['controls']:
   if not p.get('weights'):continue
   w=np.array([r['weight'] for r in p['weights']]);assert np.isfinite(w).all()
   assert w.min()>=-1e-8 and w.max()<=.1000001 and abs(w.sum()+p['cash_weight']-1)<1e-8
   assert abs(w.sum()-.9)<1e-7 and p['genuine'] is False and p['executed'] is False

def test_ill_conditioned_covariance_uses_existing_regularization():
 n=15;c=np.ones((n,n))*.0001
 w,d=allocate(np.zeros(n),c,np.zeros(n),np.zeros(n),np.ones(n,bool),Constraints(min_exposure=.9,max_exposure=.9,max_weight=.1),method='regularized_mvo')
 assert abs(w.sum()-.9)<1e-7 and w.max()<=.1000001 and d['ridge']>0 and np.isfinite(d['condition_number'])

def test_infeasible_caps_emit_no_fallback():
 with pytest.raises(ValueError,match='infeasible'):allocate(np.zeros(5),np.eye(5)*.001,np.zeros(5),np.zeros(5),np.ones(5,bool),Constraints(min_exposure=.9,max_exposure=.9,max_weight=.1),method='regularized_mvo')

def test_wrong_mean_units_cannot_enter_optimizer():
 with pytest.raises(ValueError,match='unit/horizon'):allocate(np.zeros(15),np.eye(15)*.001,np.zeros(15),np.zeros(15),np.ones(15,bool),method='regularized_mvo',expected_units='RANK_SCORE')

def test_optimizer_failure_is_explicit(demo,monkeypatch):
 def fail(*args,**kwargs):raise ValueError('SYNTHETIC_SOLVER_REFUSAL')
 monkeypatch.setattr(core,'allocate',fail)
 s=demo.snapshot('2023-11-01')
 assert s['strategies'][0]['status']=='EXPLORATORY_ONLY'
 assert all(p['status']=='NOT_ESTIMABLE' and 'REFUSAL' in p['reason'] for p in s['strategies'][1:3])

def test_matched_rank_controls_and_common_risk(bundle):
 for s in bundle['snapshots'].values():
  p,q=s['strategies'][1:3]
  if not p.get('weights') or not q.get('weights'):continue
  assert p['universe']==q['universe'] and p['evaluation_date']==q['evaluation_date'] and p['constraints']==q['constraints']
  plain=np.array(p['covariance']['matrix']);w=np.array([r['weight'] for r in q['weights']])
  assert np.isclose(q['common_plain_risk_daily'],np.sqrt(w@plain@w),atol=1e-10)
  ew=s['controls'][0];assert len(set(round(r['weight'],10) for r in ew['weights']))==1

def test_selected_explanations_match_stored_top10(bundle):
 s=bundle['snapshots'][bundle['default_date']];held={r['symbol'] for r in s['strategies'][0]['weights'] if r['weight']>1e-7}
 assert len(held)==10
 assert {r['symbol'] for r in s['rank_rows'] if r['selection_reason'].startswith('Selected by S1')}==held

def test_ramax_separate_family_date_and_controls(bundle):
 s=bundle['snapshots'][bundle['default_date']];x=s['strategies'][3]
 assert x['evaluation_date']<s['date'] and x['comparison_family']!=s['strategies'][0]['comparison_family']
 assert s['legacy_x']['comparable_to_rank_performance'] is False
 assert x['covariance']['status']=='NOT_ESTIMABLE'
 assert {'X_NO_HMM','X_NO_MVO','X_EW'}.issubset({p['id'] for p in s['legacy_x']['controls']})

def test_returns_and_sharpe_never_fabricated(bundle):
 for s in bundle['snapshots'].values():
  for p in s['strategies']:
   for metric in p['performance'].values():assert metric['status']=='NOT_ESTIMABLE' and metric['value'] is None
 assert bundle['evidence']['rama_x']['volume_v1']['paired_delta_IC']<0

def test_no_synthetic_or_current_forecasts_in_public_payload(bundle):
 assert bundle['boundaries']['genuine_predictions']==bundle['boundaries']['genuine_outcomes']==0
 assert max(bundle['dates'])<'2024-01-01'
 assert all(p.get('data_class')!='SYNTHETIC_QA' for s in bundle['snapshots'].values() for p in s['strategies'])

def test_get_api_honest_strict_and_date_refusal(client):
 r=client.get('/api/v1/research/strategies');assert r.status_code==200 and r.json()['snapshot']['date']=='2023-11-01'
 strict=client.get('/api/v1/research/strategies?strict=true').json();assert strict['snapshot']['status']=='NOT_ESTIMABLE' and strict['snapshot']['strategies']==[]
 assert client.get('/api/v1/research/strategies?date=2026-10-30').status_code==422
 assert client.get('/api/v1/research/strategies?date=not-a-date').status_code==422

@pytest.mark.parametrize('method',['post','put','patch','delete'])
def test_api_mutation_methods_denied(client,method):
 for path in ['/api/v1/research/strategies','/api/v1/orders','/api/v2/account','/api/v1/health']:
  assert client.request(method.upper(),path,json={}).status_code==405

def test_api_constructs_no_account_or_provider(client):
 health=client.get('/api/v1/health').json();assert health['credentials_loaded'] is False and health['broker'] is False and health['scheduler'] is False
 assert not hasattr(client.app.state,'engine')
 assert all(not({'POST','PUT','PATCH','DELETE'}&set(getattr(r,'methods',[]))) for r in client.app.routes)

def test_missing_or_changed_source_fails_closed(tmp_path):
 p=tmp_path/'input.json';p.write_text('{}');store=Artifacts({'input.json':digest(p)},root=tmp_path)
 assert store.json('input.json')=={}
 p.write_text('{"changed":true}')
 with pytest.raises(ValueError,match='HASH_CHANGED'):store.checked('input.json')
 p.unlink()
 with pytest.raises(ValueError,match='HASH_CHANGED'):store.checked('input.json')

def test_tampered_or_unavailable_api_payload_is_503(tmp_path,monkeypatch):
 def changed(self):raise ValueError('INPUT_CHANGED')
 monkeypatch.setattr(EvidenceReader,'read',changed)
 with TestClient(create_app(directory=tmp_path)) as c:
  r=c.get('/api/v1/research/strategies');assert r.status_code==503 and r.json()['detail']['status']=='NOT_ESTIMABLE'

def test_no_fit_is_needed_for_replay(demo,monkeypatch):
 from hmmlearn.hmm import GaussianHMM
 from sklearn.linear_model import Ridge
 def nofit(*args,**kwargs):raise AssertionError('NO_FIT_ALLOWED')
 monkeypatch.setattr(GaussianHMM,'fit',nofit);monkeypatch.setattr(Ridge,'fit',nofit)
 assert len(demo.snapshot('2023-11-01')['strategies'])==4

def test_protected_runtime_and_candidate_preservation():
 base=json.loads((OUT/'preservation_baseline.json').read_text())
 for f,h in base['sha256'].items():
  if f.startswith('paper_trading/runtime/') or f in ['outputs/b4_9_1/v1/active_registry.json','outputs/b4_3/v2/models/ridge_2023.json']:assert digest(ROOT/f)==h
 from research.safety_control_capture import binding
 from research.prospective_b45.ledger import sha
 p=json.loads((binding.OUT/'candidate_protocol_revision9.json').read_text());binding.validate(p,sha(p))
 ledger=ROOT/'paper_trading/runtime/prospective-b45.sqlite3'
 with sqlite3.connect(ledger.as_uri()+'?mode=ro&immutable=1',uri=True) as c:
  assert c.execute('SELECT count(*) FROM events').fetchone()[0]==47
  assert c.execute('SELECT record_hash FROM events ORDER BY seq DESC LIMIT 1').fetchone()[0]==base['ledger']['head']
