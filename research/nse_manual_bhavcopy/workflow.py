from datetime import datetime,timezone
import json
from pathlib import Path
import subprocess
import sys
import urllib.request

import pandas as pd

from research.nse_provenance_stage25.pipeline import sha,save,preserve
from research_pipeline.quality import _nse_sessions,NSE_SPECIAL_SESSIONS
from .importer import discover,inspect_file,certify,vendor_comparison

OUT="outputs/nse_a3_4_stage2_5b/v1"
SPEC_URL="https://nsearchives.nseindia.com//web/mediaattachment/2026-06/UDiFF_trade_and_Bhavcopy_file_formats_20260630115803.xlsx"


def inventory(root):
    paths=[]
    for dirname in ("src","tests","research","research_pipeline","research_data","outputs","hft_engine"):
        for p in (root/dirname).rglob("*"):
            if not p.is_file() or "__pycache__" in p.parts or any(s.startswith("build") for s in p.parts):
                continue
            if "nse_manual_bhavcopy" in p.parts or "nse_a3_4_stage2_5b" in p.parts:
                continue
            paths.append(p)
    paths += [p for p in root.iterdir() if p.is_file() and not p.name.startswith(("A3_4_STAGE2_5B_","run_nse_manual_bhavcopy"))]
    return {str(p.relative_to(root)):sha(p) for p in sorted(set(paths))}


def specification(out):
    """One bounded official SPEC download; no quote endpoint requests."""
    path=out/"specification_review.json"
    if path.exists():
        return json.loads(path.read_text())
    record={"review_date":"2026-10-21","official_forms_page":"https://www.nseindia.com/static/resources/forms-formats-members","official_format_url":SPEC_URL,"legacy_reference":"https://nsearchives.nseindia.com/content/circulars/cmtr10107.htm","field_semantics_verified":False,"scope":"ISO fields subset only; no derivative/interim/multipart or T0 certification"}
    try:
        with urllib.request.urlopen(SPEC_URL,timeout=8) as response:
            payload=response.read(2_000_001)
        if len(payload)>2_000_000:
            raise ValueError("spec exceeds 2 MB")
        p=out/"official_UDiFF_formats.xlsx";p.write_bytes(payload)
        # Read XML directly: avoids adding an Excel dependency or running macros.
        import zipfile,io,xml.etree.ElementTree as ET
        archive=zipfile.ZipFile(io.BytesIO(payload))
        contents=[]
        for name in archive.namelist():
            if name.endswith(".xml") and ("sharedStrings" in name or "worksheets/sheet" in name):
                if archive.getinfo(name).file_size>8_000_000:
                    raise ValueError("spec XML too large")
                contents.append(" ".join(ET.fromstring(archive.read(name)).itertext()))
        text=" ".join(contents)
        tags=["TradDt","BizDt","TckrSymb","SctySrs","OpnPric","HghPric","LwPric","ClsPric","TtlTradgVol","ISIN"]
        record.update(official_spec_sha256=sha(p),official_spec_bytes=len(payload),tags_present={t:t in text for t in tags},status="OFFICIAL_WORKBOOK_DOWNLOADED_REVIEW_REQUIRED")
        (out/"official_spec_extracted_text.txt").write_text(text)
    except Exception as e:
        record.update(status="OFFICIAL_WORKBOOK_UNAVAILABLE",error=f"{type(e).__name__}: {e}")
    save(path,record)
    return record


def run(root="."):
    root=Path(root).resolve();out=root/OUT
    if not out.exists():
        protected=inventory(root)
        out.mkdir(parents=True)
        save(out/"protected_inventory.json",{"before":protected,"created_at_utc":datetime.now(timezone.utc).isoformat()})
    frozen=json.loads((out/"protected_inventory.json").read_text())
    preserve(root,frozen["before"])
    if (out/"completion_receipt.json").exists():
        return {"status":"READ_COMPLETED_IMPORT","gate":"BLOCKED"}
    spec=specification(out)
    imports=[];comparisons=[]
    for path in discover(root):
        try:
            # Clock covers only the imported session window, not a backtest.
            sessions=_nse_sessions("2017-01-01","2026-10-21").union(pd.DatetimeIndex(list(NSE_SPECIAL_SESSIONS)))
            record=inspect_file(path,sessions=sessions)
            record["user_stated_landing_page"]="https://www.nseindia.com/all-reports#cr_equity_archives" if path.name=="BhavCopy_NSE_CM_0_0_0_20261019_F_0000.csv.zip" else None
            imports.append(record)
            for row in record["parsed"]["pilot_rows"]:
                comparisons.append({"symbol":row["symbol"],"date":record["parsed"]["session"],"imported_quote":row,"comparison":vendor_comparison(root,row["symbol"],record["parsed"]["session"],row)})
        except Exception as e:
            imports.append({"path":str(path),"sha256":sha(path),"status":"QUARANTINED","error":f"{type(e).__name__}: {e}"})
    save(out/"imports.json",imports)
    save(out/"vendor_comparisons.json",comparisons)
    rows=certify(imports,spec["field_semantics_verified"])
    save(out/"certification_manifest.json",{"schema_version":"manual-NSE-evidence-v1","records":rows,"no_inferred_adjustments":True,"historical_execution_gate":"UNCHANGED_BLOCKED","source_authenticity":"manual attestation and content validation are not cryptographic authentication"})
    tests=[]
    for name,cmd in [("python_tests",[sys.executable,"-m","pytest","-q"]),("cpp_release_build",["cmake","--build","hft_engine/build-release","-j2"]),("cpp_release_tests",["ctest","--test-dir","hft_engine/build-release","--output-on-failure"])]:
        stem=name;attempt=1
        while (out/(stem+".log")).exists():
            attempt+=1;stem=f"{name}_attempt{attempt}"
        r=subprocess.run(cmd,cwd=root,capture_output=True,text=True)
        log=r.stdout+r.stderr;(out/(stem+".log")).write_text(log)
        tests.append({"name":stem,"command":cmd,"exit_code":r.returncode,"summary":[l for l in log.splitlines() if " passed" in l or "tests passed" in l]})
        save(out/"test_results.json",tests)
        if r.returncode:
            raise RuntimeError(f"validation failed: {stem}")
    validation={"protected_files_unchanged":preserve(root,frozen["before"]),"code_sha256":{str(p.relative_to(root)):sha(p) for p in (root/"research/nse_manual_bhavcopy").rglob("*") if p.is_file() and "__pycache__" not in p.parts},"runner_sha256":sha(root/"run_nse_manual_bhavcopy.py"),"tests":tests}
    save(out/"validation_receipt.json",validation)
    reports(root,out,imports,comparisons,spec,validation)
    save(out/"completion_receipt.json",{"completed_at_utc":datetime.now(timezone.utc).isoformat(),"gate":"BLOCKED","output_sha256":{p.name:sha(p) for p in out.iterdir() if p.is_file()},"report_sha256":{p.name:sha(p) for p in root.glob("A3_4_STAGE2_5B_*.md")},"protected_files_unchanged":preserve(root,frozen["before"])})
    return {"status":"OFFLINE_IMPORT_VALIDATED","files":len(imports),"pilot_rows":len(rows),"gate":"BLOCKED"}


def reports(root,out,imports,comparisons,spec,validation):
    write=lambda name,text:(root/f"A3_4_STAGE2_5B_{name}.md").write_text(text+"\n")
    write("PROVENANCE_REPORT","# Stage 2.5B offline NSE evidence import v1\n\n"
          "Detected actual user-supplied ZIP in project root; not synthetic. It contains final CM UDiFF data for 2026-10-19, including RELIANCE, HDFCBANK, ICICIBANK, INFY and TCS. Original ZIP untouched; imports.json records archive SHA256, member, row count, schema, exact quotes and provenance gaps. User supplied [official landing page](https://www.nseindia.com/all-reports#cr_equity_archives); exact download date/file URL not provided. Both remain NULL. No filesystem mtime or audit time is substituted as download/publication time.\n\n"
          "Vendor comparison: no qualified vendor row exists for 2026-10-19 (qualified data end 2025). All five comparisons are NO_QUALIFIED_VENDOR_ROW. No prior-date substitution, return computation, expansion or 2024–2025 performance evaluation occurred. This file cannot resolve the 2017–2023 pilot. Split/bonus/demerger discrepancies require same-date raw quotes and complete action chains; unit comparator checks all OHLC plus independent volume, records ratios, and never inverts vendor prices. Existing HDFC 2019 split evidence does not explain a 2026 ISIN/price by itself. No unsupported corporate-action factor or symbol mapping inferred.\n\n"
          "Parser supports legacy CM CSV headers and ISO UDiFF final CM field subset. Rejects wrong date/segment/source/series, duplicate pilot rows or headers, missing ISIN, malformed/nonfinite/invalid OHLC/quantity, member/filename mismatch, encrypted/multipart/path-traversal/oversized archives. Non-pilot rows are not certified. Supports one final CSV in one ZIP, not interim DAT, derivatives, T0 or arbitrary aliases. Schema names are local parser versions, not invented exchange version numbers.\n\n"
          "Authoritative format source: [NSE Forms & Formats](https://www.nseindia.com/static/resources/forms-formats-members) links the [official ISO workbook]("+SPEC_URL+"). Status: "+spec["status"]+". Field semantics verified: "+str(spec["field_semantics_verified"])+". Full workbook semantic review is required before a validated parser row can be certified. [NSE reports](https://www.nseindia.com/all-reports) identifies the final CM UDiFF product; old retirement is documented there by reference to circular 62424. Legacy handling preserves Stage 2.5's field interpretation; no broader format support is asserted. No quote endpoint retried, no unofficial mirrors.\n\n"
          "Rights remain NSE's [personal/noncommercial educational download conditions](https://www.nseindia.com/static/nse-copyright) with acknowledgement and relevant data-policy constraints. User attribution of origin is recorded, not independent proof of file authenticity or unlimited redistribution rights. No successful acquisition certification or simulation readiness claimed.\n\nSee IMPORT_GUIDE for sidecar contract; machine-readable imports, comparisons, certification, tests and preservation hashes are under outputs/nse_a3_4_stage2_5b/v1.")
    write("IMPORT_GUIDE","# Offline manual import interface v1\n\n"
          "Place original unopened/unmodified archives in `research_data/manual_nse_bhavcopy/` or the project root. Only legacy `cmDDMONYYYYbhav.csv.zip` and final `BhavCopy_NSE_CM_0_0_0_YYYYMMDD_F_0000.csv.zip` names are considered. Do not copy old outputs or source files into a fake official archive.\n\n"
          "Alongside each ZIP, supply `<filename>.provenance.json` with truthful values:\n\n```json\n{\n  \"source_url\": \"https://nsearchives.nseindia.com/content/cm/<exact archive filename>\",\n  \"download_date\": \"YYYY-MM-DD\",\n  \"trading_session\": \"YYYY-MM-DD\",\n  \"sha256\": \"<SHA256 of original ZIP>\",\n  \"attestation\": \"downloaded_unmodified_from_official_nse\",\n  \"attested_by\": \"<downloader>\"\n}\n```\n\n"
          "This is an EXAMPLE CONTRACT, not completed historical evidence. No sidecar is auto-generated with guessed provenance. A landing page alone is retained as user-stated origin but does not fill missing download fields. The importer is entirely offline; specification inspection is separate and bounded. Current versioned run is immutable after completion; new real evidence needs a new explicitly versioned run, not overwriting old results. CLI: `.venv/bin/python run_nse_manual_bhavcopy.py`. Completed runs only read existing state.\n\n"
          "`ManualEvidenceStore(root, run_dir).load(symbol, session, 'official_daily_price_record')` revalidates file and metadata hashes and original CSV, then recalculates capability; no verified boolean bypass. Simulation/total-return/analytical-chain requests always fail. This run grants no capabilities. Missing source file, altered ZIP/sidecar or unsupported evidence fails closed. This is not security against an attacker replacing the whole local receipt/evidence store.\n\n"
          "For the older pilot supply actual 2017–2023 bhavcopies, especially pre/post split and bonus sessions listed in Stage 2.5. More recent sessions can be inspected independently but cannot certify older prices. Never fabricate a missing row, adjust quantities based on price similarity, or infer eligibility/fillability from a daily OHLC.")
    write("TEST_REPORT","# Stage 2.5B executed validation\n\n"+"\n".join(f"- {t['name']}: exit {t['exit_code']}; {'; '.join(t['summary'])}" for t in validation["tests"])+f"\n\nProtected existing files hash-identical: {validation['protected_files_unchanged']}. Original Stage 2.5 datasets, code, results, Stage 2 Gate E failure, all matching/replay source and uploaded ZIP preserved. Synthetic fixtures are generated solely inside pytest temporary directories and are never included in certification outputs. Tests cover both schemas, wrong session/headers/ZIP paths, adjusted versus actual prices, missing vendor/source metadata, flag bypass and evidence modification. No React, old model or C++ code changed. No HMM/strategy/trading evaluations; no sanitizer claims.")
    write("GATE_DECISION","# Stage 2.5B gate decision\n\nBLOCKED. The supplied 2026-10-19 ZIP has five structurally valid pilot rows, but complete download provenance and same-date qualified vendor comparison are absent. Official field-spec verification status is recorded without overclaiming. Zero historical simulation permissions granted. No 2017–2023 coverage repaired.\n\nUser action: provide the actual download date and exact archive URL (or download receipt) plus the historical-session files needed for the pilot. Keep original ZIPs and complete truthful sidecars. No purchases, credential requests, downloads from mirrors, HMM tuning or trading simulations. Stop after tested offline import functionality.")
