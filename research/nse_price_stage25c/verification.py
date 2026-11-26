from datetime import datetime,timezone
import csv
import io
import json
from pathlib import Path
import subprocess
import sys
import zipfile

import numpy as np
import pandas as pd

from research.nse_manual_bhavcopy.parser import parse,PILOTS
from research.nse_manual_bhavcopy.importer import vendor_comparison
from research.nse_manual_bhavcopy.workflow import inventory as previous_inventory
from research.nse_provenance_stage25.controls import ProvenanceError
from research.nse_provenance_stage25.pipeline import sha,save,preserve,official_url
from research_pipeline.loader import ResearchDataStore
from research_pipeline.quality import _nse_sessions

FILES={"cm16JAN2023bhav.csv.zip":("2023-01-16","0e6647522a43a0401bb9480e178b94e3d2bf24805011de2dd108e4a54fcabcf3"),"cm15JUN2023bhav.csv.zip":("2023-06-15","872d0bbc89f2575cbafd5f1fc082113228f5487ec4e0c3f8f613c34bb38479f4")}
OUT="outputs/nse_a3_4_stage2_5c/v1"
PREFIX="A3_4_STAGE2_5C_"


def archive_check(path,expected_hash,session):
    path=Path(path)
    if sha(path)!=expected_hash:
        raise ProvenanceError("archive SHA256 differs from user-provided evidence")
    payload=path.read_bytes()
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        if len(archive.infolist())!=1 or archive.infolist()[0].file_size>40_000_000:
            raise ProvenanceError("unexpected archive size/layout")
        bad=archive.testzip()
        if bad:
            raise ProvenanceError("ZIP CRC failure")
        member=archive.namelist()[0]
        raw=archive.read(member)
        header=next(csv.reader(io.StringIO(raw.decode("utf-8-sig"))))
    parsed=parse(payload,path.name,sessions=_nse_sessions(session,session))
    if parsed["session"]!=session or parsed["missing_pilots"] or len(parsed["pilot_rows"])!=5:
        raise ProvenanceError("date or five-pilot coverage mismatch")
    return parsed,{"zip_crc":"PASS","internal_filename":member,"csv_headers":header,"trailing_empty_column":header[-1]=="","row_count":parsed["file_rows"],"quote_count":5,"record_layout":"one CSV header, comma separated rows; final empty field retained; legacy TIMESTAMP date and EQ series checked"}


def sampled_capabilities(comparison):
    # These are limited reference comparisons, not execution-price certification.
    result=["hash_bound_user_supplied_NSE_reference_OHLC"]
    if comparison["price_match"]:
        result.append("vendor_sampled_OHLC_matches_reference_within_0.011_INR")
    if comparison["volume_match"]:
        result.append("vendor_sampled_volume_matches_reference")
    return result


def run(root="."):
    root=Path(root).resolve();out=root/OUT
    if not out.exists():
        # Include all old Stage 2.5B code/results that its own inventory excluded.
        before=previous_inventory(root)
        for old in (root/"research/nse_manual_bhavcopy",root/"outputs/nse_a3_4_stage2_5b"):
            before.update({str(p.relative_to(root)):sha(p) for p in old.rglob("*") if p.is_file() and "__pycache__" not in p.parts})
        before={p:h for p,h in before.items() if not p.startswith(("research/nse_price_stage25c/","outputs/nse_a3_4_stage2_5c/",PREFIX,"run_nse_stage25c"))}
        out.mkdir(parents=True)
        save(out/"protected_inventory.json",{"created_at_utc":datetime.now(timezone.utc).isoformat(),"before":before})
    before=json.loads((out/"protected_inventory.json").read_text())["before"]
    preserve(root,before)
    if (out/"completion_receipt.json").exists():
        return {"status":"READ_COMPLETED_TWO_DATE_VERIFICATION"}
    store=ResearchDataStore(root/"FREE_NSE_DATA_MANIFEST.json")
    imports=[];rows=[]
    for name,(session,expected) in FILES.items():
        path=root/name
        parsed,inspection=archive_check(path,expected,session)
        stat=subprocess.run(["stat","-c","%w|%y",str(path)],capture_output=True,text=True,check=True).stdout.strip().split("|")
        source={"file":str(path),"sha256":expected,"bytes":path.stat().st_size,"trading_date":session,"schema":parsed["schema"],"source_attribution":"User identifies supplied bytes as official NSE historical Capital Market bhavcopy; independently bound to user-specified SHA256","source_landing_page":"https://www.nseindia.com/all-reports#cr_equity_archives","candidate_archive_url_not_verified_download_evidence":official_url(session),"download_date":None,"source_publication_timestamp":None,"filesystem_birth_time":stat[0],"filesystem_modification_time":stat[1],"timestamp_scope":"local filesystem metadata only, not independently verified download/publication evidence","source_license":"Existing NSE educational/noncommercial/attribution conditions; no redistribution rights inferred","inspection":inspection}
        imports.append(source)
        for quote in parsed["pilot_rows"]:
            symbol=quote["symbol"]
            comparison=vendor_comparison(root,symbol,session,quote)
            vendor=store.load_bars(symbol,start=session,end=session,as_of=session).iloc[0]
            ratios={f:float(vendor[f]/quote[f]) for f in ("open","high","low","close")}
            actual_raw={f:float(vendor["raw_"+f]) for f in ("open","high","low","close")}
            if symbol=="HDFCBANK":
                explanation="Vendor OHLC approximately half reference; volume exactly double. Consistent with later 1:1 bonus. Verified 2025 bonus mechanism, but no full vendor transformation chain or cash ex-date boundary certification. Not the earlier 2019 split, which predates both sampled dates."
                evidence=["HDFC_BONUS_NSE","HDFC_BONUS_ISSUER"]
            elif symbol=="RELIANCE":
                explanation="Vendor OHLC scaled by about 0.461499; volume approximately reciprocal-scaled. Later 2024 bonus explains factor 0.5 only. Residual factor about 0.923 is consistent with another historical adjustment, potentially July 2023 demerger; exact vendor factor attribution remains UNVERIFIED."
                evidence=["RIL_BONUS","RIL_DEMERGER"]
            else:
                explanation="Vendor base/raw OHLC and volume match sampled reference; adjusted_close remains lower and must not be substituted for raw execution prices. Match certifies these samples only, not action chains or the full history."
                evidence=["TCS_JAN_DIVIDEND" if session=="2023-01-16" else "TCS_JUNE_DIVIDEND"] if symbol=="TCS" else []
            rows.append({"symbol":symbol,"date":session,"series":"EQ","isin":quote["isin"],"status":"PARTIALLY_VERIFIED","capabilities":sampled_capabilities(comparison),"official_origin_assertion":"USER_IDENTIFIED_OFFICIAL_NSE_FILE_HASH_MATCHED_NOT_INDEPENDENT_DOWNLOAD_AUTHENTICATION","source_sha256":expected,"source_file":str(path),"schema":parsed["schema"],"nse_reference_ohlc":{k:quote[k] for k in ("open","high","low","close")},"nse_reference_volume":quote["volume"],"vendor_ohlc":comparison["vendor_ohlc"],"vendor_raw_ohlc":actual_raw,"vendor_adjusted_close":float(vendor.adjusted_close),"vendor_dividend_field":float(vendor.dividends),"vendor_volume":comparison["vendor_volume"],"vendor_dataset_sha256":comparison["vendor_file_sha256"],"vendor_price_over_reference":ratios,"vendor_adjusted_close_over_base_close":float(vendor.adjusted_close/vendor.close),"comparison":comparison,"raw_columns_equal_base_columns":all(actual_raw[k]==float(vendor[k]) for k in actual_raw),"vendor_raw_is_unadjusted_on_this_date":bool(comparison["price_match"]),"explanation":explanation,"action_evidence_ids":evidence,"capability_scope":"Only exact supplied symbol/EQ/ISIN/date OHLC comparison. No return, actual fill, full-session path, publication vintage, or whole-series certification.","historical_execution_gate":"UNCHANGED_BLOCKED"})
    manifest={"schema_version":"stage25c-two-date-reference-v1","review_date":"2026-10-22","source_files":imports,"records":rows,"ohlc_absolute_comparison_tolerance_INR":.011,"matched_vendor_ohlc_records":sum(r["comparison"]["price_match"] for r in rows),"adjusted_vendor_raw_records":sum(not r["comparison"]["price_match"] for r in rows),"execution_certification_granted":False,"period_2017_2023_certified":False,"download_evidence_independently_verified":False,"action_evidence_path":"research/nse_price_stage25c/evidence.json","action_evidence_sha256":sha(root/"research/nse_price_stage25c/evidence.json"),"no_vendor_factor_inversion":True,"prior_gates_unchanged":True}
    save(out/"certification_manifest.json",manifest)
    save(root/(PREFIX+"CERTIFICATION_MANIFEST.json"),manifest)
    save(out/"archive_inspection.json",imports)
    pd.DataFrame([{ "symbol":r["symbol"],"date":r["date"],"field":field,"NSE":r["nse_reference_ohlc"][field],"vendor":r["vendor_ohlc"][field],"vendor_raw":r["vendor_raw_ohlc"][field],"difference":r["vendor_ohlc"][field]-r["nse_reference_ohlc"][field],"vendor_over_NSE":r["vendor_price_over_reference"][field]} for r in rows for field in ("open","high","low","close")]).to_csv(out/"all_40_OHLC_comparisons.csv",index=False)
    tests=[]
    for name,cmd in [("python_tests",[sys.executable,"-m","pytest","-q"]),("cpp_release_build",["cmake","--build","hft_engine/build-release","-j2"]),("cpp_release_tests",["ctest","--test-dir","hft_engine/build-release","--output-on-failure"])]:
        stem=name;n=1
        while (out/(stem+".log")).exists():
            n+=1;stem=f"{name}_attempt{n}"
        result=subprocess.run(cmd,cwd=root,capture_output=True,text=True)
        log=result.stdout+result.stderr;(out/(stem+".log")).write_text(log)
        tests.append({"name":stem,"command":cmd,"exit_code":result.returncode,"summary":[l for l in log.splitlines() if " passed" in l or "tests passed" in l]})
        save(out/"test_results.json",tests)
        if result.returncode:
            raise RuntimeError(f"test failure: {stem}")
    validation={"tests":tests,"protected_files_unchanged":preserve(root,before),"code_sha256":{str(p.relative_to(root)):sha(p) for p in (root/"research/nse_price_stage25c").rglob("*") if p.is_file() and "__pycache__" not in p.parts},"runner_sha256":sha(root/"run_nse_stage25c.py")}
    save(out/"validation_receipt.json",validation)
    from .reporting import reports
    reports(root,manifest,validation)
    save(out/"completion_receipt.json",{"output_sha256":{p.name:sha(p) for p in out.iterdir() if p.is_file()},"report_sha256":{p.name:sha(p) for p in root.glob(PREFIX+"*")},"protected_files_unchanged":preserve(root,before),"no_strategy_runs":True})
    return {"status":"TWO_FILES_VERIFIED","matched_rows":manifest["matched_vendor_ohlc_records"],"adjusted_raw_rows":manifest["adjusted_vendor_raw_records"],"execution_gate":"UNCHANGED_BLOCKED"}


def load_reference(root,symbol,session,capability):
    """Only supplied-reference capability; never accepted by old execution loaders."""
    if capability!="hash_bound_user_supplied_NSE_reference_OHLC":
        raise ProvenanceError("unsupported certification: no execution/return capability granted")
    root=Path(root);manifest=json.loads((root/OUT/"certification_manifest.json").read_text())
    if (symbol,session) not in {(r["symbol"],r["date"]) for r in manifest["records"]}:
        raise ProvenanceError("date/instrument outside two-file certification")
    for name,(date,expected) in FILES.items():
        if date==session:
            parsed,_=archive_check(root/name,expected,date)
            return next(r for r in parsed["pilot_rows"] if r["symbol"]==symbol)
    raise ProvenanceError("no supported source")
