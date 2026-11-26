"""Fixed bounded development research; no HMM, trades, returns path or PnL."""
import io
import json
from pathlib import Path
import numpy as np
import pandas as pd
from research.nse_forecast_a35.return_forecasts import forecast
from .calendar import clock
from research.nse_data_recovery.controls import digest,json_new,write_new
from research.nse_data_recovery.audit import csv_new
from . import CAPABILITY,LABEL
from .download import OUT,DATA
from .data import FreeSourceStore,parquet_new
from .numerics import estimate,target_weights


def evaluate_predictions(predictions):
    """One identical scoring asset/date intersection across the THREE models."""
    valid=predictions[predictions.eligible&predictions.target.notna()&predictions.expected_return.notna()]
    counts=valid.groupby(["decision_session","symbol"]).model.nunique()
    keys=counts[counts==3].index
    selected=valid.set_index(["decision_session","symbol"]).loc[keys].reset_index()
    dates=selected.groupby("decision_session").symbol.nunique()
    selected=selected[selected.decision_session.isin(dates[dates>=15].index)]
    scores=[]
    for (date,model),d in selected.groupby(["decision_session","model"]):
        e=d.expected_return-d.target
        ic=d.expected_return.rank().corr(d.target.rank()) if d.expected_return.nunique()>1 and d.target.nunique()>1 else np.nan
        scores.append(dict(decision_session=date,model=model,fold=date.year,rows=len(d),mse=float(e.pow(2).mean()),
            mae=float(e.abs().mean()),bias=float(e.mean()),rank_ic=ic))
    return selected,pd.DataFrame(scores)


def main():
    config=json.loads((OUT/"frozen_research_protocol.json").read_text())
    # No model configuration can change silently after ingress/freeze.
    if digest(Path(__file__).parent/"protocol.json")!=config["protocol_sha256"]:raise ValueError("protocol changed")
    returns=FreeSourceStore(OUT).load_returns(capability=CAPABILITY,as_of=config["development_end"])
    sessions=clock();grid=sessions[sessions>=pd.Timestamp(config["evaluation_start"])][::config["decision_stride_sessions"]]
    grid=grid[grid<sessions[-1]]
    predictions=[];covdiags=[];covloss=[];risk_skips=[];matrices={};last=None
    for date in grid:
        pos=sessions.get_loc(date);target_date=sessions[pos+1];cutoff=sessions[pos-1]
        own=[]
        for model in config["models"]:
            f=forecast(returns,date,sessions,model,window=config["window"],minimum=config["minimum"],ridge=config["ridge"],bound=config["bound"])
            f["target"]=[returns.at[target_date,s] for s in f.symbol]
            f["label"]=LABEL;f["input_capability"]=CAPABILITY;own.append(f);predictions.append(f)
        history=returns.loc[:cutoff].tail(config["covariance_training_slots"])
        # Eligibility depends ONLY on information through cutoff, never target.
        assets=history.columns[history.count()>=config["minimum"]].tolist()
        h=history[assets].dropna()
        if len(h)<config["covariance_min_synchronous_rows"] or len(assets)<config["covariance_min_assets"]:
            risk_skips.append(dict(decision_session=str(date.date()),synchronous_rows=len(h),assets=len(assets),reason="INSUFFICIENT_MATCHED_TRAINING_DATA"));continue
        innovation=returns.loc[target_date,assets]-h.mean()
        realized_ok=innovation.notna().all()
        basket=np.full(len(assets),1/len(assets))
        covariance_by_method={}
        for method in config["covariance_estimators"]:
            c,diag=estimate(h.to_numpy(),method,config["ewma_decay"])
            covariance_by_method[method]=c
            key=f"{date.strftime('%Y%m%d')}_{method}";matrices[key]=c
            covdiags.append(dict(diag,decision_session=str(date.date()),information_through=str(cutoff.date()),
                training_start=str(h.index.min().date()),training_end=str(h.index.max().date()),forecast_session=str(target_date.date()),
                matrix_key=key,assets_order=json.dumps(assets),label=LABEL))
            if realized_ok:
                x=innovation.to_numpy();v=float(basket@c@basket);y=float((basket@x)**2)
                covloss.append(dict(decision_session=date,method=method,fold=date.year,assets=len(assets),training_rows=len(h),
                    forecast_variance=v,realized_squared_innovation=y,qlike=float(np.log(v)+y/v),
                    matrix_frobenius_innovation_loss=float(np.square(c-np.outer(x,x)).sum()),
                    risk_calibration_ratio=y/v,label=LABEL))
        mu=next(x for x in own if x.model.iloc[0]=="pooled_shrinkage").set_index("symbol").expected_return.reindex(assets)
        if mu.notna().all():last=(date,cutoff,assets,mu.to_numpy(),covariance_by_method["ledoit_wolf"])
        print("research",str(date.date()),"training",len(h),"risk_label",bool(realized_ok),flush=True)
    allf=pd.concat(predictions,ignore_index=True)
    parquet_new(DATA/"research/return_forecasts.parquet",allf)
    selected,score=evaluate_predictions(allf)
    parquet_new(DATA/"research/matched_forecast_predictions.parquet",selected)
    csv_new(OUT/"forecast_date_metrics.csv",score.to_dict("records"))
    metrics=score.groupby("model").agg(scored_dates=("mse","size"),scored_observations=("rows","sum"),mse=("mse","mean"),mae=("mae","mean"),bias=("bias","mean"),rank_ic=("rank_ic","mean")).reset_index()
    csv_new(OUT/"forecast_summary.csv",metrics.to_dict("records"))
    csv_new(OUT/"forecast_fold_metrics.csv",score.groupby(["model","fold"])[["mse","mae","bias","rank_ic"]].mean().reset_index().to_dict("records"))
    covframe=pd.DataFrame(covdiags)
    csv_new(OUT/"covariance_diagnostics.csv",covdiags)
    if matrices:
        b=io.BytesIO();np.savez_compressed(b,**matrices);write_new(DATA/"research/covariance_forecasts.npz",b.getvalue())
    losses=pd.DataFrame(covloss)
    if len(losses):
        csv_new(OUT/"covariance_date_losses.csv",losses.to_dict("records"))
        summary=losses.groupby("method").agg(scored_dates=("qlike","size"),mean_qlike=("qlike","mean"),
            matrix_innovation_loss=("matrix_frobenius_innovation_loss","mean"),risk_calibration=("risk_calibration_ratio","mean")).reset_index()
        csv_new(OUT/"covariance_summary.csv",summary.to_dict("records"))
        csv_new(OUT/"covariance_fold_losses.csv",losses.groupby(["method","fold"])[["qlike","risk_calibration_ratio"]].mean().reset_index().to_dict("records"))
    json_new(OUT/"risk_skips.json",risk_skips)
    allocation_rows=[];allocation_diags=[]
    if last:
        date,cutoff,assets,mu,c=last
        for method in config["allocation_estimators"]:
            w,diag=target_weights(mu,c,method,budget=config["allocation_equity_budget"],max_weight=config["allocation_max_stock_weight"],gamma=config["allocation_risk_aversion_daily"])
            diag.update(decision_session=str(date.date()),information_through=str(cutoff.date()),label=LABEL)
            if method=="regularized_mvo":
                perturb=np.where(np.arange(len(mu))%2==0,1.,-1.)*1e-4
                w2,_=target_weights(np.clip(mu+perturb,-.02,.02),c,method,budget=.9,max_weight=.1,gamma=10.)
                diag["L1_weight_sensitivity_to_fixed_1bp_daily_mu_perturbation"]=float(abs(w2-w).sum())
            allocation_diags.append(diag)
            allocation_rows.extend(dict(decision_session=str(date.date()),method=method,symbol=s,weight=float(v),label=LABEL) for s,v in zip(assets,w))
            allocation_rows.append(dict(decision_session=str(date.date()),method=method,symbol="CASH",weight=diag["cash_weight"],label=LABEL))
        csv_new(OUT/"theoretical_target_weights.csv",allocation_rows)
        json_new(OUT/"allocation_diagnostics.json",allocation_diags)
    json_new(OUT/"experiment_registry.json",dict(schema_version="free-source-direct-experiments-v1",label=LABEL,
        protocol_sha256=config["protocol_sha256"],capability=CAPABILITY,forecast_models=config["models"],
        decision_grid=[str(d.date()) for d in grid],models_attempted=len(grid)*len(config["models"]),
        covariance_estimators=config["covariance_estimators"],covariance_forecasts=len(covframe),
        risk_scoring_dates=int(losses.decision_session.nunique()) if len(losses) else 0,
        allocation_demonstrations=len(allocation_diags),historical_execution=False,pnl=False,hmm_activated=False,
        multiplicity="descriptive bounded pilot; no significance/alpha/model-promotion claim",heldout_validation="NONE; 2021-2023 development only"))
    print(metrics.to_string(index=False),flush=True)


if __name__=="__main__":main()
