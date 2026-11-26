"""Frozen, causal HMM contracts. No fits, acquisition, accounts or execution."""
from datetime import datetime,timezone
from types import SimpleNamespace
import hashlib,json
import numpy as np
import pandas as pd
from paper_trading.b3_config import ROOT

OUT=ROOT/'outputs/rama_live_hmm_qualification/v1'
S2=ROOT/'outputs/rama_live_s2_final_qualification/v1'
FEATURES=['market_return','log_vol20','dispersion']


def now():return datetime.now(timezone.utc).isoformat()
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def row_hash(row):return hashlib.sha256(json.dumps(row,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def save(name,value):
    with(OUT/name).open('x')as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')


def frozen_model(row):
    from research.nse_alpha_repair.filtering import validate_model
    if row.get('fold')!=2023 or row.get('states')!=2 or row.get('training_end')!='2022-12-31':raise ValueError('WRONG_FROZEN_HMM')
    if row.get('uses_smoothing')or row.get('training_rows',0)<500:raise ValueError('INVALID_TRAINING_OR_SMOOTHING')
    model=SimpleNamespace(startprob_=np.asarray(row['startprob'],float),transmat_=np.asarray(row['transition'],float),
        means_=np.asarray(row['means'],float),covars_=np.asarray(row['covars'],float))
    _,_,m,_=validate_model(model)
    center=np.asarray(row['scaler_mean'],float);scale=np.asarray(row['scaler_scale'],float)
    if m.shape!=(2,3)or center.shape!=(3,)or scale.shape!=(3,)or not np.isfinite(center).all()or not np.isfinite(scale).all()or(scale<=0).any():
        raise ValueError('FROZEN_FEATURE_SCALER_MISMATCH')
    # Stored arrays already use state_order. Reordering them again would break
    # transition/emission/terminal alignment for a non-identity permutation.
    order=np.asarray(row['state_order'])
    if order.shape!=(2,)or set(order.tolist())!={0,1}:raise ValueError('STATE_ORDER_INVALID')
    return model,SimpleNamespace(mean_=center,scale_=scale)


def regime_features(returns):
    if returns.index.has_duplicates or not returns.index.is_monotonic_increasing or np.isinf(returns.to_numpy()).any():
        raise ValueError('UNORDERED_DUPLICATE_OR_INFINITE_RETURNS')
    m=returns.mean(axis=1).where(returns.count(axis=1)>=30)
    vol=m.rolling(20,min_periods=20).std()
    return pd.DataFrame(dict(market_return=m,log_vol20=np.log(vol.where(vol>0)),
        dispersion=returns.std(axis=1).where(returns.count(axis=1)>=30)))


def observation_admission(returns,universe,cutoff,continuity):
    if list(returns.columns)!=list(universe)or len(set(universe))!=len(universe):raise ValueError('REGIME_UNIVERSE_ORDER_MISMATCH')
    if any(str(d.date())>cutoff for d in returns.index):raise ValueError('FUTURE_HMM_OBSERVATION')
    features=regime_features(returns);counts=returns.count(axis=1)
    reasons=[]
    current=pd.Timestamp(cutoff)
    if current not in counts.index or counts.loc[current]<30:reasons.append('CUTOFF_REQUIRES_AT_LEAST30_ADMITTED_RETURNS')
    if not continuity.get('admitted_full_clock'):reasons.append('FULL_SAME_MODEL_CONTINUATION_CALENDAR_UNQUALIFIED')
    if not continuity.get('qualified_observation_path'):reasons.append('SAME_MODEL_OBSERVATION_PATH_UNQUALIFIED')
    if not continuity.get('conditional_history_state_weights_qualified'):reasons.append('537_S2_RISK_DATES_REQUIRE_MATCHED_CAUSAL_STATE_WEIGHTS')
    if not continuity.get('feature_basis_compatible'):reasons.append('ORIGINAL36_STOCK_FEATURE_BASIS_NOT_QUALIFIED_THROUGH_CUTOFF')
    return dict(status='QUALIFIED'if not reasons else'BLOCKED',reasons=reasons,
        cutoff_valid_stocks=0 if current not in counts.index else int(counts.loc[current]),
        minimum_valid_stocks=30,original_universe_size=len(universe),
        dates_at_least30=int(counts.ge(30).sum()),complete_feature_dates=int(features.notna().all(axis=1).sum()),
        current_filtered_probabilities=None,next_session_probabilities=None)


def causal_filter_if_qualified(row,admission,observations,clock,terminal,terminal_session,terminal_model_hash):
    if admission['status']!='QUALIFIED':return dict(status='BLOCKED',filtered=None,probabilities=None,filter_calls=0)
    if terminal_model_hash!=row_hash(row):raise ValueError('DIFFERENT_MODEL_TERMINAL_FORBIDDEN')
    if list(observations.columns)!=FEATURES:raise ValueError('HMM_FEATURE_ORDER_CHANGED')
    if observations.index.max()>pd.Timestamp('2026-10-30'):raise ValueError('FUTURE_FILTER_OBSERVATION')
    model,scaler=frozen_model(row)
    from research.nse_alpha_repair.filtering import forward_filter
    filtered=forward_filter(model,scaler,observations,clock,terminal=terminal,terminal_session=terminal_session)
    return dict(status='FILTERED',filtered=filtered,probabilities=filtered.iloc[-1][['filtered_0','filtered_1']].tolist(),
        next_probabilities=filtered.iloc[-1][['forecast_0','forecast_1']].tolist(),filter_calls=1)


def conditioned_covariance(history,filtered,next_probability,base):
    from research.rama_rank.risk import conditional
    from research.rama_rank.core import mixture
    if not history.index.equals(filtered.index):raise ValueError('STATE_RETURN_DATES_NOT_ALIGNED')
    means,covariances,mass=conditional(history.to_numpy(),filtered.to_numpy(),base)
    return mixture(next_probability,means,covariances),dict(state_mass=list(map(float,mass)),
        effective_support=[float(p.sum()**2/(p@p))for p in filtered.to_numpy().T])


def compare_pair(weights2,weights3,means,C2,C3):
    from research.nse_direct_a35.numerics import validate_covariance
    from research.nse_mvo_stability.optimizer import target_turnover
    w2,w3,mu=map(lambda a:np.asarray(a,float),(weights2,weights3,means))
    if w2.shape!=w3.shape or mu.shape!=w2.shape or not np.isfinite(np.r_[w2,w3,mu]).all():raise ValueError('PAIRED_VECTOR_MISMATCH')
    for c in [C2,C3]:
        validate_covariance(c)
        if np.asarray(c).shape!=(len(w2),len(w2)):raise ValueError('PAIRED_MATRIX_ORDER_OR_SHAPE')
    return dict(L1=float(abs(w3-w2).sum()),one_way=float(target_turnover(w3,w2)),
        plain_risk_S2=float(np.sqrt(w2@C2@w2)),plain_risk_S3=float(np.sqrt(w3@C2@w3)),
        HMM_risk_S2=float(np.sqrt(w2@C3@w2)),HMM_risk_S3=float(np.sqrt(w3@C3@w3)),
        expected_active_return_S2=float(mu@w2),expected_active_return_S3=float(mu@w3))


def construct_s3_if_qualified(row,admission,s2,observations,clock,terminal,terminal_session,terminal_hash,returns):
    if admission['status']!='QUALIFIED':
        return dict(status='BLOCKED',probabilities=None,weights=None,covariance=None,filter_calls=0,optimizer_calls=0)
    if s2.get('status')!='SHADOW_READY':raise ValueError('QUALIFIED_S2_REQUIRED')
    if list(returns.columns)!=list(s2['weights']):raise ValueError('S2_S3_STOCK_ORDER_MISMATCH')
    if str(returns.index.max().date())!='2026-10-30':raise ValueError('CURRENT_CUTOFF_MISMATCH')
    result=causal_filter_if_qualified(row,admission,observations,clock,terminal,terminal_session,terminal_hash)
    filtered=result['filtered']
    matched=filtered.loc[returns.index,['filtered_0','filtered_1']]
    C2=np.asarray(s2['covariance'],float)
    C3,support=conditioned_covariance(returns,matched,result['next_probabilities'],C2)
    from research.nse_mvo_stability.optimizer import allocate,Constraints
    mu=np.asarray(s2['mu'],float);zero=np.zeros(len(mu))
    w,diag=allocate(mu,C3,zero,zero,np.ones(len(mu),bool),
        Constraints(min_exposure=.9,max_exposure=.9,max_weight=.1,gamma=10,l2=.02,
                    max_turnover=.9,turnover_penalty=.0001),method='regularized_mvo')
    old=np.array(list(s2['weights'].values()))
    return dict(status='SHADOW_READY',probabilities=result['probabilities'],next_probabilities=result['next_probabilities'],
        weights=dict(zip(returns.columns,map(float,w))),cash=float(1-w.sum()),covariance=C3.tolist(),
        state_support=support,solver=diag,comparison=compare_pair(old,w,mu,C2,C3),
        covariance_derived_anchor_changes=True,covariance_only_isolation=False,filter_calls=1,optimizer_calls=1,orders=0)
