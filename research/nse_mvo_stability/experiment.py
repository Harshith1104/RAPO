"""Six prespecified development cases, no outcomes used for allocation selection."""
from dataclasses import replace
import json
from pathlib import Path
import numpy as np
import pandas as pd
from research.nse_direct_a35 import CAPABILITY
from research.nse_direct_a35.data import FreeSourceStore
from research.nse_direct_a35.calendar import clock
from research.nse_direct_a35.numerics import estimate,target_weights
from research.nse_data_recovery.controls import digest,json_new
from research.nse_data_recovery.audit import csv_new
from .audit import ROOT,OUT,DIRECT,DATA,AUDIT
from .optimizer import allocate,Constraints,target_turnover,METHODS
from . import LABEL


def main():
    protocol=json.loads((OUT/"frozen_protocol.json").read_text())
    if digest(Path(__file__).parent/"protocol.json")!=protocol["protocol_sha256"]:raise ValueError("frozen protocol changed")
    returns=FreeSourceStore().load_returns(capability=CAPABILITY,as_of="2023-12-31")
    forecasts=pd.read_parquet(DATA/"research/return_forecasts.parquet")
    covmeta=pd.read_csv(DIRECT/"covariance_diagnostics.csv")
    saved=np.load(DATA/"research/covariance_forecasts.npz")
    dates=json.loads((DIRECT/"experiment_registry.json").read_text())["decision_grid"][::7]
    assert len(dates)==6
    params=Constraints();rng=np.random.default_rng(3525);prior={m:np.full(40,.9/40) for m in METHODS}
    weights=[];diags=[];sensitivity=[];legacy=[];uncert=[];attempts=[];inputcases=[]
    for date_string in dates:
        date=pd.Timestamp(date_string);pos=clock().get_loc(date);cutoff=clock()[pos-1]
        meta=covmeta[(covmeta.decision_session==date_string)&covmeta.method.eq("ledoit_wolf")].iloc[0]
        assets=json.loads(meta.assets_order)
        h=returns.loc[:cutoff,assets].tail(252)
        source=forecasts[forecasts.decision_session.eq(date)&forecasts.model.eq("historical_mean")].set_index("symbol").reindex(assets)
        mu=source.expected_return.to_numpy();se=source.mean_standard_error_IID_DIAGNOSTIC.to_numpy()
        eligible=source.eligible.to_numpy(bool)&np.isfinite(mu)&np.isfinite(se)&h.count().ge(126).to_numpy()
        if not eligible.all():raise ValueError("primary matched universe unexpectedly changed")
        c=saved[meta.matrix_key]
        np.testing.assert_allclose(c,estimate(h.dropna().to_numpy(),"ledoit_wolf")[0],rtol=1e-9,atol=1e-12)
        if not source.information_through.eq(cutoff).all():raise ValueError("mean/covariance timestamp mismatch")
        median_se=float(np.median(se));mean_spread=float(np.std(mu))
        uncert.append(dict(decision_session=date_string,mean_standard_error_median=median_se,mean_cross_sectional_std=mean_spread,
            perturbation_over_median_SE=.0001/median_se,means_with_abs_below_1_96SE=int((abs(mu)<1.96*se).sum()),
            securities=len(assets),cov_condition=float(np.linalg.cond(c)),cov_min_eigenvalue=float(np.linalg.eigvalsh(c).min()),
            projected_mean_sensitivity_bound=1/(2*params.gamma*np.linalg.eigvalsh(c).min()),label=LABEL))
        direction=np.where(np.arange(40)%2==0,1.,-1.)*.0001
        noise=rng.normal(size=40);noise-=noise.mean();noise=noise/np.std(noise)*.0001
        scaling=np.diag(1+np.where(np.arange(40)%2==0,1.,-1.)*.025)
        cnoise=scaling@c@scaling
        # Alternative assumptions are not folded into numerical-noise gates.
        alt=h.copy();hh=returns.loc[:cutoff,assets].tail(378)
        h378=hh.dropna()
        m378=hh.mean().clip(-.02,.02).to_numpy();se378=(hh.std()/np.sqrt(hh.count())).to_numpy()
        strict=h.where(h.abs()<=.01).dropna()
        variants=[
            ("mu_plus_1bp_alternating",mu+direction,c,se,eligible,params,"CORE"),
            ("mu_minus_1bp_alternating",mu-direction,c,se,eligible,params,"CORE"),
            ("mu_1bp_fixed_seed_direction",mu+noise,c,se,eligible,params,"CORE"),
            ("standard_error_plus_10pct",mu,c,se*1.1,eligible,params,"CORE"),
            ("covariance_5pct_psd_scaling",mu,cnoise,se,eligible,params,"CORE"),
            ("sample_covariance",mu,estimate(h.dropna().to_numpy(),"sample")[0],se,eligible,params,"ASSUMPTION"),
            ("ewma_covariance",mu,estimate(h.dropna().to_numpy(),"ewma")[0],se,eligible,params,"ASSUMPTION"),
            ("training_378_slots",m378,estimate(h378.to_numpy(),"ledoit_wolf")[0],se378,eligible,params,"ASSUMPTION"),
            ("exclude_lexically_last_security",mu,c,se,np.r_[eligible[:-1],False],params,"ASSUMPTION"),
            ("gamma_5",mu,c,se,eligible,replace(params,gamma=5),"ASSUMPTION"),
            ("gamma_20",mu,c,se,eligible,replace(params,gamma=20),"ASSUMPTION"),
            ("solver_ftol_1e-8",mu,c,se,eligible,replace(params,ftol=1e-8),"NUMERICAL"),
            ("exact_repeat",mu,c,se,eligible,params,"NUMERICAL")]
        if len(strict)>=126:
            variants.append(("stricter_screen_excludes_1pct_raw_returns",mu,estimate(strict.to_numpy(),"ledoit_wolf")[0],se,eligible,params,"ASSUMPTION"))
        else:
            attempts.append(dict(date=date_string,method="ALL",scenario="stricter_screen_excludes_1pct_raw_returns",status="NOT_ELIGIBLE",reason=f"only{len(strict)} synchronous rows below126; no relaxed minimum"))
        legacy_w,_=target_weights(mu,c,"regularized_mvo")
        legacy_delta=target_weights(mu+direction,c,"regularized_mvo")[0]
        pooled=forecasts[forecasts.decision_session.eq(date)&forecasts.model.eq("pooled_shrinkage")].set_index("symbol").reindex(assets).expected_return.to_numpy()
        pw,_=target_weights(pooled,c,"regularized_mvo");pw2,_=target_weights(pooled+direction,c,"regularized_mvo")
        legacy.append(dict(decision_session=date_string,historical_mu_noise_L1=float(abs(legacy_w-legacy_delta).sum()),
            original_pooled_mu_noise_L1=float(abs(pw-pw2).sum()),original_repeat_L1=float(abs(pw-target_weights(pooled,c,"regularized_mvo")[0]).sum()),
            legacy_fixed_equity=.9,label=LABEL))
        inputcases.append(dict(decision_session=date_string,information_through=str(cutoff.date()),assets=assets,
            covariance_key=meta.matrix_key,expected_return_units="decimal_simple_return_per_session",covariance_units="daily_decimal_return_squared",
            complete_rows=len(h.dropna()),source_sha256=digest(DATA/"research/return_forecasts.parquet")))
        for method in METHODS:
            p=prior[method].copy()
            try:
                base,d=allocate(mu,c,se,p,eligible,params,method=method,provenance=dict(dataset="direct-v2",information_through=str(cutoff.date())))
            except ValueError as e:
                attempts.append(dict(date=date_string,method=method,scenario="BASE",status="FAILED_NO_TARGET",reason=str(e)));continue
            attempts.append(dict(date=date_string,method=method,scenario="BASE",status="SUCCESS"))
            prior[method]=base
            diags.append(dict(d,decision_session=date_string,scenario="BASE"))
            weights.extend(dict(date=date_string,method=method,scenario="BASE",symbol=s,weight=float(v),label=LABEL) for s,v in zip(assets,base))
            weights.append(dict(date=date_string,method=method,scenario="BASE",symbol="CASH",weight=d["cash"],label=LABEL))
            for name,mx,cx,sx,ex,cfg,kind in variants:
                try:
                    w,dx=allocate(mx,cx,sx,p,ex,cfg,method=method)
                except ValueError as e:
                    attempts.append(dict(date=date_string,method=method,scenario=name,status="FAILED_NO_TARGET",reason=str(e)));continue
                attempts.append(dict(date=date_string,method=method,scenario=name,status="SUCCESS"))
                sensitivity.append(dict(date=date_string,method=method,scenario=name,category=kind,
                    max_absolute_weight_change=float(abs(w-base).max()),L1_stock_distance=float(abs(w-base).sum()),
                    hypothetical_stock_cash_turnover=target_turnover(w,base),equity=dx["equity"],cash=dx["cash"],
                    variance_under_same_primary_covariance=float(w@c@w),effective_holdings=dx["effective_holdings"],
                    normalized_stock_hhi=dx["normalized_stock_hhi"],constraint_violation=dx["constraint_violation"],
                    active_bound_symmetric_difference=len(set(d["active_bound_indices"])^set(dx["active_bound_indices"])),
                    source_assumption_changed=kind=="ASSUMPTION",label=LABEL))
            print(date_string,method,"equity",round(d["equity"],4),"done",flush=True)
        # Persist each case separately, no overwrites and no selective omission.
        json_new(OUT/f"case_{date_string}.json",dict(input=inputcases[-1],attempted_so_far=len(attempts),label=LABEL))
    csv_new(OUT/"target_weights.csv",weights)
    csv_new(OUT/"solver_diagnostics.csv",[{k:json.dumps(v) if isinstance(v,(list,dict)) else v for k,v in d.items()} for d in diags])
    csv_new(OUT/"weight_perturbations.csv",sensitivity)
    csv_new(OUT/"legacy_sensitivity.csv",legacy)
    csv_new(OUT/"forecast_uncertainty.csv",uncert)
    json_new(OUT/"attempt_registry.json",dict(schema_version="a35c-registry-v1",attempts=attempts,label=LABEL,
        protocol_sha256=protocol["protocol_sha256"],case_inputs=inputcases,hmm=False,PnL=False,new_mean_fits=False,
        no_target_on_failure=True,selection_uses_realized_returns=False))
    print("Completed",len(diags),"base allocations",len(sensitivity),"sensitivity comparisons",flush=True)


if __name__=="__main__":main()
