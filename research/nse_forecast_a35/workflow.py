from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pandas as pd

from research.nse_provenance_stage25.pipeline import sha,save,preserve
from .gates import audit
from .return_forecasts import forecast,MODELS

OUT="outputs/nse_a3_5a/stageA_v1"


def inventory(root):
    files=[]
    for directory in ("research","research_pipeline","research_data","outputs","src","tests","hft_engine"):
        for p in (root/directory).rglob("*"):
            if not p.is_file() or "__pycache__" in p.parts or any(x.startswith("build") for x in p.parts):continue
            if "nse_forecast_a35" in p.parts or "nse_a3_5a" in p.parts:continue
            files.append(p)
    files.extend(p for p in root.iterdir() if p.is_file() and not p.name.startswith(("A3_5A_","run_nse_a35")))
    return {str(p.relative_to(root)):sha(p) for p in sorted(set(files))}


def run(root="."):
    root=Path(root).resolve();out=root/OUT
    config_path=root/"research/nse_forecast_a35/protocol.json"
    config=json.loads(config_path.read_text())
    if not out.exists():
        before=inventory(root);out.mkdir(parents=True)
        save(out/"frozen_protocol.json",{"protocol":config,"protocol_sha256":sha(config_path),"before":before,"frozen_at_utc":datetime.now(timezone.utc).isoformat()})
    frozen=json.loads((out/"frozen_protocol.json").read_text());preserve(root,frozen["before"])
    if frozen["protocol_sha256"]!=sha(config_path):raise RuntimeError("frozen protocol changed")
    if (out/"completion_receipt.json").exists():return {"status":"READ_COMPLETED_STAGE_A_INPUT_BLOCK"}
    gate=audit(root);save(out/"data_capability_audit.json",gate)
    registry={"schema_version":"a35-stageA-registry-v1","protocol_sha256":sha(config_path),"historical_trials":[],"historical_fit_count":0,"synthetic_only_definitions":list(MODELS),"synthetic_demo_count":7,"model_selection":"NONE","stages":{"A":"NUMERICAL_COMPONENTS_ONLY_HISTORICAL_INPUT_BLOCKED","B":"NOT_STARTED","C":"NOT_STARTED","D":"NOT_STARTED"},"prior_HMM_gate_E":"FAIL_UNCHANGED"}
    save(out/"experiment_registry.json",registry)
    # Data are generated, named, stored and labelled separately from real inputs.
    idx=pd.bdate_range("2019-01-01",periods=600)
    returns=pd.DataFrame(np.random.default_rng(config["seed"]).normal(.0002,.01,(600,8)),index=idx,columns=[f"SYNTHETIC_{i}" for i in range(8)])
    demo=pd.concat([forecast(returns,idx[520],idx,m).assign(research_label="SYNTHETIC_NUMERICAL_TEST_ONLY_NOT_NSE_FORECAST",input_origin="seeded Gaussian fixture; no real securities") for m in MODELS],ignore_index=True)
    demo.to_parquet(out/"SYNTHETIC_ONLY_return_forecasts.parquet",index=False)
    demo.to_csv(out/"SYNTHETIC_ONLY_return_forecasts.csv",index=False)
    # Empty real outputs prevent absent calculations being mistaken for evidence.
    demo.iloc[:0].to_parquet(out/"historical_return_forecasts_BLOCKED_EMPTY.parquet",index=False)
    save(out/"unperformed_exports.json",{"covariances":"NOT_CREATED_STAGE_B_NOT_STARTED","target_allocations":"NOT_CREATED_STAGE_C_NOT_STARTED","HMM_challenger":"NOT_CREATED_STAGE_D_NOT_STARTED","forecast_comparison_results":"NOT_RUN_NO_QUALIFIED_RETURN_INPUTS","chronological_fold_metrics":"NOT_RUN_NO_QUALIFIED_RETURN_INPUTS","hypothetical_allocations":0})
    tests=[]
    for name,cmd in [("all_python_tests",[sys.executable,"-m","pytest","-q"]),("cpp_release_build",["cmake","--build","hft_engine/build-release","-j2"]),("cpp_release_tests",["ctest","--test-dir","hft_engine/build-release","--output-on-failure"])]:
        stem=name;n=1
        while (out/(stem+".log")).exists():n+=1;stem=f"{name}_attempt{n}"
        r=subprocess.run(cmd,cwd=root,capture_output=True,text=True);log=r.stdout+r.stderr
        (out/(stem+".log")).write_text(log)
        tests.append({"name":stem,"command":cmd,"exit_code":r.returncode,"summary":[l for l in log.splitlines() if " passed" in l or "tests passed" in l]})
        save(out/"test_results.json",tests)
        if r.returncode:raise RuntimeError(f"{stem} failed; no stage advancement")
    validation={"tests":tests,"protected_files_unchanged":preserve(root,frozen["before"]),"code_sha256":{str(p.relative_to(root)):sha(p) for p in (root/"research/nse_forecast_a35").rglob("*") if p.is_file() and "__pycache__" not in p.parts},"runner_sha256":sha(root/"run_nse_a35_stageA.py"),"historical_evaluation":"NOT_RUN_INPUT_GATE_BLOCKED"}
    save(out/"validation_receipt.json",validation)
    from .reporting import reports
    reports(root,out,gate,registry,validation)
    save(out/"completion_receipt.json",{"completed_at_utc":datetime.now(timezone.utc).isoformat(),"scope":"STAGE_A_NUMERICAL_IMPLEMENTATION_ONLY_DATA_BLOCKED","protected_files_unchanged":preserve(root,frozen["before"]),"output_sha256":{p.name:sha(p) for p in out.iterdir() if p.is_file()},"report_sha256":{p.name:sha(p) for p in root.glob("A3_5A_*")}})
    return {"status":"STOPPED_AFTER_STAGE_A_INPUT_GATE","historical_trials":0,"stage_B_C_D":"NOT_STARTED"}
