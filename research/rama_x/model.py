"""Causal residual experts and reliability models. No trading or smoothed states."""
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler
from research.b4.pilot import features as regime_features,fit_regime

def residual_experts(r,strict=False):
    # Own return excluded from market proxy; beta at s uses data only through s-1.
    count=r.count(axis=1);total=r.sum(axis=1,min_count=30)
    market=r.mul(-1).add(total,axis=0).div(count-1,axis=0).where(r.notna())
    mr=market.rolling(126,min_periods=50).mean();rr=r.rolling(126,min_periods=50).mean()
    covariance=(r*market).rolling(126,min_periods=50).mean()-rr*mr
    variance=market.pow(2).rolling(126,min_periods=50).mean()-mr.pow(2)
    beta=(covariance/variance.where(variance>1e-12)).clip(0,3).shift(1)
    residual=r-beta*market
    scale=residual.rolling(63,min_periods=50).std().where(lambda x:x>1e-8)
    momentum=residual.shift(5).rolling(58,min_periods=58 if strict else 50).mean()/scale
    reversal=-residual.rolling(3,min_periods=3).sum()/scale
    signals=np.stack([(momentum.rank(axis=1,pct=True)-.5).to_numpy(),(reversal.rank(axis=1,pct=True)-.5).to_numpy()],axis=2)
    target=r.shift(-2)-beta*market.shift(-2)
    basket=r.mean(axis=1).where(count>=30);vol=basket.rolling(20,min_periods=20).std()
    wealth=(1+basket).cumprod();draw=wealth/wealth.rolling(126,min_periods=100).max()-1
    controls=pd.DataFrame(dict(vol20=vol,vol_change=vol-vol.shift(5),trend63=basket.rolling(63,min_periods=50).mean(),drawdown126=draw))
    regime,_=regime_features(r)
    return signals,target,beta,controls,regime

def regime_statistics(p,a):
    p=np.asarray(p,float);a=np.asarray(a,float)
    if p.ndim!=2 or a.shape!=(p.shape[1],p.shape[1]) or not np.isfinite(p).all() or not np.isfinite(a).all() or (p<0).any() or (a<0).any() or not np.allclose(p.sum(axis=1),1) or not np.allclose(a.sum(axis=1),1):raise ValueError('invalid HMM probabilities')
    hazard=1-p@np.diag(a)
    entropy=-np.sum(p*np.log(p.clip(1e-300)),axis=1)/np.log(p.shape[1])
    return hazard,entropy

def fit_hmm(regime,r,year,states=2):
    end=pd.Timestamp(f'{year-2}-12-31')
    cfg=dict(hmm_minimum_training_rows=500,hmm_iterations=300,seed=42,hmm_minimum_state_mass=50,hmm_state_prior_rows=126)
    _,risk,filtered,diag=fit_regime(regime,r,end,states,cfg)
    p=filtered[[f'filtered_{k}' for k in range(states)]].to_numpy(float)
    a=np.asarray(diag['transition']);hazard,entropy=regime_statistics(p,a)
    diag['role']='Fit through y-2; y-1 calibration and y evaluation share frozen parameters'
    return p,hazard,entropy,diag

def ridge(x,y,penalty):
    x=np.asarray(x,float);y=np.asarray(y,float);good=np.isfinite(x).all(axis=1)&np.isfinite(y)
    if good.sum()<126:raise ValueError('insufficient completed training pairs')
    return np.linalg.solve(x[good].T@x[good]+np.eye(x.shape[1])*penalty,x[good].T@y[good])

def train_experts(s,y,calibration,penalty):
    x=s[calibration].reshape(-1,s.shape[-1]);t=y[calibration].reshape(-1)
    return ridge(x,t,penalty)

def fit_reliability(c,hazard,entropy,base,y,calibration,penalty):
    valid=calibration&np.isfinite(c).all(axis=1)&np.isfinite(hazard)&np.isfinite(entropy)
    scaler=StandardScaler().fit(c[valid]);z=np.nan_to_num((c-scaler.mean_)/scaler.scale_)
    intercept=np.column_stack([np.ones(len(z)),z])
    hz=[];projection=[]
    for x in (hazard,entropy):
        b=ridge(intercept[valid],x[valid],1e-8);res=x-intercept@b
        sd=float(np.std(res[valid]));hz.append(res/max(sd,1e-8));projection.append(dict(coefficients=b.tolist(),residual_sd=sd))
    err=base-y;count=np.isfinite(err).sum(axis=1);loss=np.divide(np.nansum(err*err,axis=1),count,out=np.full(len(err),np.nan),where=count>=15)
    logloss=np.log(np.maximum(loss,1e-12))
    design=np.column_stack([intercept,*hz]);coef=ridge(design[valid],logloss[valid],penalty)
    control=intercept@coef[:intercept.shape[1]];median=float(np.median(control[valid]))
    g=lambda v:1/(1+np.maximum(0,v))
    return dict(control_gate=g(control-median),hazard_gate=g(hz[0]*coef[-2]),entropy_gate=g(hz[1]*coef[-1]),
        full_gate=g(control-median+hz[0]*coef[-2]+hz[1]*coef[-1]),predicted_logloss=design@coef,
        control_logloss=control,hazard_z=hz[0],entropy_z=hz[1],
        diagnostics=dict(scaler_mean=scaler.mean_.tolist(),scaler_scale=scaler.scale_.tolist(),coefficients=coef.tolist(),projections=projection))

def forecast_variants(s,y,c,p,hazard,entropy,train,penalty):
    coeff=train_experts(s,y,train,penalty);fixed=np.einsum('nsi,i->ns',s,coeff)*.1
    rel=fit_reliability(c,hazard,entropy,fixed,y,train,penalty)
    # Gating uses state probabilities at the information date (no smoothing).
    contrasts=p[:,1:]-p[train,1:].mean(axis=0)
    interaction=np.concatenate([s,*[s*contrasts[:,j,None,None] for j in range(contrasts.shape[1])]],axis=2)
    conditional=train_experts(interaction,y,train,penalty)
    mixture=np.einsum('nsi,i->ns',interaction,conditional)*.1
    mu={'B0':np.zeros_like(fixed),'B1':np.zeros_like(fixed),'B2':s[:,:,0]*abs(coeff[0])*.1,'B3':s[:,:,1]*abs(coeff[1])*.1,
        'B4':fixed,'B5':fixed*rel['control_gate'][:,None],'X1':fixed,
        'X2':fixed*rel['hazard_gate'][:,None],'X3':fixed*rel['entropy_gate'][:,None],
        'X4':fixed*rel['full_gate'][:,None],'X5':mixture,'B6':fixed,'B7':fixed}
    return {k:np.clip(v,-.005,.005) for k,v in mu.items()},rel,dict(expert_coefficients=coeff.tolist(),conditional_coefficients=conditional.tolist(),**rel['diagnostics'])
