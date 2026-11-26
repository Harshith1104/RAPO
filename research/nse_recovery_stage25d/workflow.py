from datetime import datetime,timezone
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

import pandas as pd

from research.nse_provenance_stage25.pipeline import sha,save,preserve,clock,official_url
from research.nse_manual_bhavcopy.importer import vendor_comparison
from research.nse_price_stage25c.verification import FILES
from .batch import read_source,provenance,merge,STATES

PREFIX="A3_4_STAGE2_5D_"


def inventory(root,version="v1"):
    result={}
    for directory in ("research","research_pipeline","research_data","outputs","src","tests","hft_engine"):
        for p in (root/directory).rglob("*"):
            if not p.is_file() or "__pycache__" in p.parts or any(x.startswith("build") for x in p.parts):
                continue
            rel=p.relative_to(root)
            if "nse_recovery_stage25d" in rel.parts or str(rel).startswith(f"outputs/nse_a3_4_stage2_5d/{version}/"):
                continue
            result[str(rel)]=sha(p)
    result.update({p.name:sha(p) for p in root.iterdir() if p.is_file() and not p.name.startswith("run_nse_stage25d") and not (version=="v1" and p.name.startswith(PREFIX))})
    return result


def run(root=".",version="v1"):
    if not re.fullmatch(r"v[1-9][0-9]*",version):
        raise ValueError("version must be v1, v2, ...; no path traversal")
    root=Path(root).resolve();out=root/"outputs/nse_a3_4_stage2_5d"/version
    if not out.exists():
        before=inventory(root,version);out.mkdir(parents=True)
        save(out/"protected_inventory.json",{"before":before,"at_utc":datetime.now(timezone.utc).isoformat()})
    before=json.loads((out/"protected_inventory.json").read_text())["before"]
    preserve(root,before)
    if (out/"completion_receipt.json").exists():
        receipt=json.loads((out/"completion_receipt.json").read_text())
        for name,h in receipt["output_sha256"].items():
            if sha(out/name)!=h:
                raise ValueError("completed dataset changed; never overwrite")
        return {"status":"READ_COMPLETED_VERSION_NO_DOWNLOADS","version":version}
    candidates=set(root.glob("cm*bhav.csv.zip"))|set(root.glob("cm*bhav.csv"))
    intake=root/"research_data/manual_nse_bhavcopy"
    if intake.exists():
        candidates.update(intake.glob("*.zip"));candidates.update(intake.glob("*.csv"))
    if len(candidates)>20:
        raise ValueError("bounded pilot limited to 20 input files; no implicit bulk import")
    sources=[];records=[];vendor_rows=[];all_incoming=[]
    sessions=clock();started=time.perf_counter()
    # Resume by source SHA + metadata SHA; cached parse never bypasses validation.
    journal=out/"import_journal.json"
    if journal.exists():
        prior=json.loads(journal.read_text())
        save(out/"prior_journal_on_resume.json",prior)
    for p in sorted(candidates):
        source={"path":str(p),"sha256":sha(p),"bytes":p.stat().st_size,"file_mtime_ns":p.stat().st_mtime_ns,"mtime_scope":"filesystem only, not publication/download proof"}
        try:
            parsed=read_source(p,sessions)
            proof=provenance(p,parsed,root)
            source.update(schema=parsed["schema"],session=parsed["session"],status="VALIDATED" if proof["accepted"] else "UNVERIFIED_PROVENANCE",provenance=proof,missing_pilots=parsed["missing_pilots"])
            if proof["accepted"]:
                for quote in parsed["pilot_rows"]:
                    comp=vendor_comparison(root,quote["symbol"],parsed["session"],quote)
                    pending=not comp.get("price_match",False)
                    row={**quote,"date":parsed["session"],"official_reference_price_verified":True,"reference_authenticity_scope":proof["scope"],"adjusted_analytical_return_verified":False,"corporate_action_reconciliation_pending":pending,"state":"CORPORATE_ACTION_RECONCILIATION_PENDING" if pending else "OFFICIAL_REFERENCE_PRICE_VERIFIED","execution_fill_verified":False,"source_sha256":source["sha256"],"source_path":str(p),"source_url":proof["source_url"],"download_date":proof["download_date"],"schema":parsed["schema"],"certification_scope":"exact user-attributed reference row only; not independent download authentication or fill certification","dataset_version":version}
                    all_incoming.append(row)
                    vendor_rows.append({"symbol":row["symbol"],"date":row["date"],"source_sha256":row["source_sha256"],"vendor_comparison":comp})
        except Exception as e:
            source.update(status="REJECTED",error=f"{type(e).__name__}: {e}")
        sources.append(source)
        save(journal,{"schema_version":"recovery-journal-v1","sources":sources,"resume_policy":"recheck all source/provenance hashes; identical records coalesce; source conflicts fail whole merge"})
    # A conflict is not quarantined away: fail atomically before any panel output.
    records=merge([],all_incoming)
    frame=pd.DataFrame(records)
    if frame.empty:
        frame=pd.DataFrame(columns=["symbol","date","series","isin","open","high","low","close","volume","source_sha256","state","official_reference_price_verified","execution_fill_verified"])
    frame.to_parquet(out/"exchange_reference_panel.parquet",index=False)
    frame.to_csv(out/"verified_price_catalogue.csv",index=False)
    save(out/"vendor_reference_comparisons.json",vendor_rows)
    # Different data products: no artificial return from the two nonadjacent dates.
    pd.DataFrame(columns=["symbol","date","adjusted_analytical_return","source_sha256","certification_scope"]).to_parquet(out/"verified_analytical_returns_EMPTY.parquet",index=False)
    vendor_flat=[]
    from research_pipeline.loader import ResearchDataStore
    store=ResearchDataStore(root/"FREE_NSE_DATA_MANIFEST.json")
    vendor_cache={}
    for r in vendor_rows:
        c=r["vendor_comparison"]
        symbol=r["symbol"]
        if symbol not in vendor_cache:
            vendor_cache[symbol]=store.load_bars(symbol,start="2017-01-01",end="2023-12-31",as_of="2023-12-31").set_index("date")
        original=vendor_cache[symbol]
        date=pd.Timestamp(r["date"])
        prices={k:float(original.loc[date,k]) for k in ("open","high","low","close","raw_open","raw_high","raw_low","raw_close","adjusted_close","volume")} if date in original.index else {}
        vendor_flat.append({"symbol":symbol,"date":r["date"],"scope":"vendor reference only; not certified execution or return series",**prices,**{k:v for k,v in c.items() if not isinstance(v,dict)}})
    pd.DataFrame(vendor_flat).to_parquet(out/"vendor_reference_diagnostics.parquet",index=False)
    save(out/"source_manifest.json",sources)
    elapsed=time.perf_counter()-started
    have=set(frame.date) if not frame.empty else set()
    missing=[str(s.date()) for s in sessions if str(s.date()) not in have]
    pd.DataFrame({"session":missing,"state":"UNVERIFIED","reason":"no admitted source archive","candidate_official_url":[official_url(s) for s in missing]}).to_csv(out/"missing_session_archives.csv",index=False)
    sample_dates=["2017-06-19","2017-06-20","2017-09-06","2017-09-07","2018-05-30","2018-05-31","2018-09-03","2018-09-04","2019-09-18","2019-09-19","2020-03-23","2022-07-27","2023-01-16","2023-06-15","2023-07-19","2023-07-20"]
    save(out/"acquisition_plan.json",{"max_archives":16,"archives":[{"session":d,"candidate_official_url":official_url(d),"status":"ALREADY_PRESENT" if d in have else "MANUAL_ACQUISITION_REQUIRED_NO_NETWORK_REQUEST_MADE","purpose":"split/bonus/demerger boundary, stress, ordinary or prior discrepancy sample; includes different years"} for d in sample_dates],"network_attempts_this_phase":0,"policy":"No repeated failed legacy-route requests; no bulk acquisition without explicit approval","prior_failure_receipt":"outputs/nse_a3_4_stage2_5/v1/official_fetch_receipt.json","copyright_review":"https://www.nseindia.com/static/nse-copyright","historical_directory":"https://www.nseindia.com/static/resources/historical-reports-capital-market-daily-monthly-archives"})
    valid_sources=[s for s in sources if s["status"]=="VALIDATED"]
    avg=sum(s["bytes"] for s in valid_sources)/len(valid_sources) if valid_sources else 100000
    coverage={"version":version,"canonical_sessions":len(sessions),"admitted_archive_sessions":len(have),"actual_existing_candidate_files":len(candidates),"valid_source_files":len(valid_sources),"missing_session_archives":len(missing),"pilot_rows":len(frame),"five_stock_expected_rows":len(sessions)*5,"forty_stock_expected_rows":len(sessions)*40,"forty_stock_certified_rows":0,"missing_archive_count_same_for_5_and_40":True,"average_local_archive_bytes":avg,"estimated_additional_archive_bytes_linear":round(avg*len(missing)),"panel_bytes_measured":(out/"exchange_reference_panel.parquet").stat().st_size,"measured_import_seconds":elapsed,"estimated_five_stock_processing_seconds_LINEAR_NOT_BENCHMARK":elapsed/max(1,len(have))*len(sessions),"free_disk_bytes":shutil.disk_usage(root).free,"states":STATES,"historical_execution":"BLOCKED","full_download_started":False}
    save(out/"coverage.json",coverage)
    tests=[]
    for name,cmd in [("python_tests",[sys.executable,"-m","pytest","-q"]),("cpp_build",["cmake","--build","hft_engine/build-release","-j2"]),("cpp_tests",["ctest","--test-dir","hft_engine/build-release","--output-on-failure"])]:
        stem=name;n=1
        while (out/(stem+".log")).exists():
            n+=1;stem=f"{name}_attempt{n}"
        r=subprocess.run(cmd,cwd=root,capture_output=True,text=True);log=r.stdout+r.stderr
        (out/(stem+".log")).write_text(log)
        tests.append({"name":stem,"exit_code":r.returncode,"command":cmd,"summary":[s for s in log.splitlines() if " passed" in s or "tests passed" in s]})
        save(out/"test_results.json",tests)
        if r.returncode:
            raise RuntimeError(f"{stem} failed")
    validation={"tests":tests,"protected_files_unchanged":preserve(root,before),"code_sha256":{str(p.relative_to(root)):sha(p) for p in (root/"research/nse_recovery_stage25d").rglob("*") if p.is_file() and "__pycache__" not in p.parts},"runner_sha256":sha(root/"run_nse_stage25d.py")}
    save(out/"validation_receipt.json",validation)
    from .reporting import reports
    reports(root,out,coverage,validation)
    save(out/"completion_receipt.json",{"version":version,"protected_files_unchanged":preserve(root,before),"output_sha256":{p.name:sha(p) for p in out.iterdir() if p.is_file()},"report_sha256":{p.name:sha(p) for p in root.glob(PREFIX+"*")},"gate":"PARTIAL_REFERENCE_ONLY_EXECUTION_BLOCKED"})
    return {"status":"COMPLETED_BOUNDED_PILOT","reference_rows":len(frame),"missing_archives":len(missing),"execution":"BLOCKED"}
