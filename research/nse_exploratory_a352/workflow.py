from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pandas as pd

from research.nse_provenance_stage25.pipeline import sha,save,preserve
from research.nse_alpha_stage1.statistics import bh_adjust
from research.nse_risk_stage2.metrics import paired_inference
from . import CAPABILITY,LABEL
from .data import audit_data
from .forecasts import forecast_grid

OUT="outputs/nse_a3_5a_2/v1"
PREFIX="A3_5A_2_"


def inventory(root):
    paths=[]
    for name in ("research","research_pipeline","research_data","outputs","src","tests","hft_engine"):
        for p in (root/name).rglob("*"):
            if not p.is_file() or "__pycache__" in p.parts or any(x.startswith("build") for x in p.parts):continue
            if "nse_exploratory_a352" in p.parts or "nse_a3_5a_2" in p.parts:continue
            paths.append(p)
    paths.extend(p for p in root.iterdir() if p.is_file() and not p.name.startswith((PREFIX,"run_nse_exploratory")))
    return {str(p.relative_to(root)):sha(p) for p in sorted(set(paths))}


def prepare(root):
    out=root/OUT;path=root/"research/nse_exploratory_a352/protocol.json"
    config=json.loads(path.read_text())
    if not out.exists():
        before=inventory(root);out.mkdir(parents=True)
        save(out/"frozen_protocol.json",{"at_utc":datetime.now(timezone.utc).isoformat(),"protocol":config,"protocol_sha256":sha(path),"before":before})
    frozen=json.loads((out/"frozen_protocol.json").read_text())
    preserve(root,frozen["before"])
    if frozen["protocol_sha256"]!=sha(path):raise RuntimeError("frozen protocol modified")
    return out,config,frozen


def run(root=".",audit_only=False):
    root=Path(root).resolve();out,config,frozen=prepare(root)
    if (out/"completion_receipt.json").exists():return {"status":"READ_COMPLETED_STUDY_NO_RERUN"}
    if not (out/"data_audit_gate.json").exists():
        returns,diag,flags,sources,gate=audit_data(root,config)
        diag.to_csv(out/"per_symbol_data_audit.csv",index=False)
        flags.to_parquet(out/"return_quality_flags.parquet")
        save(out/"input_sources.json",sources)
        if gate["audit_pass"]:
            returns[gate["eligible_assets"]].to_parquet(out/"exploratory_returns.parquet")
            gate["dataset_sha256"]=sha(out/"exploratory_returns.parquet")
        save(out/"data_audit_gate.json",gate)
    gate=json.loads((out/"data_audit_gate.json").read_text())
    if audit_only:return gate
    if gate["audit_pass"]:
        if (out/"experiment_registry.json").exists():raise RuntimeError("existing trial registry: fail closed, no silent trial rerun")
        mechanics=subprocess.run([sys.executable,"-m","pytest","research/nse_exploratory_a352/tests","-q"],cwd=root,capture_output=True,text=True)
        (out/"pre_experiment_tests.log").write_text(mechanics.stdout+mechanics.stderr)
        if mechanics.returncode:raise RuntimeError("pre-experiment mechanics failed")
        registry={"schema_version":"a352-trials-v1","status":"RUNNING","protocol_sha256":frozen["protocol_sha256"],"capability":CAPABILITY,"label":LABEL,"trials":[{"model":m,"fold":year,"status":"PLANNED"} for year in config["fold_years"] for m in config["models"]],"hyperparameter_selection":"NONE","paired_tests":12,"independent_return_certification":False}
        save(out/"experiment_registry.json",registry)
        r=pd.read_parquet(out/"exploratory_returns.parquet")
        if sha(out/"exploratory_returns.parquet")!=gate["dataset_sha256"]:raise RuntimeError("audited data changed")
        predictions,uncertainty,se,counts=forecast_grid(r,config)
        # Label for cutoff s, information s, decision s+1, target return s+2.
        target=r.shift(-2)
        decision=pd.Series(r.index,index=r.index).shift(-1)
        forecast_date=pd.Series(r.index,index=r.index).shift(-2)
        pieces=[];daily=[];native=[];common_records=[]
        for year in config["fold_years"]:
            origin=(decision.dt.year==year)&(forecast_date.dt.year==year)
            universe=target.notna()
            for p in predictions.values():universe &= p.notna()
            universe &= np.broadcast_to(origin.to_numpy()[:,None],r.shape)
            universe &= np.broadcast_to(universe.sum(axis=1).ge(config["minimum_scoring_cross_section"]).to_numpy()[:,None],r.shape)
            common_n=universe.sum(axis=1)
            for m in config["models"]:
                p=predictions[m]
                native.append({"fold":year,"model":m,"native_predictions":int((p.notna()&np.broadcast_to(origin.to_numpy()[:,None],r.shape)).to_numpy().sum()),"common_scored_predictions":int(universe.to_numpy().sum())})
                f=p.where(universe);y=target.where(universe);e=f-y
                score=pd.DataFrame({"mse":e.pow(2).mean(axis=1),"mae":e.abs().mean(axis=1),"bias":e.mean(axis=1),"rank_ic":f.rank(axis=1).corrwith(y.rank(axis=1),axis=1).where(common_n>=config["minimum_scoring_cross_section"]),"direction_accuracy_DESCRIPTIVE":((f>0)==(y>0)).where(universe).mean(axis=1),"residual_1_96sigma_coverage_DESCRIPTIVE_UNCALIBRATED":e.abs().le(1.96*uncertainty[m]).where(universe).mean(axis=1),"common_assets":common_n},index=r.index)
                score=score.loc[origin].assign(model=m,fold=year,label=LABEL)
                score["information_session"]=score.index
                score.index=pd.DatetimeIndex(decision.loc[score.index],name="decision_session")
                daily.append(score)
                # Export native predictions and their eligibility, not just common survivors.
                dates=r.index[origin]
                for cutoff in dates:
                    pos=r.index.get_loc(cutoff)
                    part=pd.DataFrame({"symbol":r.columns,"expected_return":p.loc[cutoff].to_numpy(),"mean_SE_IID_DIAGNOSTIC":se.loc[cutoff].to_numpy(),"training_residual_sigma_DIAGNOSTIC":uncertainty[m].loc[cutoff].to_numpy(),"calibration_or_training_count":counts[m].loc[cutoff].to_numpy(),"target":target.loc[cutoff].to_numpy(),"matched_scoring_eligible":universe.loc[cutoff].to_numpy()})
                    part["information_through"]=cutoff;part["decision_session"]=decision.loc[cutoff];part["forecast_session"]=forecast_date.loc[cutoff]
                    part["training_start"]=r.index[max(0,pos-config["window"]+1)]
                    part["training_end"]=cutoff;part["latest_permitted_calibration_label_end"]=cutoff
                    part["model"]=m;part["fold"]=year;part["capability"]=CAPABILITY;part["label"]=LABEL
                    part["units"]="decimal_simple_return_per_session";part["version"]="a352-v1"
                    pieces.append(part)
            common_records.append({"fold":year,"candidate_origins":int(origin.sum()),"matched_stock_origins":int(universe.to_numpy().sum()),"mean_common_assets":float(common_n[origin].mean())})
        forecast_table=pd.concat(pieces,ignore_index=True)
        forecast_table.to_parquet(out/"PROVISIONAL_VENDOR_return_forecasts.parquet",index=False)
        daily=pd.concat(daily).rename_axis("decision_session")
        daily.to_parquet(out/"daily_matched_metrics.parquet")
        pd.DataFrame(native).to_csv(out/"native_and_matched_coverage.csv",index=False)
        pd.DataFrame(common_records).to_csv(out/"common_origin_coverage.csv",index=False)
        metrics=["mse","mae","bias","rank_ic","direction_accuracy_DESCRIPTIVE","residual_1_96sigma_coverage_DESCRIPTIVE_UNCALIBRATED","common_assets"]
        fold=daily.groupby(["model","fold"])[metrics].mean().reset_index();fold.to_csv(out/"fold_metrics.csv",index=False)
        pooled=daily.groupby("model")[metrics].mean().reset_index();pooled.to_csv(out/"pooled_metrics.csv",index=False)
        paired=[]
        baseline=daily[daily.model=="historical_mean"]
        for model in config["models"][1:]:
            own=daily[daily.model==model]
            for metric in ("mse","rank_ic"):
                diff=own[metric]-baseline[metric]
                stat=paired_inference(diff,config)
                stat["mean_difference_challenger_minus_baseline"]=stat.pop("mean_difference_HMM_minus_baseline")
                base=baseline[metric].mean()
                paired.append({"model":model,"baseline":"historical_mean","metric":metric,**stat,"relative_MSE_reduction":-diff.mean()/base if metric=="mse" else None,"improved_fold_count":int((diff.groupby(diff.index.year).mean()*(1 if metric=="rank_ic" else -1)>0).sum())})
        pairs=pd.DataFrame(paired);pairs["BH_q_12_tests"]=bh_adjust(pairs.hac_two_sided_p)
        pairs.to_csv(out/"paired_comparisons.csv",index=False)
        for t in registry["trials"]:t["status"]="COMPLETED_PROVISIONAL_VENDOR_ONLY"
        registry["status"]="COMPLETED";save(out/"experiment_registry.json",registry)
    else:
        save(out/"experiment_registry.json",{"status":"NOT_RUN_AUDIT_FAILED","trials":[],"capability_granted":None})
    tests=[]
    for name,cmd in [("python_tests",[sys.executable,"-m","pytest","-q"]),("cpp_build",["cmake","--build","hft_engine/build-release","-j2"]),("cpp_tests",["ctest","--test-dir","hft_engine/build-release","--output-on-failure"])]:
        result=subprocess.run(cmd,cwd=root,capture_output=True,text=True);log=result.stdout+result.stderr
        (out/(name+".log")).write_text(log)
        tests.append({"name":name,"command":cmd,"exit_code":result.returncode,"summary":[l for l in log.splitlines() if " passed" in l or "tests passed" in l]});save(out/"test_results.json",tests)
        if result.returncode:raise RuntimeError(f"{name} failed; see retained log")
    validation={"tests":tests,"protected_files_unchanged":preserve(root,frozen["before"]),"code_sha256":{str(p.relative_to(root)):sha(p) for p in (root/"research/nse_exploratory_a352").rglob("*") if p.is_file() and "__pycache__" not in p.parts},"runner_sha256":sha(root/"run_nse_exploratory.py")}
    save(out/"validation_receipt.json",validation)
    from .reporting import reports
    reports(root,out,gate,config,validation)
    save(out/"completion_receipt.json",{"output_sha256":{p.name:sha(p) for p in out.iterdir() if p.is_file()},"report_sha256":{p.name:sha(p) for p in root.glob(PREFIX+"*")},"protected_files_unchanged":preserve(root,frozen["before"]),"strict_certification_changed":False,"historical_execution":"BLOCKED"})
    return {"audit_pass":gate["audit_pass"],"eligible_assets":gate["eligible_asset_count"],"status":"COMPLETED_PROVISIONAL_STAGE_A_ONLY"}
