"""Small AX1 research components. Qualification precedes model construction.

All functions are numerical research utilities,not recorder/account APIs.
No historical fits are executed automatically or at import time.
"""
import numpy as np
import pandas as pd
from dataclasses import dataclass
from scipy.special import logsumexp
from scipy.stats import spearmanr
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.ensemble import HistGradientBoostingRegressor
from research.rama_rank.core import inputs,labels,FEATURES
from .qualification import require_inputs
from .integrity import canonical


def aligned(*frames):
    first=frames[0]
    if first.index.has_duplicates or not first.index.is_monotonic_increasing or first.columns.has_duplicates:raise ValueError('AMBIGUOUS_PANEL')
    if any(not first.index.equals(f.index) or not first.columns.equals(f.columns) for f in frames[1:]):raise ValueError('PANEL_ALIGNMENT_REQUIRED')


def baseline_panel(returns,evidence):
    require_inputs(evidence);aligned(returns)
    x,eligible=inputs(returns)
    # AX1declares190prior close slots as well as126valid returns. The reused
    # legacy builder permits a shorter initial panel,so enforce AX1's own bound.
    eligible.iloc[:190]=False;x={name:frame.where(eligible) for name,frame in x.items()}
    target,ranks,end=labels(returns,eligible)
    return dict(features=x,eligible=eligible,target=target,rank=ranks,label_end=end)


def sector_block(returns,sectors,*,minimum_other_peers=3):
    aligned(returns,sectors)
    if sectors.isna().any().any():raise PermissionError('MISSING_HISTORICAL_SECTOR_ASSIGNMENT')
    logs=np.log1p(returns)
    mom=np.expm1(logs.rolling(20,min_periods=20).sum());short=np.expm1(logs.rolling(3,min_periods=3).sum())
    vol=returns.rolling(20,min_periods=20).std()
    relative=mom.copy()*np.nan;reversal=relative.copy()
    for date in returns.index:
        for symbol in returns.columns:
            peers=sectors.loc[date].eq(sectors.at[date,symbol]);peers.loc[symbol]=False
            m=mom.loc[date,peers].dropna();s=short.loc[date,peers].dropna()
            if len(m)>=minimum_other_peers:relative.at[date,symbol]=mom.at[date,symbol]-m.mean()
            if len(s)>=minimum_other_peers:reversal.at[date,symbol]=-(short.at[date,symbol]-s.mean())
    return dict(sector_relative_momentum20=relative.shift(1),sector_relative_reversal3=reversal.shift(1),
        sector_relative_strength20=relative.div(vol.where(vol>1e-12)).shift(1))


def volume_block(volume,returns,compatible):
    aligned(volume,returns,compatible)
    if compatible.isna().any().any():raise PermissionError('UNKNOWN_VOLUME_UNIT_COMPATIBILITY')
    if any(not pd.api.types.is_bool_dtype(t) for t in compatible.dtypes):raise PermissionError('EXPLICIT_BOOLEAN_VOLUME_COMPATIBILITY_REQUIRED')
    valid=np.isfinite(volume)&volume.gt(0)&volume.mod(1).eq(0)&compatible.astype(bool)
    log=np.log(volume.where(valid))
    prior=log.shift(1).rolling(20,min_periods=20).median()
    # One incompatible/missing observation blocks the entire normalization span.
    window_ok=valid.rolling(21,min_periods=21).sum().eq(21)
    surprise=(log-prior).where(window_ok)
    return dict(volume_surprise20=surprise.shift(1),price_volume_interaction=(surprise*returns).shift(1))


def ablation_columns(base,sector,volume):
    if set(base)!=set(FEATURES):raise ValueError('ORIGINAL_FEATURE_SCHEMA_REQUIRED')
    if set(sector)!={'sector_relative_momentum20','sector_relative_reversal3','sector_relative_strength20'}:raise ValueError('SECTOR_BLOCK_SCHEMA')
    if set(volume)!={'volume_surprise20','price_volume_interaction'}:raise ValueError('VOLUME_BLOCK_SCHEMA')
    return dict(B2=list(FEATURES),C1=list(FEATURES)+list(sector),C_VOLUME_ONLY=list(FEATURES)+list(volume),C2=list(FEATURES)+list(sector)+list(volume))


def fit_linear(x,y,dates,label_end,*,before,evidence,sector=False,volume=False):
    require_inputs(evidence,sector=sector,volume=volume)
    x=np.asarray(x,float);y=np.asarray(y,float);dates=pd.DatetimeIndex(dates);end=pd.DatetimeIndex(label_end)
    if x.ndim!=2 or len(x)!=len(y) or len(dates)!=len(y) or len(end)!=len(y):raise ValueError('TRAINING_ALIGNMENT_REQUIRED')
    if not dates.is_monotonic_increasing or (end<dates).any() or end.isna().any():raise ValueError('INVALID_TRAINING_INTERVALS')
    good=np.isfinite(y)&(dates<pd.Timestamp(before))&(end<pd.Timestamp(before))
    if dates[good].nunique()<126:raise ValueError('MINIMUM126DISTINCT_TRAINING_DATES')
    if not np.isfinite(x[good]).any(axis=0).all():raise ValueError('ENTIRELY_MISSING_FEATURE')
    if np.isinf(x[good]).any():raise ValueError('NONFINITE_FEATURE')
    model=make_pipeline(SimpleImputer(strategy='median',add_indicator=True),StandardScaler(),Ridge(alpha=100,fit_intercept=True))
    model.fit(x[good],y[good])
    return model,dict(training_dates=int(dates[good].nunique()),training_rows=int(good.sum()),
        maximum_label_end=str(end[good].max().date()),before=str(pd.Timestamp(before).date()),intercept_penalized=False,alpha=100)


def frozen_predict(matrix,spec,expected_artifact_hash):
    """Read-only exact frozen projection. Never calls fit or changes an artifact."""
    a=spec['artifact']
    if canonical(a)!=expected_artifact_hash:raise ValueError('FROZEN_ARTIFACT_HASH_MISMATCH')
    x=np.asarray(matrix,float);med=np.asarray(a['imputation']);indices=np.asarray(a['indicator_indices'],int)
    if x.ndim!=2 or x.shape[1]!=len(med) or np.isinf(x).any():raise ValueError('FROZEN_FEATURE_SCHEMA')
    z=np.c_[np.where(np.isnan(x),med,x),np.isnan(x)[:,indices]]
    scale=np.asarray(a['scale'])
    if np.any(scale<=0):raise ValueError('INVALID_FROZEN_SCALE')
    return ((z-np.asarray(a['scale_mean']))/scale)@np.asarray(a['coef'])+float(a['intercept'])


def compact_nonlinear(x,y,*,qualified_dates,nonoverlap_dates,evidence):
    require_inputs(evidence,sector=True,volume=True)
    if qualified_dates<500 or nonoverlap_dates<50:raise PermissionError('C3_EFFECTIVE_SAMPLE_GATE')
    model=HistGradientBoostingRegressor(max_iter=100,max_depth=2,min_samples_leaf=50,learning_rate=.05,l2_regularization=10,random_state=49)
    return model.fit(x,y)


@dataclass(frozen=True)
class OOFResult:
    predictions:np.ndarray
    dates:pd.DatetimeIndex
    training_label_end:pd.DatetimeIndex
    folds:tuple


def chronological_oof(x,y,dates,label_end,evidence,*,block=21):
    """OOF expert errors: every prediction uses only completed earlier labels."""
    require_inputs(evidence)
    dates=pd.DatetimeIndex(dates);end=pd.DatetimeIndex(label_end);x=np.asarray(x,float);y=np.asarray(y,float)
    unique=dates.unique().sort_values();out=np.full(len(y),np.nan);folds=[];proof=[pd.NaT]*len(y)
    for start in range(126,len(unique),block):
        first=unique[start];test_dates=unique[start:start+block];test=dates.isin(test_dates)
        train=np.isfinite(y)&(dates<first)&(end<first)
        if dates[train].nunique()<126:continue
        model,diag=fit_linear(x,y,dates,end,before=first,evidence=evidence)
        out[test]=model.predict(x[test]);folds.append(diag|dict(first_forecast=str(first.date()),last_forecast=str(test_dates[-1].date())))
        for i in np.flatnonzero(test):proof[i]=end[train].max()
    return OOFResult(out,dates,pd.DatetimeIndex(proof),tuple(folds))


def expert_interactions(experts,controls,probabilities=None,*,state_kind='FILTERED_CAUSAL'):
    s=np.asarray(experts,float);c=np.asarray(controls,float)
    if s.ndim!=3 or c.ndim!=2 or len(s)!=len(c) or not np.isfinite(s).all() or not np.isfinite(c).all():raise ValueError('EXPERT_CONTROL_ALIGNMENT')
    blocks=[s]+[s*c[:,j,None,None] for j in range(c.shape[1])]
    if probabilities is not None:
        if state_kind!='FILTERED_CAUSAL':raise PermissionError('SMOOTHED_STATES_FORBIDDEN')
        p=np.asarray(probabilities,float)
        if p.ndim!=2 or len(p)!=len(s) or p.shape[1]!=2 or (p<0).any() or not np.isfinite(p).all() or not np.allclose(p.sum(axis=1),1):raise ValueError('INVALID_REGIME_PROBABILITIES')
        blocks.append(s*p[:,1,None,None])
    return np.concatenate(blocks,axis=2)


def filter_gaussian(observations,means,variances,transition,initial):
    """Causal diagonal-Gaussian forward filter;missing emissions marginalized."""
    x,m,v,a,p=map(lambda z:np.asarray(z,float),(observations,means,variances,transition,initial))
    if x.ndim!=2 or m.shape!=(2,x.shape[1]) or v.shape!=m.shape or a.shape!=(2,2) or p.shape!=(2,):raise ValueError('HMM_DIMENSIONS')
    if not all(np.isfinite(z).all() for z in [m,v,a,p]) or np.isinf(x).any() or (v<=0).any() or (a<0).any() or (p<0).any() or not np.allclose(a.sum(axis=1),1) or not np.isclose(p.sum(),1):raise ValueError('INVALID_HMM_PARAMETERS')
    result=[]
    for i,row in enumerate(x):
        if i:p=p@a
        present=np.isfinite(row)
        loglike=-.5*np.sum(np.log(2*np.pi*v[:,present])+(row[present]-m[:,present])**2/v[:,present],axis=1)
        z=np.log(np.maximum(p,1e-300))+loglike;p=np.exp(z-logsumexp(z));result.append(p.copy())
    return np.asarray(result)


def fit_reliability(oof,actual,conditioning,dates,label_end,*,before,evidence):
    """Learn expert-specific errors from held-out predictions,not fitted errors."""
    require_inputs(evidence)
    dates=pd.DatetimeIndex(dates);end=pd.DatetimeIndex(label_end)
    if not isinstance(oof,(list,tuple)) or not oof or any(not isinstance(v,OOFResult) for v in oof):raise ValueError('CHRONOLOGICAL_OOF_PROOF_REQUIRED')
    for item in oof:
        if not item.dates.equals(dates) or len(item.training_label_end)!=len(dates):raise ValueError('OOF_PROOF_ALIGNMENT')
        valid=np.isfinite(item.predictions)
        if item.training_label_end[valid].isna().any() or (item.training_label_end[valid]>=dates[valid]).any():raise ValueError('IN_SAMPLE_OR_FUTURE_OOF_ERRORS_FORBIDDEN')
    oof=np.column_stack([v.predictions for v in oof]);actual=np.asarray(actual,float);x=np.asarray(conditioning,float)
    if oof.ndim!=2 or len(oof)!=len(actual) or x.ndim!=2 or len(x)!=len(actual):raise ValueError('OOF_ERROR_ALIGNMENT')
    complete=np.isfinite(oof).all(axis=1)&np.isfinite(actual)&np.isfinite(x).all(axis=1)&(end<pd.Timestamp(before))&(dates<pd.Timestamp(before))
    if dates[complete].nunique()<126:raise ValueError('INSUFFICIENT_HELD_OUT_ERROR_DATES')
    models=[]
    for j in range(oof.shape[1]):
        model=make_pipeline(StandardScaler(),Ridge(alpha=100,fit_intercept=True))
        model.fit(x[complete],np.log(np.maximum((oof[complete,j]-actual[complete])**2,1e-12)));models.append(model)
    return models,dict(error_dates=int(dates[complete].nunique()),intercept_penalized=False,
        maximum_error_label_end=str(end[complete].max().date()),source='CHRONOLOGICAL_OOF_ONLY')


def reliability_weights(models,x):
    error=np.column_stack([np.exp(np.clip(m.predict(x),-27,27)) for m in models])
    inverse=1/np.maximum(error,1e-12)
    return inverse/inverse.sum(axis=1,keepdims=True)


def paired_ic(reference,challenger,target):
    aligned(reference,challenger,target);rows=[]
    if any(np.isinf(f.to_numpy()).any() for f in [reference,challenger,target]):raise ValueError('INFINITE_SCORE_OR_OUTCOME')
    for date in target.index:
        valid=np.isfinite(target.loc[date])
        # Prediction omission cannot select a more favorable evaluated basket.
        if reference.loc[date,valid].isna().any() or challenger.loc[date,valid].isna().any():raise ValueError('BENCHMARK_MATCHING_OMISSION')
        a=reference.loc[date,valid];b=challenger.loc[date,valid];y=target.loc[date,valid]
        r=c=np.nan
        if len(y)>=15 and y.nunique()>1 and a.nunique()>1 and b.nunique()>1:
            r=float(spearmanr(a,y).statistic);c=float(spearmanr(b,y).statistic)
        rows.append(dict(decision=date,names=int(valid.sum()),reference_ic=r,challenger_ic=c,delta_ic=c-r))
    return pd.DataFrame(rows).set_index('decision')


def block_uncertainty(delta,*,repetitions=2000,block=63,seed=49):
    x=np.asarray(delta,float);n=len(x)
    if np.isinf(x).any() or n<block or np.isfinite(x).sum()<126:raise ValueError('INSUFFICIENT_DEPENDENCE_AWARE_SAMPLE')
    rng=np.random.default_rng(seed);means=[];observed=float(np.nanmean(x))
    for _ in range(repetitions):
        starts=rng.integers(0,n-block+1,size=int(np.ceil(n/block)))
        sampled=np.concatenate([x[i:i+block] for i in starts])[:n]
        if np.isfinite(sampled).sum()<2:raise ValueError('BOOTSTRAP_DRAW_UNSCORABLE')
        means.append(float(np.nanmean(sampled)))
    means=np.asarray(means);p=(1+np.sum(np.abs(means-observed)>=abs(observed)))/(repetitions+1)
    return dict(mean=observed,CI95=np.quantile(means,[.025,.975]).tolist(),p_two_sided=float(p),
        scheduled_dates=n,scored_dates=int(np.isfinite(x).sum()),nonoverlap_prescheduled_dates=int(np.isfinite(x[::20]).sum()),
        stock_rows_are_not_independent=True,block=block,repetitions=repetitions)


def holm(pvalues):
    p=np.asarray(pvalues,float)
    if p.ndim!=1 or not np.isfinite(p).all() or (p<0).any() or (p>1).any():raise ValueError('INVALID_P_VALUES')
    order=np.argsort(p);adjusted=np.minimum(1,np.maximum.accumulate(p[order]*(len(p)-np.arange(len(p)))))
    result=np.empty_like(p);result[order]=adjusted;return result


def scenario_cost(traded_notional_fraction,fee_bps,halfspread_bps,slippage_bps):
    values=np.asarray([traded_notional_fraction,fee_bps,halfspread_bps,slippage_bps],float)
    if not np.isfinite(values).all() or (values<0).any():raise ValueError('INVALID_COST_SCENARIO')
    return float(values[0]*values[1:].sum()/10000)
