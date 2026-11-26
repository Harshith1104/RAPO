"""Frozen parameter safety and causal/paired synthetic contracts; no fitting."""
import copy
from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest
from .core import (ROOT,OUT,S2,read,row_hash,frozen_model,regime_features,observation_admission,
                   causal_filter_if_qualified,conditioned_covariance,compare_pair,construct_s3_if_qualified)


def row():return read(OUT/'frozen_HMM_requirements.json')['row']


def test_exact_frozen_model_scaler_and_order_are_loaded_without_fit():
    r=row();m,s=frozen_model(r)
    assert m.means_.shape==(2,3)and m.covars_.shape==(2,3,3)
    np.testing.assert_array_equal(m.transmat_,r['transition']);np.testing.assert_array_equal(s.scale_,r['scaler_scale'])
    assert r['training_rows']==1312 and r['training_end']=='2022-12-31'and not r['uses_smoothing']
    assert sum(r['training_sequence_lengths'])==1312


@pytest.mark.parametrize('case',['transition','means','covariance','scaler','scale_nan','states','training','smoothing','order'])
def test_frozen_parameter_incompatibility(case):
    r=row()
    if case=='transition':r['transition'][0][0]=-1
    if case=='means':r['means'][0].append(1)
    if case=='covariance':r['covars'][0][0][0]=-1
    if case=='scaler':r['scaler_scale'][0]=0
    if case=='scale_nan':r['scaler_scale'][0]=np.nan
    if case=='states':r['states']=3
    if case=='training':r['training_end']='2026-11-01'
    if case=='smoothing':r['uses_smoothing']=True
    if case=='order':r['state_order']=[1,1]
    with pytest.raises((ValueError,TypeError)):frozen_model(r)


def source_frame(n=36,rows=50):
    rng=np.random.default_rng(42)
    return pd.DataFrame(rng.normal(0,.01,(rows,n)),index=pd.bdate_range(end='2026-10-30',periods=rows),columns=[f'SYNTHETIC{i}'for i in range(n)])


def continuity():return dict(admitted_full_clock=True,qualified_observation_path=True,conditional_history_state_weights_qualified=True,feature_basis_compatible=True)


@pytest.mark.parametrize('n,status',[(15,'BLOCKED'),(29,'BLOCKED'),(30,'QUALIFIED'),(36,'QUALIFIED')])
def test_exact30stock_requirement(n,status):
    f=source_frame(n);r=observation_admission(f,list(f.columns),'2026-10-30',continuity())
    assert r['status']==status


def test_frozen_features_exact_sample_statistics_and_20row_warmup():
    f=source_frame();x=regime_features(f);m=f.mean(axis=1)
    np.testing.assert_allclose(x.market_return,m)
    np.testing.assert_allclose(x.dispersion,f.std(axis=1))
    np.testing.assert_allclose(x.log_vol20.dropna(),np.log(m.rolling(20,min_periods=20).std()).dropna())
    assert x.log_vol20.iloc[:19].isna().all()
    f.iloc[-1,:7]=np.nan;x=regime_features(f)
    assert x.iloc[-1].isna().all()


@pytest.mark.parametrize('case',['order','future','duplicate','infinite','missing_continuity'])
def test_basis_chronology_and_unqualified_missing_history(case):
    f=source_frame();names=list(f.columns);c=continuity()
    if case=='order':names=names[::-1]
    if case=='future':f.index=f.index+pd.Timedelta(days=4)
    if case=='duplicate':f.index=[f.index[0]]*len(f)
    if case=='infinite':f.iloc[0,0]=np.inf
    if case=='missing_continuity':c['qualified_observation_path']=False
    try:r=observation_admission(f,names,'2026-10-30',c)
    except ValueError:return
    assert r['status']=='BLOCKED'


def synthetic_observations():
    from research.nse_alpha_repair.filtering import SessionClock
    r=row();index=pd.bdate_range('2026-10-01',periods=12)
    x=pd.DataFrame(np.tile(r['scaler_mean'],(12,1)),index=index,columns=['market_return','log_vol20','dispersion'])
    clock=SessionClock(pd.bdate_range('2026-09-30',periods=13),'SYNTHETIC_CLOCK')
    return r,x,clock


def test_forward_filter_is_causal_prefix_invariant_and_deterministic_no_fit(monkeypatch):
    from research.nse_alpha_repair.filtering import forward_filter
    def nofit(*a,**k):raise AssertionError('NO_FITTING')
    monkeypatch.setattr('hmmlearn.hmm.GaussianHMM.fit',nofit)
    r,x,clock=synthetic_observations();m,s=frozen_model(r)
    prefix=forward_filter(m,s,x.iloc[:6],clock)
    full=forward_filter(m,s,x,clock)
    np.testing.assert_array_equal(prefix[['filtered_0','filtered_1']],full.iloc[:6][['filtered_0','filtered_1']])
    np.testing.assert_array_equal(full[['filtered_0','filtered_1']],forward_filter(m,s,x,clock)[['filtered_0','filtered_1']])
    np.testing.assert_allclose(full[['filtered_0','filtered_1']].sum(axis=1),1)


def test_known_missing_emission_propagates_transition_does_not_reset():
    from research.nse_alpha_repair.filtering import forward_filter
    r,x,clock=synthetic_observations();m,s=frozen_model(r);x.iloc[3]=np.nan
    filtered=forward_filter(m,s,x,clock)
    expected=filtered.iloc[2][['filtered_0','filtered_1']].to_numpy(float)@m.transmat_
    np.testing.assert_allclose(filtered.iloc[3][['filtered_0','filtered_1']].to_numpy(float),expected)
    assert filtered.iloc[3].emission_policy=='transition_only'


def test_partial_emission_is_gaussian_marginal_not_smoothing():
    from research.nse_alpha_repair.filtering import forward_filter
    r,x,clock=synthetic_observations();m,s=frozen_model(r);x.iloc[3,1]=np.nan
    result=forward_filter(m,s,x,clock)
    assert result.iloc[3].observed_features==2 and result.iloc[3].emission_policy=='gaussian_marginal'


@pytest.mark.parametrize('case',['model_hash','feature_order','terminal_time','future_observation'])
def test_terminal_binding_and_inference_inputs(case):
    r,x,clock=synthetic_observations();h=row_hash(r);terminal='2026-09-30'
    if case=='model_hash':h='DIFFERENT_MODEL'
    if case=='feature_order':x=x[x.columns[::-1]]
    if case=='terminal_time':terminal='2026-10-20'
    if case=='future_observation':x.index=x.index+pd.Timedelta(days=40)
    with pytest.raises(ValueError):causal_filter_if_qualified(r,dict(status='QUALIFIED'),x,clock,[.5,.5],terminal,h)


def test_real_blocked_inputs_never_filter_estimate_or_optimize(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('REAL_UNQUALIFIED_HMM_COMPUTATION')
    monkeypatch.setattr('research.nse_alpha_repair.filtering.forward_filter',forbidden)
    monkeypatch.setattr('research.rama_rank.risk.conditional',forbidden)
    monkeypatch.setattr('research.nse_mvo_stability.optimizer.allocate',forbidden)
    admission=read(OUT/'observation_admission.json')
    r=construct_s3_if_qualified(row(),admission,read(S2/'CURRENT_S2_CALCULATION.json'),None,None,None,None,None,None)
    assert r['status']=='BLOCKED'and r['probabilities']is r['weights']is r['covariance']is None
    assert r['filter_calls']==r['optimizer_calls']==0


@pytest.mark.parametrize('case',['state_mass','effective_support','row_alignment','nonfinite'])
def test_conditioned_covariance_state_and_alignment_safety(case):
    f=source_frame(15,150);p=pd.DataFrame(.5,index=f.index,columns=['filtered_0','filtered_1'])
    if case=='state_mass':p.iloc[:,0]=.1;p.iloc[:,1]=.9
    if case=='effective_support':p.iloc[:,0]=0;p.iloc[:45,0]=1;p.iloc[:,1]=1-p.iloc[:,0]
    if case=='row_alignment':p.index=p.index+pd.Timedelta(days=1)
    if case=='nonfinite':f.iloc[0,0]=np.nan
    with pytest.raises(ValueError):conditioned_covariance(f,p,[.5,.5],np.eye(15)*.0001)


def test_conditional_covariance_PSD_and_both_common_risk_comparisons():
    f=source_frame(15,150);p=pd.DataFrame(.5,index=f.index,columns=['filtered_0','filtered_1']);C2=np.eye(15)*.0001
    C3,support=conditioned_covariance(f,p,[.5,.5],C2)
    assert np.linalg.eigvalsh(C3).min()>0 and support['state_mass']==[75.,75.]
    w2=np.full(15,.06);w3=w2.copy();w3[0]+=.01;w3[1]-=.01
    comparison=compare_pair(w2,w3,np.zeros(15),C2,C3)
    assert np.isclose(comparison['plain_risk_S3'],np.sqrt(w3@C2@w3))
    assert np.isclose(comparison['HMM_risk_S2'],np.sqrt(w2@C3@w2))
    assert np.isclose(comparison['L1'],.02)and np.isclose(comparison['one_way'],.01)


def test_S3_feasibility_synthetic_only_same_S2mu_and_constraints(monkeypatch):
    import research.rama_live_hmm_qualification.v1.core as module
    from research.nse_alpha_repair.filtering import SessionClock
    f=source_frame(15,150);p=pd.DataFrame(.5,index=f.index,columns=['filtered_0','filtered_1'])
    fake=dict(filtered=p,probabilities=[.5,.5],next_probabilities=[.5,.5])
    monkeypatch.setattr(module,'causal_filter_if_qualified',lambda *a,**k:fake)
    s2=dict(status='SHADOW_READY',weights={s:.06 for s in f.columns},mu=[0.]*15,covariance=(np.eye(15)*.0001).tolist())
    result=construct_s3_if_qualified(row(),dict(status='QUALIFIED'),s2,None,None,None,None,None,f)
    w=np.array(list(result['weights'].values()))
    assert result['status']=='SHADOW_READY'and min(w)>=0 and max(w)<=.10000001 and abs(w.sum()-.9)<1e-7
    assert result['orders']==0 and result['covariance_derived_anchor_changes']and not result['covariance_only_isolation']


def test_saved_current_S2_preserved_and_no_S3_result_file():
    p=read(OUT/'qualification_payload.json');s2=read(S2/'CURRENT_S2_CALCULATION.json')
    assert p['s2']['weights']==s2['weights']and p['s2']['mu']==s2['mu']
    assert p['hmm']['current_qualified_names']==15 and p['hmm']['required_cross_section']==30
    assert p['comparison']['L1']is None and p['comparison']['HMM_risk_S2']is None
    assert p['s3']['weights']is None and not(OUT/'CURRENT_S3_PORTFOLIO.csv').exists()
