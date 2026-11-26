"""Current-input refusal plus synthetic numerical checks; no real model fitting."""
import copy,json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from research.rama_live_markowitz_qualification.v1.audit import (OUT,ROOT,read,calibration_admission,
    covariance_admission,validate_matrix,compute_if_qualified)

def test_saved_rank_reused_exactly_without_mutating_or_rerunning():
    p=read(OUT/'qualification_payload.json');original=read(ROOT/'outputs/rama_live_cutoff_extension/v1/current_ridge_result.json')
    assert p['rank']['scores']==original['scores'] and p['rank']['model_hash']==original['model_hash']
    assert p['rank']['cutoff']==original['cutoff'] and not p['rank']['rerun']
    assert p['baseline']['weights']==read(ROOT/'outputs/rama_live_cutoff_extension/v1/top10_shadow_target.json')['weights']

def test_calibration_exists_and_has_no_inference_time_future_dependency():
    p=read(OUT/'qualification_payload.json');c=p['calibration']
    assert c['candidate']['calibration_dates']==162 and c['candidate']['calibration_end']=='2022-12-30'
    assert c['frozen_candidate_exists'] and not c['application_requires_new_fit'] and not c['application_requires_current_future_labels']
    assert not c['time_expiry_inferred_from_2023'] and c['current_mu'] is None
    assert c['status']=='BLOCKED_CURRENT_CALIBRATION_COMPATIBILITY_UNREVIEWED'

@pytest.mark.parametrize('patch',[{'model':'xgb'},{'horizon':1},{'units':'annual_return'}, {'slope_20':float('nan')},{'calibration_end':'2027-01-01'}])
def test_incompatible_calibration_refused(patch):
    p=read(OUT/'qualification_payload.json');row=p['calibration']['candidate']|patch
    with pytest.raises(ValueError):calibration_admission(row,p['rank'],'fixture')

def test_current_history_gate_uses600_not_rank126_threshold():
    p=read(OUT/'qualification_payload.json');risk=p['covariance']
    assert set(risk['per_stock_valid_returns'].values())=={189,191}
    assert risk['synchronous_rows']==168 and risk['risk_eligible_stocks']==0
    assert risk['matrix'] is risk['condition_number'] is risk['min_eigenvalue'] is None

@pytest.mark.parametrize('case',['short','order','future','nonfinite','chronology'])
def test_risk_history_refusals_and_alignment(case):
    names=[f'SYNTHETIC{i}' for i in range(15)];frame=pd.DataFrame(.001,index=pd.bdate_range('2023-01-01',periods=650),columns=names)
    cutoff=str(frame.index[-1].date())
    if case=='short':frame=frame.tail(190)
    if case=='order':names=names[::-1]
    if case=='future':cutoff=str(frame.index[-2].date())
    if case=='nonfinite':frame.iloc[0,0]=np.inf
    if case=='chronology':frame=frame.iloc[::-1]
    if case=='short':assert covariance_admission(frame,names,cutoff,'2023-01-01')['status'].startswith('BLOCKED')
    else:
        with pytest.raises(ValueError):covariance_admission(frame,names,cutoff,'2023-01-01')

def test_numeric_risk_threshold_can_pass_on_synthetic_history_only():
    names=[f'SYNTHETIC{i}' for i in range(15)];frame=pd.DataFrame(.001,index=pd.bdate_range('2023-01-01',periods=650),columns=names)
    result=covariance_admission(frame,names,str(frame.index[-1].date()),'2023-01-01')
    assert result['status']=='QUALIFIED' and result['synchronous_rows']==650
    # This count check estimates no covariance and is not source admission.
    assert result['matrix'] is None

@pytest.mark.parametrize('case',['order','asymmetric','negative','nan','shape'])
def test_covariance_safety(case):
    names=['SYNTHETIC_A','SYNTHETIC_B'];c=np.eye(2)*.0001;order=names
    if case=='order':order=names[::-1]
    if case=='asymmetric':c[0,1]=.01
    if case=='negative':c[0,0]=-.01
    if case=='nan':c[0,0]=np.nan
    if case=='shape':c=np.eye(3)
    with pytest.raises(ValueError):validate_matrix(c,order,names)

def test_conditioning_floor_is_existing_numeric_rule():
    r=validate_matrix(np.diag([0.,.0001]),['A','B'],['A','B'])
    assert r['required_diagonal_floor']>0 and np.isfinite(r['condition_number'])

def test_real_inputs_never_call_optimizer_mean_map_or_estimator(monkeypatch):
    def prohibited(*a,**k):raise AssertionError('UNQUALIFIED_REAL_COMPUTATION')
    monkeypatch.setattr('research.nse_mvo_stability.optimizer.allocate',prohibited)
    monkeypatch.setattr('research.nse_direct_a35.numerics.estimate',prohibited)
    monkeypatch.setattr('research.rama_rank.core.daily_mu',prohibited)
    p=read(OUT/'qualification_payload.json');r=compute_if_qualified(p['rank'],p['calibration'],p['covariance'],np.zeros(15))
    assert r['status']=='BLOCKED' and r['weights'] is None and r['illustrative_costs'] is None

def synthetic_inputs():
    names=[f'SYNTHETIC{i}' for i in range(15)]
    rank=dict(status='SHADOW_READY',current_signal_computed=True,eligible_symbols=names,model_hash='SYNTHETIC',cutoff='2026-10-30')
    cal=dict(status='QUALIFIED',current_mu=[0.]*15,units='daily_decimal_active_price_return',horizon_input=20,horizon_output=1,current_rank_model_hash='SYNTHETIC')
    cov=dict(status='QUALIFIED',symbols=names,matrix=(np.eye(15)*.0001).tolist(),units='daily_decimal_return_squared',cutoff='2026-10-30')
    return rank,cal,cov

def test_existing_optimizer_feasibility_synthetic_only_no_fitting(monkeypatch):
    def prohibited(*a,**k):raise AssertionError('NO_FITTING')
    monkeypatch.setattr('sklearn.covariance.LedoitWolf.fit',prohibited)
    rank,cal,cov=synthetic_inputs();r=compute_if_qualified(rank,cal,cov,np.zeros(15))
    assert r['status']=='SHADOW_READY' and abs(sum(r['weights'].values())-.9)<1e-7
    assert min(r['weights'].values())>=0 and max(r['weights'].values())<=.1000001 and abs(r['cash']-.1)<1e-7
    assert r==compute_if_qualified(rank,cal,cov,np.zeros(15))

@pytest.mark.parametrize('case',['mean_units','model','risk_units','cutoff'])
def test_optimizer_guarded_units_and_compatibility(case):
    rank,cal,cov=synthetic_inputs()
    if case=='mean_units':cal['units']='annual_return'
    if case=='model':cal['current_rank_model_hash']='OTHER'
    if case=='risk_units':cov['units']='monthly_variance'
    if case=='cutoff':cov['cutoff']='2023-11-01'
    with pytest.raises(ValueError):compute_if_qualified(rank,cal,cov,np.zeros(15))

def test_s3_comparison_retains_common_pairing_requirements_and_unavailable_values():
    p=read(OUT/'qualification_payload.json')
    assert p['s3']['probabilities'] is p['s3']['covariance'] is p['s3']['weights'] is None
    assert p['s3']['minimum_regime_cross_section']==30
    assert p['comparison']['L1'] is p['comparison']['common_HMM_risk_difference'] is None
    assert p['s3']['independent_HMM_benefit']=='NOT_ESTABLISHED'
    assert not (OUT/'CURRENT_S2_PORTFOLIO.csv').exists()
