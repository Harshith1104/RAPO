"""Synthetic adversarial fixtures: never fabricated historical evidence."""
import json
import numpy as np
import pandas as pd
import pytest
from fastapi import HTTPException
from research.rama_rank.core import inputs,labels,training_mask,mixture,calibrate,daily_mu,require_execution,build_model
from research.rama_rank.risk import conditional,qlike
from research.nse_mvo_stability.optimizer import allocate,Constraints,target_turnover,capped_proportional
from research.nse_data_recovery.controls import digest
from paper_trading.rama_rank_api import evidence,ALLOWED

def returns(n=250,assets=20):
    rng=np.random.default_rng(3)
    return pd.DataFrame(rng.normal(.0001,.01,(n,assets)),index=pd.bdate_range('2020-01-01',periods=n),columns=[f'S{i:02}' for i in range(assets)])

def test_exact_twenty_session_product_and_endpoint():
    r=returns();e=pd.DataFrame(True,index=r.index,columns=r.columns);y,z,end=labels(r,e)
    assert y.iloc[10,0]==pytest.approx(np.prod(1+r.iloc[10:30,0])-1)
    assert end.iloc[10]==r.index[29] and y.iloc[-19:].isna().all().all()
    assert z.iloc[10].equals(y.iloc[10].rank(pct=True))

def test_tied_percentiles_and_missing_crosssection():
    r=returns();r.iloc[:]=.01;e=r.notna();y,z,_=labels(r,e)
    assert z.iloc[1,0]==pytest.approx(10.5/20)
    r.iloc[25,:8]=np.nan;y,z,_=labels(r,e)
    assert y.iloc[10].isna().all()

@pytest.mark.parametrize('gap',[0,5,19])
def test_missing_action_or_identity_interval_cannot_be_bridged(gap):
    r=returns();r.iloc[30+gap,0]=np.nan
    y,_,_=labels(r,pd.DataFrame(True,index=r.index,columns=r.columns))
    assert pd.isna(y.iloc[30,0])

def test_feature_prefix_invariant_to_all_future_returns():
    r=returns();a,e=inputs(r);changed=r.copy();changed.iloc[180:]=.2;b,f=inputs(changed)
    for name in a:pd.testing.assert_frame_equal(a[name].iloc[:181],b[name].iloc[:181])
    pd.testing.assert_frame_equal(e.iloc[:181],f.iloc[:181])

def test_decision_bar_not_available_and_history_minimum():
    r=returns();a,e=inputs(r);assert not e.iloc[:126].any().any()
    r.iloc[175,0]=.22;b,_=inputs(r)
    assert a['ret1'].iloc[175,0]==b['ret1'].iloc[175,0]
    assert a['ret1'].iloc[176,0]!=b['ret1'].iloc[176,0]

def test_label_membership_does_not_change_prediction_universe():
    r=returns();a,e=inputs(r);r.iloc[185,0]=np.nan;b,f=inputs(r)
    pd.testing.assert_series_equal(e.iloc[180],f.iloc[180])
    for name in a:pd.testing.assert_series_equal(a[name].iloc[180],b[name].iloc[180])

def test_overlap_purge_uses_label_endpoint():
    r=returns();_,_,end=labels(r,r.notna());mask=training_mask(r.index,end,r.index[180])
    assert mask[:161].all() and not mask[161:].any()

def test_exposed_period_loader_rejected():
    from research.nse_direct_a35.data import FreeSourceStore
    from research.nse_direct_a35 import CAPABILITY
    with pytest.raises(ValueError):FreeSourceStore().load_returns(capability=CAPABILITY,as_of='2024-01-01')

@pytest.mark.parametrize('capability',['VERIFIED_ANALYTICAL_RETURN','EXECUTABLE_PRICE','FREE_SOURCE_EXPLORATORY_RETURN'])
def test_no_execution_capability_escalation(capability):
    with pytest.raises(PermissionError):require_execution(capability)

def test_rank_scores_cannot_enter_daily_mu_without_calibration():
    with pytest.raises(ValueError):daily_mu([.8,.2],{})
    with pytest.raises(ValueError):calibrate([1]*100,[.1]*100)
    c=calibrate(np.linspace(-.5,.5,1400),np.linspace(-.02,.02,1400))
    assert np.max(abs(daily_mu([-.5,.5],c)))<.002

def test_training_only_imputation_and_deterministic_xgb():
    rng=np.random.default_rng(1);x=rng.normal(size=(200,4));x[0,0]=np.nan;y=rng.uniform(size=200)
    ridge=build_model('ridge',10);ridge.fit(x,y);mean=ridge[1].mean_.copy();ridge.predict(x*100)
    np.testing.assert_array_equal(mean,ridge[1].mean_)
    common=dict(n_jobs=1,random_state=42,objective='reg:squarederror',tree_method='hist')
    a=build_model('xgb',dict(n_estimators=10,max_depth=2),common);b=build_model('xgb',dict(n_estimators=10,max_depth=2),common)
    a.fit(x,y);b.fit(x,y);np.testing.assert_array_equal(a.predict(x),b.predict(x))
    assert a.get_xgb_params()['objective']=='reg:squarederror'

def test_mixture_includes_between_state_mean_dispersion():
    c=mixture([.5,.5],[[-1,0],[1,0]],[np.eye(2),np.eye(2)])
    np.testing.assert_allclose(c,np.diag([2,1]))

@pytest.mark.parametrize('p',[[.3,.3],[-.1,1.1],[np.nan,.5]])
def test_invalid_probabilities_rejected(p):
    with pytest.raises(ValueError):mixture(p,[[0,0],[0,0]],[np.eye(2),np.eye(2)])

def test_conditional_covariance_support_and_psd():
    r=returns();h=r.to_numpy();means,cs,m=conditional(h,np.full((250,2),.5),np.eye(20)*.001)
    assert len(m)==2 and np.linalg.eigvalsh(mixture([.2,.8],means,cs)).min()>0
    with pytest.raises(ValueError):conditional(h[:100],np.full((100,2),.5),np.eye(20))
    with pytest.raises(ValueError):conditional(h,np.tile([.01,.99],(250,1)),np.eye(20))

def test_qlike_rejects_invalid_realization_and_covariance():
    assert np.isfinite(qlike(np.eye(2),np.ones(2)))
    with pytest.raises(ValueError):qlike(np.eye(2),np.array([np.nan,0]))
    with pytest.raises(ValueError):qlike(np.diag([-1,1]),np.ones(2))

def test_target_cash_cap_and_turnover_not_trade_accounting():
    w=capped_proportional(np.r_[np.ones(10),np.zeros(10)],.9,.1)
    assert np.isclose(w.sum(),.9) and w.max()<=.1 and np.count_nonzero(w)==10
    assert target_turnover(w,np.zeros(20))==pytest.approx(.9)
    weights,d=allocate(np.zeros(20),np.eye(20)*.0001,np.ones(20)*.001,w,np.ones(20,bool),Constraints(min_exposure=.9,max_exposure=.9,max_turnover=.2),method='regularized_mvo')
    assert d['cash']==pytest.approx(.1) and target_turnover(weights,w)<=.2+1e-7

def test_infeasible_and_unit_mismatch():
    args=(np.zeros(5),np.eye(5),np.zeros(5),np.zeros(5),np.ones(5,bool))
    with pytest.raises(ValueError):allocate(*args,Constraints(min_exposure=.9,max_exposure=.9),method='minimum_variance')
    with pytest.raises(ValueError):allocate(*args,method='regularized_mvo',expected_units='rank_percentile')

def test_fail_closed_api_missing_or_unsupported_evidence(tmp_path):
    with pytest.raises(HTTPException):evidence(tmp_path)

def test_api_rejects_hash_tampering_path_injection_and_activation(tmp_path):
    import hashlib
    for name in ALLOWED:(tmp_path/name).write_bytes(b'fixture')
    hashes={n:digest(tmp_path/n) for n in ALLOWED}
    def publish(result):
        raw=json.dumps(result).encode();(tmp_path/'public_evidence.json').write_bytes(raw)
        (tmp_path/'public_evidence_manifest.json').write_text(json.dumps(dict(schema_version='RAMA_RANK_PUBLIC_MANIFEST_V1',file='public_evidence.json',sha256=hashlib.sha256(raw).hexdigest())))
    result=dict(schema_version='RAMA_RANK_PUBLIC_V1',source_hashes=hashes,forward=dict(state='INACTIVE'),current_live_prediction=False,net_return=None,costs=None,sharpe=None,cagr=None)
    publish(result);assert evidence(tmp_path)['forward']['state']=='INACTIVE'
    result['source_hashes']=dict(hashes,**{'../.env':'forbidden'});publish(result)
    with pytest.raises(HTTPException):evidence(tmp_path)
    result['source_hashes']=hashes;result['current_live_prediction']=True;publish(result)
    with pytest.raises(HTTPException):evidence(tmp_path)
    result['current_live_prediction']=False;publish(result);(tmp_path/'predictions.parquet').write_bytes(b'tampered')
    with pytest.raises(HTTPException):evidence(tmp_path)

def test_protocol_budget_and_immutable_previous_archives():
    from research.rama_rank.data import ROOT
    cfg=json.loads((ROOT/'research/rama_rank/protocol.json').read_text())
    assert len(cfg['primary_configurations'])==14 and cfg['hmm_fits']==6 and cfg['minimum_history']==126
    assert cfg['identity_exclusions']==['BAJFINANCE','DRREDDY','KOTAKBANK','NESTLEIND']
    assert cfg['pnl'] is None and cfg['prospective_active'] is False
    seal=json.loads((ROOT/'outputs/b4/v1/partial_handoff_receipt.json').read_text())['sha256']
    assert all(digest(ROOT/name)==h for name,h in seal.items())
