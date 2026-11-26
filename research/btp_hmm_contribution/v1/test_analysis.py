"""Numerical/pairing/provenance checks; no HMM/Ridge/portfolio target generation."""
import copy,json
from types import SimpleNamespace
import numpy as np
import pytest
from research.btp_hmm_contribution.v1.analyze import *

@pytest.fixture(scope='module')
def source():return Source()
@pytest.fixture(scope='module')
def result():return read(OUT/'analysis_payload.json')
def snapshot(source):return copy.deepcopy(source.bundle['snapshots']['2023-11-01'])

def test_all33_pairs_and_separate_qualification_scopes(result):
 s=result['summary'];assert s['archived_dates']==s['valid_archived_computational_pairs']==33
 assert s['strict_historical_PIT_qualified_pairs']==s['fixed_reference_pure_covariance_term_pairs']==0
 assert len(result['per_date'])==33 and s['invalid_pairs']==[]

@pytest.mark.parametrize('edit,reason',[
 (lambda s:s['strategies'][2].update(evaluation_date='2023-11-02'),'DECISION_DATE'),
 (lambda s:s['strategies'][2]['universe'].reverse(),'UNIVERSE_OR_ORDER'),
 (lambda s:s['strategies'][2]['weights'].reverse(),'WEIGHT_STOCK_ORDER'),
 (lambda s:s['strategies'][2]['constraints'].update(l2=.03),'CONSTRAINT_OR_REGULARIZATION'),
 (lambda s:s['strategies'][2].update(information_through='2023-11-01'),'INFORMATION_CUTOFF'),
 (lambda s:s['strategies'][2].update(cash_weight=.2),'CONSERVATION_OR_CASH'),
 (lambda s:s['rank_rows'][0].update(calibrated_daily_active_mean=.01),'MEAN_VECTOR'),
 (lambda s:s['strategies'][2].update(expected_daily_active_return=.01),'EXPECTED_MEAN')])
def test_strict_pairing_rejects_inconsistent_saved_inputs(source,edit,reason):
 s=snapshot(source);edit(s)
 with pytest.raises(ValueError,match=reason):audit_pair(source,'2023-11-01',s)

def test_wrong_covariance_and_missing_covariance_fail(source):
 s=snapshot(source);s['strategies'][2]['covariance']['matrix']=s['strategies'][1]['covariance']['matrix']
 with pytest.raises(ValueError,match='WRONG_HMM'):audit_pair(source,'2023-11-01',s)
 s=snapshot(source);s['strategies'][2]['covariance'].pop('matrix')
 with pytest.raises(KeyError):audit_pair(source,'2023-11-01',s)

@pytest.mark.parametrize('matrix',[[[1,2],[0,1]],[[1,2],[2,1]],[[1]],[[float('nan'),0],[0,1]]])
def test_malformed_covariance_rejected(matrix):
 with pytest.raises(ValueError):covariance(matrix,2)

def test_negative_and_nonconserved_weights_reject(source):
 s=snapshot(source);s['strategies'][2]['weights'][0]['weight']=-.1
 with pytest.raises(ValueError,match='INVALID_WEIGHTS'):audit_pair(source,'2023-11-01',s)

def test_probability_normalization_and_no_smoothing(source):
 with pytest.raises(ValueError):entropy([.4,.4])
 assert entropy([1.,0.])==0
 s=snapshot(source);s['hmm']['filtered']=[.5,.5]
 with pytest.raises(ValueError,match='PROBABILITY_MISMATCH'):audit_pair(source,'2023-11-01',s)

def test_future_calibration_label_rejects(source):
 clone=SimpleNamespace(**source.__dict__);clone.splits=source.splits.copy();clone.splits.loc[clone.splits.fold.eq(2023),'calibration_label_last']='2023-11-01'
 with pytest.raises(ValueError,match='FUTURE_TRAINING'):audit_pair(clone,'2023-11-01',snapshot(source))

def test_common_risk_recalculation_is_not_own_model_subtraction(source,result):
 s=snapshot(source);p,q=s['strategies'][1:3];w=np.array([r['weight'] for r in p['weights']]);v=np.array([r['weight'] for r in q['weights']]);C=np.array(p['covariance']['matrix']);H=np.array(q['covariance']['matrix'])
 row=next(r for r in result['per_date'] if r['date']=='2023-11-01')
 assert abs(row['plain_risk_delta_bp']-10000*(np.sqrt(v@C@v)-np.sqrt(w@C@w)))<1e-10
 assert abs(row['hmm_risk_delta_bp']-10000*(np.sqrt(v@H@v)-np.sqrt(w@H@w)))<1e-10
 assert not np.isclose(row['plain_risk_delta_bp'],10000*(q['risk_daily']-p['risk_daily']))

def test_stock_alignment_l1_costs_and_concentration(result):
 for row in result['per_date']:
  stocks=[r for r in result['stock_differences'] if r['date']==row['date']]
  l1=sum(abs(r['weight_s3']-r['weight_s2']) for r in stocks)
  assert abs(l1-row['l1_weight_distance'])<1e-12 and abs(row['half_l1_hypothetical_one_way']-.5*l1)<1e-12
  assert abs(sum(r['delta_percentage_points'] for r in stocks))<1e-7
  for bps in [10,25,50]:assert abs(row[f'illustrative_cost_{bps}bps_capital_bp']-l1*bps)<1e-12
  assert abs(row['hhi2']*row['effective_holdings2']-1)<1e-12

def test_covariance_changes_reference_anchor_and_objective_scope(result):
 assert all(r['anchor_l1_distance']>1e-3 and not r['anchor_is_shared'] for r in result['per_date'])
 for r in result['per_date']:
  assert r['common_plain_objective2']>=r['common_plain_objective3']-1e-8
  assert r['common_hmm_objective3']>=r['common_hmm_objective2']-1e-8

def test_control_budget_caps_and_regularization_match_source_on_all_dates(source):
 for s in source.bundle['snapshots'].values():
  reference=s['strategies'][1]
  for control in s['controls']:
   assert control['constraints']==reference['constraints'] and abs(control['cash_weight']-.1)<1e-8
   assert abs(sum(r['weight'] for r in control['weights'])-.9)<1e-8

def test_invalid_date_is_reported_not_silently_dropped(source):
 clone=SimpleNamespace(**source.__dict__);clone.bundle=copy.deepcopy(source.bundle)
 clone.bundle['snapshots']['2023-11-01']['strategies'][2].pop('weights')
 r=calculate(clone)
 assert len(r['per_date'])==33 and r['summary']['valid_archived_computational_pairs']==32
 assert r['summary']['invalid_pairs'][0]['date']=='2023-11-01'

def test_unavailable_benefits_and_no_promotion_claim(result):
 s=result['summary'];assert s['independent_risk']['status']=='NOT_ESTIMABLE'
 assert s['independent_realized_risk_reduction']=='NOT_ESTIMABLE' and s['proven_predictive_or_trading_improvement']=='NOT_ESTABLISHED'
 assert all(not t['passes'] and t['holm_p']>.05 for t in s['prior_HMM_tests'])
 assert all(r['strict_historical_PIT_qualified'] is False for r in result['per_date'])

def test_analysis_needs_no_model_fit_or_new_target(source,monkeypatch):
 from hmmlearn.hmm import GaussianHMM
 from sklearn.linear_model import Ridge
 import research.nse_mvo_stability.optimizer as optimizer
 def forbidden(*a,**k):raise AssertionError('MODEL_OR_PORTFOLIO_TARGET_GENERATION_FORBIDDEN')
 monkeypatch.setattr(GaussianHMM,'fit',forbidden);monkeypatch.setattr(Ridge,'fit',forbidden);monkeypatch.setattr(optimizer,'allocate',forbidden)
 assert audit_pair(source,'2023-11-01',snapshot(source))[0]['status']=='VALID_ARCHIVED_COMPUTATIONAL_PAIR'

def test_deterministic_numerical_rerun(source,result):
 assert outputs(calculate(source))==outputs(result)

def test_chart_scope_and_actual_source_labels():
 m=read(OUT/'chart_manifest.json')
 assert m['source_sha256']==digest(OUT/'analysis_payload.json')
 assert len(m['figures'])==10
 for r in m['figures']:
  assert digest(ROOT/r['file'])==r['sha256'] and '33/33' in r['caption']
  assert '2021-01-01 to 2023-11-01' in r['caption'] and 'Historical exploratory' in r['caption']

def test_protected_demo_sources_and_genuine_ledger_unchanged():
 from research.btp_strategy_demo.v1.finalize import preservation
 d=preservation();assert d['ledger']['events']==47 and d['recorder']=='OFF_PAUSED' and d['operational_bytes_changed']==0
