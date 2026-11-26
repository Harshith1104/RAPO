from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import sys

import pandas as pd

from research.nse_price_stage25c.verification import FILES,archive_check
from research.nse_provenance_stage25.pipeline import sha,save,preserve,official_url
from research.nse_manual_bhavcopy.parser import PILOTS
from .bridge import pilot_sessions

OUT="outputs/nse_a3_5a_1/v1"
PREFIX="A3_5A_1_"


def inventory(root):
    paths=[]
    for directory in ("research","research_pipeline","research_data","outputs","src","tests","hft_engine"):
        for p in (root/directory).rglob("*"):
            if not p.is_file() or "__pycache__" in p.parts or any(x.startswith("build") for x in p.parts):continue
            if "nse_return_bridge" in p.parts or "nse_a3_5a_1" in p.parts:continue
            paths.append(p)
    paths.extend(p for p in root.iterdir() if p.is_file() and not p.name.startswith((PREFIX,"run_nse_return_bridge")))
    return {str(p.relative_to(root)):sha(p) for p in sorted(set(paths))}


def run(root="."):
    root=Path(root).resolve();out=root/OUT
    if not out.exists():
        before=inventory(root);out.mkdir(parents=True)
        save(out/"protected_inventory.json",{"before":before,"at_utc":datetime.now(timezone.utc).isoformat()})
    before=json.loads((out/"protected_inventory.json").read_text())["before"];preserve(root,before)
    if (out/"completion_receipt.json").exists():return {"status":"READ_COMPLETED_BRIDGE_NO_FORECASTS"}
    sources=[];prices=[]
    for name,(session,h) in FILES.items():
        p=root/name;parsed,inspection=archive_check(p,h,session)
        sources.append({"path":str(p),"sha256":h,"session":session,"inspection":inspection,"origin_scope":"user-identified official NSE file, prior pinned hash; independent download timestamp not asserted","source_reference":"A3_4_STAGE2_5C_CERTIFICATION_MANIFEST.json"})
        prices.extend({**q,"date":session,"source_sha256":h,"scope":"exchange unadjusted reference observation; no fill or analytical-return capability"} for q in parsed["pilot_rows"])
    pd.DataFrame(prices).to_parquet(out/"exchange_unadjusted_reference_prices.parquet",index=False)
    sessions=pilot_sessions();have={s["session"] for s in sources}
    plan=[{"session":str(s.date()),"filename":official_url(s).split("/")[-1],"candidate_official_url":official_url(s),"local_status":"EXISTING_HASH_VERIFIED_REFERENCE" if str(s.date()) in have else "MISSING_ORIGINAL_ARCHIVE","publication_convention":"next canonical session close, or later known source release/ingestion"} for s in sessions]
    save(out/"required_sessions.json",plan)
    records=[]
    for previous,current in zip(sessions[:-1],sessions[1:]):
        a,b=str(previous.date()),str(current.date())
        for symbol in PILOTS:
            missing=[d for d in (a,b) if d not in have]
            records.append({"symbol":symbol,"date":b,"previous_trading_session":a,"status":"UNVERIFIED","capabilities":[],"split_bonus_adjusted_price_return":None,"dividend_entitlement_total_return":None,"missing_endpoint_sessions":missing,"action_review_status":"MISSING_COMPLETE_INDEPENDENT_EVENT_IDENTITY_COVERAGE","reason":"no authentic adjacent pair and complete action coverage; PREVCLOSE not substituted for a second independently read close","source_hashes_available":[s["sha256"] for s in sources if s["session"] in (a,b)],"audit_status":"BLOCKED_NO_NUMERIC_RETURN_COMPUTED","publication_availability_convention":"not before next canonical session close; actual historical vintage unverified"})
    manifest={"schema_version":"a35a1-return-bridge-v1","review_date":"2026-10-22","pilot_sessions":len(sessions),"potential_adjacent_pairs":len(sessions)-1,"potential_five_stock_observations":len(records),"existing_pilot_sessions":sum(r["local_status"].startswith("EXISTING") for r in plan),"missing_pilot_archives":sum(r["local_status"].startswith("MISSING") for r in plan),"authentic_adjacent_pairs_present":0,"verified_price_return_count":0,"verified_total_return_count":0,"status":"BLOCKED_EVIDENCE_MISSING","original_sources":sources,"observations":records,"historical_forecasting":"NOT_RUN_INSUFFICIENT_VERIFIED_SAMPLE","old_gate_logic_changed":False,"network_quote_requests":0,"holiday_reference":"https://nsearchives.nseindia.com/content/circulars/CMPT57296.pdf","holiday_scope":"NSE Clearing circular cross-refers CMTR57285; revised 29-Jun-2023 holiday, 28-Jun trading retained"}
    save(out/"verified_return_manifest.json",manifest);save(root/(PREFIX+"VERIFIED_RETURN_MANIFEST.json"),manifest)
    for name in ("split_bonus_adjusted_price_returns_EMPTY","dividend_entitlement_total_returns_EMPTY"):
        pd.DataFrame(columns=["symbol","date","previous_trading_session","daily_return","capability","source_hashes","publication_convention"]).to_parquet(out/(name+".parquet"),index=False)
    # Vendor references remain the original archived product, not converted here.
    save(out/"vendor_reference_pointer.json",{"path":"outputs/nse_a3_4_stage2_5d/v1/vendor_reference_diagnostics.parquet","sha256":sha(root/"outputs/nse_a3_4_stage2_5d/v1/vendor_reference_diagnostics.parquet"),"scope":"vendor-provided adjusted/base/raw reference values only; not independently certified returns"})
    tests=[]
    for name,cmd in [("python_tests",[sys.executable,"-m","pytest","-q"]),("cpp_build",["cmake","--build","hft_engine/build-release","-j2"]),("cpp_tests",["ctest","--test-dir","hft_engine/build-release","--output-on-failure"])]:
        stem=name;n=1
        while (out/(stem+".log")).exists():n+=1;stem=f"{name}_attempt{n}"
        r=subprocess.run(cmd,cwd=root,capture_output=True,text=True);log=r.stdout+r.stderr;(out/(stem+".log")).write_text(log)
        tests.append({"name":stem,"command":cmd,"exit_code":r.returncode,"summary":[line for line in log.splitlines() if " passed" in line or "tests passed" in line]});save(out/"test_results.json",tests)
        if r.returncode:raise RuntimeError(f"{stem} failed")
    validation={"tests":tests,"protected_files_unchanged":preserve(root,before),"code_sha256":{str(p.relative_to(root)):sha(p) for p in (root/"research/nse_return_bridge").rglob("*") if p.is_file() and "__pycache__" not in p.parts},"runner_sha256":sha(root/"run_nse_return_bridge.py")}
    save(out/"validation_receipt.json",validation)
    from .reporting import reports
    reports(root,out,manifest,plan,validation)
    save(out/"completion_receipt.json",{"output_sha256":{p.name:sha(p) for p in out.iterdir() if p.is_file()},"report_sha256":{p.name:sha(p) for p in root.glob(PREFIX+"*")},"protected_files_unchanged":preserve(root,before),"historical_forecasting":"NOT_RUN"})
    return {k:manifest[k] for k in ("pilot_sessions","missing_pilot_archives","authentic_adjacent_pairs_present","verified_price_return_count","verified_total_return_count","historical_forecasting")}
