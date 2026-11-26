"""Explicit saved-forecast scoring correction; no forecast/model refitting."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime,timezone

import numpy as np
import pandas as pd

from research.nse_provenance_stage25.pipeline import sha,save,preserve
from research.nse_risk_stage2.metrics import paired_inference
from research.nse_alpha_stage1.statistics import bh_adjust


def matched_scores(predictions,config,membership_path=None):
    """Per-pair identical date/asset targets; sparse challenger is not imputed."""
    base=predictions[predictions.model=="historical_mean"].set_index(["decision_session","symbol"])
    bp=base.expected_return.unstack("symbol");target=base.target.unstack("symbol")
    pieces=[];memberships=[]
    for model in config["models"]:
        own=predictions[predictions.model==model].set_index(["decision_session","symbol"])
        p=own.expected_return.unstack("symbol").reindex_like(bp)
        uncertainty=own.training_residual_sigma_DIAGNOSTIC.unstack("symbol").reindex_like(bp)
        observed=own.target.unstack("symbol").reindex_like(bp)
        np.testing.assert_allclose(observed,target,equal_nan=True)
        common=p.notna()&bp.notna()&target.notna()
        common &= np.broadcast_to(common.sum(axis=1).ge(config["minimum_scoring_cross_section"]).to_numpy()[:,None],common.shape)
        if membership_path is not None:
            memberships.append(common.rename_axis(index="decision_session",columns="symbol").stack().rename("pair_scoring_eligible").reset_index().assign(model=model))
        f,b,y=p.where(common),bp.where(common),target.where(common)
        error=f-y;base_error=b-y
        daily=pd.DataFrame({"mse":error.pow(2).mean(axis=1),"baseline_mse_matched":base_error.pow(2).mean(axis=1),"mae":error.abs().mean(axis=1),"bias":error.mean(axis=1),"rank_ic":f.rank(axis=1).corrwith(y.rank(axis=1),axis=1),"baseline_rank_ic_matched":b.rank(axis=1).corrwith(y.rank(axis=1),axis=1),"direction_accuracy_DESCRIPTIVE":((f>0)==(y>0)).where(common).mean(axis=1),"residual_1_96sigma_coverage_DESCRIPTIVE_UNCALIBRATED":error.abs().le(1.96*uncertainty).where(common).mean(axis=1),"common_assets":common.sum(axis=1)})
        daily["model"]=model;daily["fold"]=daily.index.year
        daily["scoring_version"]="paired-coverage-v2"
        pieces.append(daily)
    if membership_path is not None:pd.concat(memberships,ignore_index=True).to_parquet(membership_path,index=False)
    return pd.concat(pieces).rename_axis("decision_session")


def inference(difference,config):
    if difference.notna().sum()<30:
        return {"mean_difference_challenger_minus_baseline":float(difference.mean()),"block_ci_low":np.nan,"block_ci_high":np.nan,"hac_standard_error":np.nan,"hac_two_sided_p":np.nan,"paired_n":int(difference.notna().sum()),"inference_status":"NOT_ESTIMABLE_FEWER_THAN_30_MATCHED_SESSIONS"}
    stat=paired_inference(difference,config)
    stat["mean_difference_challenger_minus_baseline"]=stat.pop("mean_difference_HMM_minus_baseline")
    stat["inference_status"]="ESTIMATED_CONDITIONAL_ON_MATCHED_COVERAGE"
    return stat


def run(root="."):
    from .workflow import prepare
    root=Path(root).resolve();out,config,frozen=prepare(root)
    scoring=out/"scoring_v2"
    if (scoring/"completion_receipt.json").exists():return {"status":"READ_COMPLETED_SAVED_SCORING_V2"}
    if not scoring.exists():
        scoring.mkdir()
        save(scoring/"scoring_protocol_frozen.json",{"at_utc":datetime.now(timezone.utc).isoformat(),"reason":"all-family common intersection has zero scoring rows due sparse strict volmom features; no nonempty primary scores inspected","change":"pair-specific common asset/date scoring; unchanged minimum 15 assets; no imputation, exclusions or model changes","primary_and_secondary_family":"same 12 MSE/IC comparisons; nonestimable comparisons remain explicit and reserve multiplicity slots","no_new_forecast_fits":True,"forecasts_sha256":sha(out/"PROVISIONAL_VENDOR_return_forecasts.parquet"),"original_completion_receipt_sha256":sha(out/"completion_receipt.json")})
        archive=scoring/"original_reports_v1";archive.mkdir()
        for p in root.glob("A3_5A_2_*.md"):shutil.copyfile(p,archive/p.name)
    saved=json.loads((scoring/"scoring_protocol_frozen.json").read_text())
    if saved["forecasts_sha256"]!=sha(out/"PROVISIONAL_VENDOR_return_forecasts.parquet"):raise RuntimeError("saved forecasts changed")
    predictions=pd.read_parquet(out/"PROVISIONAL_VENDOR_return_forecasts.parquet")
    daily=matched_scores(predictions,config,scoring/"pair_scoring_membership.parquet")
    daily.to_parquet(scoring/"daily_matched_metrics.parquet")
    metrics=["mse","baseline_mse_matched","mae","bias","rank_ic","baseline_rank_ic_matched","direction_accuracy_DESCRIPTIVE","residual_1_96sigma_coverage_DESCRIPTIVE_UNCALIBRATED","common_assets"]
    daily.groupby("model")[metrics].mean().reset_index().to_csv(scoring/"pooled_metrics.csv",index=False)
    daily.groupby(["model","fold"])[metrics].mean().reset_index().to_csv(scoring/"fold_metrics.csv",index=False)
    coverage=pd.read_csv(out/"native_and_matched_coverage.csv")
    coverage["common_scored_predictions"]=[int(daily[(daily.model==r.model)&(daily.fold==r.fold)].common_assets.sum()) for r in coverage.itertuples()]
    coverage.to_csv(scoring/"native_and_matched_coverage.csv",index=False)
    pairs=[]
    for model in config["models"][1:]:
        own=daily[daily.model==model]
        for metric,baseline in (("mse","baseline_mse_matched"),("rank_ic","baseline_rank_ic_matched")):
            delta=own[metric]-own[baseline]
            stat=inference(delta,config)
            pairs.append({"model":model,"baseline":"historical_mean_on_identical_pair_rows","metric":metric,**stat,"relative_MSE_reduction":-delta.mean()/own[baseline].mean() if metric=="mse" and own[baseline].notna().any() else np.nan,"improved_fold_count":int((delta.groupby(delta.index.year).mean()*(1 if metric=="rank_ic" else -1)>0).sum())})
    paired=pd.DataFrame(pairs)
    paired["BH_q_12_tests"]=bh_adjust(paired.hac_two_sided_p.fillna(1))
    paired.loc[paired.hac_two_sided_p.isna(),"BH_q_12_tests"]=np.nan
    paired.to_csv(scoring/"paired_comparisons.csv",index=False)
    registry={"schema_version":"a352-scoring-v2","status":"COMPLETED_SAVED_FORECASTS_ONLY","definition":"pair-specific identical-date/asset scoring, no change to model forecasts or source qualification","reserved_tests":12,"estimable_tests":int(paired.hac_two_sided_p.notna().sum()),"nonestimable_comparisons":paired.loc[paired.hac_two_sided_p.isna(),["model","metric","paired_n","inference_status"]].to_dict("records"),"forecast_model_fits_added":0,"prior_v1_retained":True}
    save(scoring/"registry.json",registry)
    cmd=[sys.executable,"-m","pytest","-q"]
    result=subprocess.run(cmd,cwd=root,capture_output=True,text=True)
    log=result.stdout+result.stderr;(scoring/"python_tests.log").write_text(log)
    if result.returncode:raise RuntimeError("scoring validation failed")
    validation=json.loads((out/"validation_receipt.json").read_text())
    validation["tests"][0]={"name":"python_tests_with_scoring_correction","command":cmd,"exit_code":result.returncode,"summary":[s for s in log.splitlines() if " passed" in s]}
    validation["code_sha256"]={str(p.relative_to(root)):sha(p) for p in (root/"research/nse_exploratory_a352").rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    validation["runner_sha256"]=sha(root/"run_nse_exploratory.py")
    save(scoring/"validation_receipt.json",validation)
    gate=json.loads((out/"data_audit_gate.json").read_text())
    from .reporting import reports
    reports(root,out,gate,config,validation)
    if saved["forecasts_sha256"]!=sha(out/"PROVISIONAL_VENDOR_return_forecasts.parquet"):raise RuntimeError("scoring changed forecasts")
    save(scoring/"completion_receipt.json",{"original_forecasts_sha256_unchanged":saved["forecasts_sha256"],"protected_files_unchanged":preserve(root,frozen["before"]),"output_sha256":{p.name:sha(p) for p in scoring.iterdir() if p.is_file()},"report_sha256":{p.name:sha(p) for p in root.glob("A3_5A_2_*.md")},"no_refits":True})
    return {"status":"SAVED_FORECAST_SCORING_CORRECTED_NO_REFITS","estimable_tests":registry["estimable_tests"]}
