from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import sys

import pandas as pd

from research.nse_recovery_stage25d.batch import read_source,provenance,merge
from research.nse_manual_bhavcopy.importer import vendor_comparison
from research.nse_provenance_stage25.pipeline import sha,save,preserve,clock
from .acquire import fetch_small

OUT="outputs/nse_a3_4_stage2_5e/v1"
PREFIX="A3_4_STAGE2_5E_"


def inventory(root):
    paths=[]
    for name in ("research","research_pipeline","research_data","outputs","src","tests","hft_engine"):
        for p in (root/name).rglob("*"):
            if not p.is_file() or "__pycache__" in p.parts or any(x.startswith("build") for x in p.parts):
                continue
            rel=p.relative_to(root)
            if "nse_acquisition_stage25e" in rel.parts or "nse_a3_4_stage2_5e" in rel.parts:
                continue
            paths.append(p)
    paths.extend(p for p in root.iterdir() if p.is_file() and not p.name.startswith((PREFIX,"run_nse_stage25e")))
    return {str(p.relative_to(root)):sha(p) for p in sorted(set(paths))}


def planned_inputs(root):
    prior=root/"outputs/nse_a3_4_stage2_5d/v1/acquisition_plan.json"
    plan=json.loads(prior.read_text())["archives"]
    if len(plan)!=16 or len({r["session"] for r in plan})!=16:
        raise ValueError("prior 16-date registry invalid")
    for item in plan:
        name=item["candidate_official_url"].split("/")[-1]
        possible=[root/name,root/"research_data/manual_nse_bhavcopy"/name]
        paths=[p for p in possible if p.is_file()]
        # Different archives for the same target cannot be silently selected.
        if len({sha(p) for p in paths})>1:
            raise ValueError("conflicting local archives for one selected date")
        item["local_path"]=str(paths[0]) if paths else None
    return plan


def run(root="."):
    root=Path(root).resolve();out=root/OUT
    if not out.exists():
        before=inventory(root);out.mkdir(parents=True)
        save(out/"protected_inventory.json",{"before":before,"created_at_utc":datetime.now(timezone.utc).isoformat()})
    before=json.loads((out/"protected_inventory.json").read_text())["before"]
    preserve(root,before)
    if (out/"completion_receipt.json").exists():
        return {"status":"READ_COMPLETED_BOUNDED_ACQUISITION_NO_REQUESTS"}
    sessions=clock()
    if (out/"acquisition_receipt.json").exists():
        receipt=json.loads((out/"acquisition_receipt.json").read_text())
        if len(receipt["records"])!=16:
            raise RuntimeError("interrupted receipt; stop for explicit audit, never repeat network requests")
        acquisitions=receipt["records"]
    else:
        acquisitions=fetch_small(planned_inputs(root),out,sessions)
    imports=[];new_rows=[];comparisons=[];rejected=set();verified=set()
    for item in acquisitions:
        path=item.get("saved_path") or item.get("local_path")
        if not path:
            continue
        try:
            path=Path(path);parsed=read_source(path,sessions);proof=provenance(path,parsed,root)
            if not proof["accepted"]:
                raise ValueError("insufficient source provenance")
            verified.add(parsed["session"])
            imports.append({"path":str(path),"sha256":sha(path),"session":parsed["session"],"schema":parsed["schema"],"provenance":proof,"status":"REFERENCE_VERIFIED_WITH_RECORDED_ORIGIN_SCOPE"})
            for quote in parsed["pilot_rows"]:
                comp=vendor_comparison(root,quote["symbol"],parsed["session"],quote)
                comparisons.append({"symbol":quote["symbol"],"date":parsed["session"],"reference_ohlc":{f:quote[f] for f in ("open","high","low","close")},"reference_volume":quote["volume"],"source_sha256":sha(path),"comparison":comp})
                new_rows.append({**quote,"date":parsed["session"],"official_reference_price_verified":True,"reference_authenticity_scope":proof["scope"],"adjusted_analytical_return_verified":False,"corporate_action_reconciliation_pending":not comp.get("price_match",False),"state":"OFFICIAL_REFERENCE_PRICE_VERIFIED" if comp.get("price_match",False) else "CORPORATE_ACTION_RECONCILIATION_PENDING","execution_fill_verified":False,"source_sha256":sha(path),"source_path":str(path),"source_url":proof["source_url"],"download_date":proof["download_date"],"schema":parsed["schema"],"certification_scope":"exact evidence-bound reference only; neither fill nor full-history capability","dataset_version":"stage25e-v1"})
        except Exception as exc:
            rejected.add(item["session"])
            imports.append({"path":str(path),"session":item["session"],"status":"REJECTED","error":f"{type(exc).__name__}: {exc}"})
    prior_path=root/"outputs/nse_a3_4_stage2_5d/v1/exchange_reference_panel.parquet"
    old=pd.read_parquet(prior_path)
    old_rows=old.to_dict("records")
    for r in old_rows:
        if not isinstance(r.get("corroborating_sha256"),list):
            r.pop("corroborating_sha256",None)
    combined=merge(old_rows,new_rows) # conflicts abort; no silent overwrite
    panel=pd.DataFrame(combined).sort_values(["date","symbol"]).reset_index(drop=True)
    panel["dataset_version"]="stage25e-v1"
    panel.to_parquet(out/"exchange_reference_panel.parquet",index=False)
    panel.to_csv(out/"reference_catalogue.csv",index=False)
    save(out/"source_manifest.json",imports)
    save(out/"price_reconciliation.json",comparisons)
    old_sources=json.loads((root/"outputs/nse_a3_4_stage2_5d/v1/source_manifest.json").read_text())
    accepted_sources=[{"path":s["path"],"sha256":s["sha256"],"provenance":s["provenance"]} for s in old_sources if s["status"]=="VALIDATED"]
    accepted_sources += [s for s in imports if s["status"]!="REJECTED"]
    save(out/"panel_source_evidence.json",accepted_sources)
    have=set(panel.date)
    missing_plan=sorted({x["session"] for x in acquisitions}-verified)
    missing_full=[str(s.date()) for s in sessions if str(s.date()) not in have]
    downloaded=[x for x in acquisitions if x["acquisition_status"]=="DOWNLOADED_PARSED_AND_HASH_VERIFIED"]
    summary={"selected_sessions":16,"already_local_sessions":len({x["session"] for x in acquisitions if x.get("local_path")}),"new_sessions_acquired":len(downloaded),"verified_selected_sessions":len(verified),"rejected_present_sessions":len(rejected),"request_failures":sum(x["acquisition_status"]=="ATTEMPT_FAILED_NO_VERIFIED_ARCHIVE" for x in acquisitions),"archive_requests_attempted":sum("retrieval_started_utc" in x for x in acquisitions),"selected_sessions_missing":len(missing_plan),"selected_missing_dates":missing_plan,"new_reference_records":len(panel)-len(old),"total_reference_records":len(panel),"panel_sessions":len(have),"canonical_sessions":len(sessions),"full_period_archives_missing":len(missing_full),"historical_execution":"BLOCKED","prior_panel_sha256":sha(prior_path),"provenance_scope":"Old user-identified sources retain limited reference origin scope, not independent download authentication; no status upgrade by reimport"}
    save(out/"summary.json",summary)
    pd.DataFrame({"session":missing_full,"state":"UNVERIFIED_NO_SOURCE_ARCHIVE"}).to_csv(out/"full_period_missing_sessions.csv",index=False)
    tests=[]
    for name,cmd in [("python_tests",[sys.executable,"-m","pytest","-q"]),("cpp_build",["cmake","--build","hft_engine/build-release","-j2"]),("cpp_tests",["ctest","--test-dir","hft_engine/build-release","--output-on-failure"])]:
        stem=name;n=1
        while (out/(stem+".log")).exists():
            n+=1;stem=f"{name}_attempt{n}"
        result=subprocess.run(cmd,cwd=root,capture_output=True,text=True);log=result.stdout+result.stderr
        (out/(stem+".log")).write_text(log)
        tests.append({"name":stem,"command":cmd,"exit_code":result.returncode,"summary":[line for line in log.splitlines() if " passed" in line or "tests passed" in line]})
        save(out/"test_results.json",tests)
        if result.returncode:
            raise RuntimeError(f"{stem} failed")
    validation={"tests":tests,"protected_files_unchanged":preserve(root,before),"code_sha256":{str(p.relative_to(root)):sha(p) for p in (root/"research/nse_acquisition_stage25e").rglob("*") if p.is_file() and "__pycache__" not in p.parts},"runner_sha256":sha(root/"run_nse_stage25e.py")}
    save(out/"validation_receipt.json",validation)
    from .reporting import reports
    reports(root,out,summary,acquisitions,comparisons,validation)
    save(out/"completion_receipt.json",{"completed_at_utc":datetime.now(timezone.utc).isoformat(),"output_sha256":{p.name:sha(p) for p in out.iterdir() if p.is_file()},"report_sha256":{p.name:sha(p) for p in root.glob(PREFIX+"*")},"protected_files_unchanged":preserve(root,before),"historical_execution":"BLOCKED"})
    return summary
