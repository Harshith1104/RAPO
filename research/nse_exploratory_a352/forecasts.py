"""Vectorized replica of unchanged Stage A definitions, not a new model family."""
import numpy as np
import pandas as pd

from research.nse_forecast_a35.return_forecasts import signal_definitions,MODELS


def forecast_grid(returns,config):
    w,minimum=config["window"],config["minimum"]
    if minimum!=126 or w!=252 or config["ridge"]!=10. or config["bound"]!=.02:
        raise ValueError("only the frozen existing Stage A configuration is authorized")
    count=returns.rolling(w,min_periods=1).count()
    eligible=count.ge(minimum)
    means=returns.rolling(w,min_periods=minimum).mean()
    std=returns.rolling(w,min_periods=2).std()
    se=std/np.sqrt(count)
    center=means.mean(axis=1)
    tau=(means.var(axis=1,ddof=1)-se.pow(2).where(eligible).mean(axis=1)).clip(lower=0).fillna(0)
    weight=pd.DataFrame(np.broadcast_to(tau.to_numpy()[:,None],returns.shape),index=returns.index,columns=returns.columns)/(se.pow(2).add(tau,axis=0))
    weight=weight.replace([np.inf,-np.inf],np.nan).fillna(0)
    shrink=means.sub(center,axis=0)*weight
    shrink=shrink.add(center,axis=0).where(eligible)
    predictions={"historical_mean":means,"pooled_shrinkage":shrink}
    uncertainty={"historical_mean":std,"pooled_shrinkage":std}
    eligible_counts={"historical_mean":count,"pooled_shrinkage":count}
    market=returns.mean(axis=1)
    signals=signal_definitions(returns,market)
    y=returns.shift(-2)
    for name,rank in signals.items():
        x=rank-.5
        ok=x.notna()&y.notna()
        a=x.where(ok);b=y.where(ok)
        # Last two signal origins cannot yet have completed labels at cutoff t.
        def roll(frame):return frame.rolling(w-2,min_periods=1).sum().shift(2)
        n=roll(ok.astype(float))
        sx,sy,sxx,syy,sxy=roll(a),roll(b),roll(a.pow(2)),roll(b.pow(2)),roll(a*b)
        mx,my=sx/n,sy/n
        varx=sxx/n-mx.pow(2);vary=syy/n-my.pow(2);cov=sxy/n-mx*my
        beta=(sxy-sx*sy/n)/(sxx-sx.pow(2)/n+config["ridge"])
        raw=my+beta*(x-mx)
        valid=n.ge(minimum)&x.notna()&eligible
        predictions[name]=raw.where(valid)
        uncertainty[name]=np.sqrt((vary-2*beta*cov+beta.pow(2)*varx).clip(lower=0)).where(valid)
        eligible_counts[name]=n.where(valid)
    predictions["robust_combination"]=(.5*shrink+.5*predictions["signal_reversal3"])
    uncertainty["robust_combination"]=uncertainty["signal_reversal3"]
    eligible_counts["robust_combination"]=eligible_counts["signal_reversal3"]
    if set(predictions)!=set(MODELS):raise ValueError("unregistered forecast variants")
    return {m:f.clip(-config["bound"],config["bound"]) for m,f in predictions.items()},uncertainty,se,eligible_counts
