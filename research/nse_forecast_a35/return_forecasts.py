"""Pure numerical Stage A primitives. These do NOT certify their input data.

Historical orchestration must first call the unchanged strict provenance loader.
The only current execution path is a clearly synthetic unit-test demonstration.
"""
import numpy as np
import pandas as pd

from research.nse_alpha_stage1.signals import ranks,cumulative_return,market_residuals,residual_reversal

MODELS=("historical_mean","pooled_shrinkage","signal_reversal3","signal_lowvol63","signal_volmom126","signal_residual_reversal3_NEGATIVE_CONTROL","robust_combination")
UNITS="decimal_simple_return_per_session"


def signal_definitions(returns,market):
    """Reuse Stage 1 arithmetic and required original compounded reversal."""
    _,_,residual=market_residuals(returns,market,126,100)
    negative,_,_=residual_reversal(residual,3)
    return {"signal_reversal3":ranks(-cumulative_return(returns,3)),
            "signal_lowvol63":ranks(-returns.rolling(63,min_periods=50).std()),
            "signal_volmom126":ranks(cumulative_return(returns,126)/returns.rolling(252,min_periods=200).std().where(lambda x:x>1e-8)),
            "signal_residual_reversal3_NEGATIVE_CONTROL":negative}


def _validate(data,clock,units):
    if units!=UNITS:
        raise ValueError("daily decimal return unit contract violated; no annual conversion inferred")
    if not isinstance(data,pd.DataFrame) or data.empty or data.columns.has_duplicates:
        raise ValueError("nonempty uniquely named return matrix required")
    if not isinstance(data.index,pd.DatetimeIndex) or data.index.has_duplicates or not data.index.is_monotonic_increasing:
        raise ValueError("ordered unique timestamped returns required")
    if clock.has_duplicates or not clock.is_monotonic_increasing or not data.index.isin(clock).all():
        raise ValueError("observations outside canonical clock")
    values=data.to_numpy(float)
    if np.isinf(values).any() or (values[np.isfinite(values)]<=-1).any():
        raise ValueError("invalid simple returns")


def forecast(returns,decision_session,clock,model,*,units=UNITS,window=252,minimum=126,bound=.02,ridge=10.,market=None):
    """After decision-close d, observe only through d-1; predict return d+1.

    Signal at s predicts return s+2 under this conservative lag. Both completed
    labels and features must be through d-1 at calibration; no live forecast
    or independent origin/availability attestation is implied by this function.
    """
    clock=pd.DatetimeIndex(clock);decision=pd.Timestamp(decision_session)
    _validate(returns,clock,units)
    if model not in MODELS or minimum<3 or window<minimum or not np.isfinite(bound) or bound<=0 or ridge<=0:
        raise ValueError("invalid registered model/configuration")
    if decision not in clock:
        raise ValueError("decision outside clock")
    loc=clock.get_loc(decision)
    if loc<1 or loc+1>=len(clock):
        raise ValueError("previous information and future target sessions required")
    cutoff=clock[loc-1]
    prefix=returns.reindex(clock[:loc])
    train=prefix.tail(window)
    n=train.count();eligible=n.ge(minimum)
    if not eligible.any():
        raise ValueError("insufficient observed training history")
    mean=train.mean();std=train.std(ddof=1);se=std/np.sqrt(n)
    mu=mean.copy();weight=pd.Series(1.,index=returns.columns)
    if model in ("pooled_shrinkage","robust_combination"):
        center=mean[eligible].mean()
        between=mean[eligible].var(ddof=1) if eligible.sum()>1 else 0.
        tau=max(float(between-se[eligible].pow(2).mean()),0.)
        denom=tau+se.pow(2)
        weight=(tau/denom.where(denom>0)).fillna(0.)
        mu=center+weight*(mean-center)
    signal_name="signal_reversal3" if model=="robust_combination" else model
    latest_signal=pd.Series(np.nan,index=returns.columns)
    residual_sigma=std.copy()
    last_label=cutoff
    if model.startswith("signal_") or model=="robust_combination":
        if market is None:
            market=prefix.mean(axis=1)
        else:
            if not isinstance(market,pd.Series) or market.index.has_duplicates or not market.index.is_monotonic_increasing:
                raise ValueError("ordered unique market feature index required")
            market=market.reindex(prefix.index)
        signals=signal_definitions(prefix,market)[signal_name]-.5
        # Daily d+1 return is s+2 when signal information is session s=d-1.
        labels=prefix.shift(-2)
        label_end=pd.Series(prefix.index,index=prefix.index).shift(-2)
        valid_end=label_end.notna()&label_end.le(cutoff)
        current=signals.iloc[-1]
        latest_signal=current
        signal_mu=pd.Series(np.nan,index=returns.columns)
        for symbol in returns:
            x=signals[symbol].reindex(train.index)
            y=labels[symbol].reindex(train.index)
            valid=x.notna()&y.notna()&valid_end.reindex(train.index,fill_value=False)
            if valid.sum()<minimum or pd.isna(current[symbol]):
                eligible[symbol]=False
                continue
            a=x[valid].to_numpy();b=y[valid].to_numpy()
            a0=a-a.mean()
            beta=(a0@(b-b.mean()))/(a0@a0+ridge)
            fitted=b.mean()+beta*a0
            signal_mu[symbol]=b.mean()+beta*(current[symbol]-a.mean())
            residual_sigma[symbol]=float(np.sqrt(np.mean((b-fitted)**2)))
        mu=.5*mu+.5*signal_mu if model=="robust_combination" else signal_mu
        last_label=label_end[valid_end].max()
    clipped=mu.abs()>bound
    mu=mu.clip(-bound,bound).where(eligible)
    out=pd.DataFrame({"symbol":returns.columns,"decision_session":decision,"information_through":cutoff,"forecast_session":clock[loc+1],"horizon_sessions":1,"model":model,"version":"a35-stageA-v1","units":UNITS,"expected_return":mu.to_numpy(),"mean_standard_error_IID_DIAGNOSTIC":se.where(eligible).to_numpy(),"training_residual_sigma_DIAGNOSTIC":residual_sigma.where(eligible).to_numpy(),"observations":n.to_numpy(),"training_session_slots":len(train),"data_coverage":(n/len(train)).to_numpy(),"eligible":eligible.to_numpy(),"bounded_forecast":clipped.to_numpy(),"training_start":train.index.min(),"training_end":cutoff,"latest_completed_calibration_label_end":last_label,"signal_rank_centered_NOT_RETURN":latest_signal.to_numpy(),"training_shrinkage_weight":weight.to_numpy(),"signal_provenance":"unchanged Stage1 definitions; required compounded reversal reference; negative residual control" if signal_name.startswith("signal_") else "training mean / pooled moment shrinkage","quality_flag":np.where(eligible,"NUMERICAL_ONLY_INPUT_PROVENANCE_NOT_CERTIFIED","INSUFFICIENT_HISTORY_OR_SIGNAL")})
    return out
