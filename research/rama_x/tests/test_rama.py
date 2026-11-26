import hashlib,json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from research.rama_x.model import residual_experts,regime_statistics,ridge,forecast_variants
from research.nse_data_recovery.controls import json_new
from paper_trading.rama_x_api import create_app,evidence
from paper_trading.b3_config import Settings

def fixture():
    rng=np.random.default_rng(12);index=pd.bdate_range('2017-01-02',periods=700)
    return pd.DataFrame(rng.normal(0,.01,(700,40)),index=index)

def test_beta_and_features_never_use_future_prices():
    r=fixture();s,y,b,c,x=residual_experts(r);future=r.copy();future.iloc[501:]=.7
    ss,yy,bb,cc,xx=residual_experts(future)
    np.testing.assert_allclose(s[:501],ss[:501],equal_nan=True)
    pd.testing.assert_frame_equal(b.iloc[:501],bb.iloc[:501])
    pd.testing.assert_frame_equal(c.iloc[:501],cc.iloc[:501])
    # Target at s uses r_(s+2), but beta_s never future-beta_(s+2).
    pd.testing.assert_frame_equal(y.iloc[:499],yy.iloc[:499])

def test_beta_at_current_session_does_not_see_current_return():
    r=fixture();r2=r.copy();r2.iloc[400]=3
    _,_,b,_,_=residual_experts(r);_,_,bb,_,_=residual_experts(r2)
    pd.testing.assert_series_equal(b.iloc[400],bb.iloc[400])

def test_missing_action_intervals_are_not_filled():
    r=fixture();r.iloc[300:305]=np.nan;s,y,_,_,_=residual_experts(r)
    # Momentum deliberately ends five sessions earlier; it may remain known.
    # The current three-session reversal and missing target must not be filled.
    assert np.isnan(s[302,:,1]).all() and y.iloc[300].isna().all()

def test_hazard_entropy_limits_and_state_permutation():
    p=np.array([[1.,0.],[.5,.5],[0.,1.]])
    a=np.array([[.9,.1],[.2,.8]])
    h,e=regime_statistics(p,a)
    np.testing.assert_allclose(h,[.1,.15,.2]);np.testing.assert_allclose(e,[0,1,0],atol=1e-12)
    hh,ee=regime_statistics(p[:,::-1],a[::-1,::-1])
    np.testing.assert_allclose(h,hh);np.testing.assert_allclose(e,ee)
    identical=np.array([[.8,.2],[.2,.8]])
    np.testing.assert_allclose(regime_statistics(p,identical)[0],.2)
    np.testing.assert_allclose(h,.1+.1*p[:,1])

@pytest.mark.parametrize('p',[[[.4,.5]],[[np.nan,.5]],[[-.2,1.2]]])
def test_invalid_posteriors_rejected(p):
    with pytest.raises(ValueError):regime_statistics(p,np.eye(2))

def test_ridge_rejects_tiny_samples():
    with pytest.raises(ValueError):ridge(np.ones((20,2)),np.ones(20),10)

def test_training_only_reliability_and_expert_models():
    r=fixture();s,y,_,c,_=residual_experts(r);n=len(r)
    p=np.column_stack([np.linspace(.1,.9,n),np.linspace(.9,.1,n)])
    h,e=regime_statistics(p,np.array([[.9,.1],[.2,.8]]));train=np.zeros(n,bool);train[200:500]=True
    mu,rel,d=forecast_variants(s,y.to_numpy(),c.to_numpy(),p,h,e,train,10)
    mutated=y.to_numpy().copy();mutated[500:]=5
    mm,rr,dd=forecast_variants(s,mutated,c.to_numpy(),p,h,e,train,10)
    for key in ('expert_coefficients','conditional_coefficients','coefficients','scaler_mean','scaler_scale'):
        np.testing.assert_allclose(d[key],dd[key],rtol=0,atol=1e-12)
    for name in mu:np.testing.assert_allclose(mu[name][:500],mm[name][:500],equal_nan=True)
    # Uniform positive gates cannot change ranks.
    np.testing.assert_allclose(pd.DataFrame(mu['B4']).rank(axis=1),pd.DataFrame(mu['X2']).rank(axis=1),equal_nan=True)

def test_forward_records_are_inactive_and_exclusive(tmp_path):
    p=tmp_path/'manifest.json';json_new(p,dict(state='INACTIVE',automatic_orders=False))
    with pytest.raises(FileExistsError):json_new(p,dict(state='ACTIVE'))
    assert json.loads(p.read_text())['state']=='INACTIVE'

def test_ui_evidence_tampering_rejected(tmp_path):
    with pytest.raises(HTTPException):evidence(tmp_path)
    (tmp_path/'public_evidence.json').write_text('{}')
    json_new(tmp_path/'public_evidence_manifest.json',dict(schema_version='RAMA_X_PUBLIC_MANIFEST_V1',file='../secret',sha256='x'))
    with pytest.raises(HTTPException):evidence(tmp_path)

def test_research_api_is_readonly_and_account_isolated(tmp_path):
    app=create_app(tmp_path/'new.sqlite3',provider_settings=Settings())
    with TestClient(app) as c:
        assert c.get('/api/v1/health').json()['broker'] is False
        before=c.get('/api/v2/account?mode=AUTHORIZED_LIVE').json()
        e=c.get('/api/v1/research/rama-x')
        assert e.status_code==200 and e.json()['current_live_signal'] is False
        assert e.json()['net_return'] is None
        assert c.post('/api/v1/research/rama-x',headers={'X-B0-Local':'1'}).status_code==405
        assert c.get('/api/v2/account?mode=AUTHORIZED_LIVE').json()==before

def test_historical_execution_gate_not_bypassed():
    from research.b4.audit import require_execution
    with pytest.raises(PermissionError):require_execution(dict(capability='FREE_SOURCE_EXPLORATORY_RETURN'))
