"""Synthetic adversarial tests; never masquerade as historical evidence."""
import json
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest
from research.b4.pilot import features,calibrate,block_ci
from research.b4.audit import candles,require_execution
from research.nse_alpha_repair.filtering import forward_filter,SessionClock
from research.b4.validation import holm,hac

def returns():
    rng=np.random.default_rng(8);dates=pd.bdate_range('2017-01-02',periods=800)
    return pd.DataFrame(rng.normal(0,.01,(800,40)),index=dates)

def test_future_mutation_cannot_change_earlier_features_or_calibration():
    r=returns();end=r.index[600];x,s=features(r);modified=r.copy();modified.loc[modified.index>end]=.9
    xx,ss=features(modified)
    pd.testing.assert_frame_equal(x.loc[:end],xx.loc[:end])
    for name in s:
        pd.testing.assert_frame_equal(s[name].loc[:end],ss[name].loc[:end])
        assert calibrate(s[name],r,end)==calibrate(ss[name],modified,end)

def test_two_session_label_boundary_is_purged():
    r=returns();_,s=features(r);end=r.index[600];altered=r.copy();altered.iloc[601:]=100
    assert calibrate(s['reversal3'],r,end)==calibrate(s['reversal3'],altered,end)

def test_missing_features_remain_missing_no_forward_fill():
    r=returns();r.iloc[400:430]=np.nan;x,s=features(r)
    assert x.iloc[410].isna().all() and s['reversal3'].iloc[410].isna().all()

def test_small_sample_calibration_rejected():
    r=returns().iloc[:20];_,s=features(r)
    with pytest.raises(ValueError):calibrate(s['reversal3'],r,r.index[-1])

def test_covariance_and_allocator_are_reused_not_reimplemented():
    from research.nse_direct_a35.numerics import estimate
    from research.nse_mvo_stability.optimizer import allocate,Constraints
    h=returns().iloc[:200,:12].to_numpy();cov,_=estimate(h,'ledoit_wolf')
    w,d=allocate(np.zeros(12),cov,np.ones(12)*.001,np.zeros(12),np.ones(12,dtype=bool),Constraints(min_exposure=.9,max_exposure=.9),method='shrinkage_mvo')
    assert np.all(w>=0) and max(w)<=.1000001 and abs(sum(w)+d['cash']-1)<1e-7
    with pytest.raises(ValueError):allocate(np.zeros(12),-cov,np.ones(12),w,np.ones(12,dtype=bool),method='shrinkage_mvo')

def model():
    return SimpleNamespace(startprob_=np.array([.4,.6]),transmat_=np.array([[.9,.1],[.2,.8]]),means_=np.array([[-1.],[1.]]),covars_=np.array([[[1.]],[[1.]]]))

def test_forward_filter_is_causal_and_permutation_is_only_label_order():
    r=returns().iloc[:40,:1];clock=SessionClock(r.index,'SYNTHETIC_FIXTURE')
    p=forward_filter(model(),None,r,clock);r.iloc[20:]=10
    q=forward_filter(model(),None,r,clock)
    pd.testing.assert_frame_equal(p.iloc[:20],q.iloc[:20])
    z=forward_filter(model(),None,r,clock,state_order=[1,0])
    np.testing.assert_allclose(q.filtered_0,z.filtered_1)
    np.testing.assert_allclose(q.filtered_0+q.filtered_1,1)

def candle_fixture():return {'status':'success','data':{'candles':[['2023-01-16T09:15:00+05:30',10,12,9,11,100,0]]}}

def test_daily_timestamp_is_session_label_not_availability_proof():
    f=candles(candle_fixture());assert f.date.iloc[0]==pd.Timestamp('2023-01-16')
    assert 'availability_verified' not in f

@pytest.mark.parametrize('kind',['duplicate','negative','bad_envelope','missing','wrong_schema'])
def test_bad_provider_bars_rejected(kind):
    p=candle_fixture()
    if kind=='duplicate':p['data']['candles']*=2
    elif kind=='negative':p['data']['candles'][0][1]=-1
    elif kind=='bad_envelope':p['data']['candles'][0][2]=8
    elif kind=='missing':p['data']['candles']=[]
    else:p['data']['candles'][0].pop()
    with pytest.raises(ValueError):candles(p)

@pytest.mark.parametrize('capability',['FREE_SOURCE_EXPLORATORY_RETURN','VENDOR_QUALIFIED_EXPLORATORY_RETURN','VERIFIED_ANALYTICAL_RETURN',None])
def test_return_permissions_cannot_escalate_to_execution(capability):
    with pytest.raises(PermissionError):require_execution(dict(capability=capability,authentic_unadjusted_units=True,complete_actions=True,historical_identity_continuity=True,price_availability_supported=True))

def test_partial_actions_or_adjusted_units_cannot_qualify_fills():
    for field in ('authentic_unadjusted_units','complete_actions','historical_identity_continuity','price_availability_supported'):
        e=dict(capability='B4_EXPLICITLY_REVIEWED_EXECUTION_INPUT',authentic_unadjusted_units=True,complete_actions=True,historical_identity_continuity=True,price_availability_supported=True)
        e[field]=False
        with pytest.raises(PermissionError):require_execution(e)

def test_bootstrap_is_reproducible_and_short_samples_not_estimable():
    assert block_ci(np.arange(100)/100)==block_ci(np.arange(100)/100)
    assert block_ci([1,2])['low'] is None

def test_frozen_protocol_respects_budget_and_excludes_exposed_period():
    p=json.loads((Path(__file__).parents[1]/'protocol.json').read_text())
    assert len(p['return_candidates'])==12 and p['candidate_limit']==24
    assert p['end']=='2023-12-31' and p['minimum_training_rows']==126
    assert p['prospective'].startswith('INACTIVE')

def test_holm_is_monotone_and_rejects_invalid_family():
    np.testing.assert_allclose(holm([.01,.04,.03]),[.03,.06,.06])
    with pytest.raises(ValueError):holm([float('nan')])
    assert hac([1,2])['p_value'] is None

def test_fitted_parameters_ignore_future_mutations_and_repeat_seed():
    from research.b4.pilot import fit_regime
    r=returns();x,_=features(r);end=r.index[650]
    config={'hmm_minimum_training_rows':500,'hmm_iterations':300,'seed':42,'hmm_minimum_state_mass':1,'hmm_state_prior_rows':126}
    mu,v,p,diag=fit_regime(x,r,end,2,config)
    future=r.copy();future.iloc[651:]=.7;xx,_=features(future)
    mm,vv,pp,dd=fit_regime(xx,future,end,2,config)
    for field in ('means','transition','scaler_mean','scaler_scale','training_sequence_lengths'):
        np.testing.assert_allclose(diag[field],dd[field])
    np.testing.assert_allclose(mu[:651],mm[:651]);np.testing.assert_allclose(v[:651],vv[:651])
