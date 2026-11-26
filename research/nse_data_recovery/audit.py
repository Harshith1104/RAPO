"""Offline, additive audit of local evidence; no forecasting or simulation."""
import csv
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import zipfile

import pandas as pd

from research.nse_manual_bhavcopy.importer import discover, vendor_comparison
from research.nse_manual_bhavcopy.parser import parse
from research.nse_provenance_stage25.pipeline import clock, official_url
from research.nse_recovery_stage25d.batch import provenance
from research.nse_return_bridge.bridge import pilot_sessions, validate_pair
from .controls import digest, json_new, write_new
from .discover import ROOT, OUT


def csv_new(path, rows, columns=None):
    s = io.StringIO()
    w = csv.DictWriter(s, fieldnames=columns or list(rows[0]))
    w.writeheader()
    w.writerows(rows)
    write_new(path, s.getvalue().encode())


def local_audit(root=ROOT, out=OUT):
    sources, prices, reconciliation = [], [], []
    sessions = clock()
    # The newer sample is not part of the analytical 2017-2023 window.
    for path in discover(root):
        # The reused parser enforces compressed/member/count/path bounds BEFORE
        # a CRC scan, so an arbitrary intake ZIP cannot trigger unbounded scan.
        parsed = parse(path.read_bytes(), path.name,
                       sessions=sessions if path.name.startswith("cm") else None)
        with zipfile.ZipFile(path) as z:
            bad = z.testzip()
            if bad:
                raise ValueError("CRC failure: " + bad)
            header = next(csv.reader(io.StringIO(z.read(parsed["member"]).decode("utf-8-sig"))))
            member_sha = __import__("hashlib").sha256(z.read(parsed["member"])).hexdigest()
        proof = provenance(path, parsed, root) if path.name.startswith("cm") else {
            "accepted": False, "scope": "EXISTING_UDIFF_PROVENANCE_AMENDMENT_NO_CERTIFICATION_UPGRADE",
            "source_url": "https://www.nseindia.com/all-reports#cr_equity_archives",
            "download_date": None,
            "evidence_reference": str(root / "outputs/nse_a3_4_stage2_5b/provenance_amendment_v2.json"),
            "evidence_sha256": digest(root / "outputs/nse_a3_4_stage2_5b/provenance_amendment_v2.json")}
        st = path.stat()
        sources.append(dict(provider="NSE (user-supplied file; attribution strength below)",
            path=str(path), sha256=digest(path), original_archive_sha256=digest(path),
            bytes=st.st_size, schema=parsed["schema"], session=parsed["session"],
            member=parsed["member"], member_sha256=member_sha, headers=header,
            file_rows=parsed["file_rows"], pilot_rows=len(parsed["pilot_rows"]),
            missing_pilots=parsed["missing_pilots"], crc="PASS", provenance=proof,
            retrieval_timestamp_utc=None, download_date=None,
            filesystem_mtime_utc=datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat(),
            filesystem_birthtime="see stat_timestamps.txt; not download proof",
            exchange="NSE", segment="CM", data_class="DAILY_OHLCV",
            original=True, price_basis="unadjusted exchange quote as represented in supplied CSV",
            license_status="local educational/noncommercial audit; no raw redistribution authority inferred",
            capabilities=["official_reference_price"] if proof["accepted"] else [],
            quality="STRUCTURAL_VALIDATION_PASSED; provenance evaluated separately"))
        for q in parsed["pilot_rows"]:
            q = dict(q, date=parsed["session"], source_sha256=digest(path),
                     official_reference_price_verified=proof["accepted"])
            prices.append(q)
            result = vendor_comparison(root, q["symbol"], q["date"], q)
            row = dict(date=q["date"], symbol=q["symbol"], series=q["series"], isin=q["isin"],
                       source_sha256=q["source_sha256"], source_origin_accepted=proof["accepted"],
                       status=result["status"], price_match=result.get("price_match"),
                       volume_match=result.get("volume_match"),
                       vendor_price_ratio=result.get("median_vendor_price_over_exchange"),
                       vendor_volume_ratio=result.get("volume_vendor_over_exchange"),
                       vendor_file_sha256=result.get("vendor_file_sha256"))
            for field in ("open", "high", "low", "close", "volume"):
                row["nse_" + field] = q[field]
                row["vendor_" + field] = result.get("vendor_ohlc", {}).get(field) if field != "volume" else result.get("vendor_volume")
            reconciliation.append(row)
    json_new(out / "source_manifest.json", sources)
    json_new(out / "file_manifest.json", {"schema_version": "recovery-file-manifest-v1", "files": sources})
    csv_new(out / "price_reconciliation.csv", reconciliation)
    # Reuse the existing fail-closed RecoveryStore: only old accepted exact rows
    # remain loadable, new unprovenance-bound rows stay in diagnostic quarantine.
    if (out / "exchange_reference_panel.parquet").exists():
        raise FileExistsError("immutable panel exists")
    pd.DataFrame(prices).to_parquet(out / "exchange_reference_panel.parquet", index=False)
    plan = []
    have = {s["session"]: s for s in sources}
    for date in pilot_sessions():
        d = str(date.date())
        plan.append(dict(session=d, filename=official_url(date).split("/")[-1],
                         candidate_official_url=official_url(date),
                         status=("LOCAL_ACCEPTED_REFERENCE" if have[d]["provenance"]["accepted"] else "LOCAL_PENDING_PROVENANCE") if d in have else "MISSING",
                         url_access_verified=False))
    csv_new(out / "required_sessions.csv", plan)
    pair_rows = []
    for a, b in zip(pilot_sessions()[:-1], pilot_sessions()[1:]):
        sa, sb = str(a.date()), str(b.date())
        if sa not in have or sb not in have:
            continue
        for symbol in ("RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "TCS"):
            p, q = [next(r for r in prices if r["date"] == s and r["symbol"] == symbol) for s in (sa, sb)]
            validate_pair(dict(p, session=sa), dict(q, session=sb), pilot_sessions())
            pair_rows.append(dict(symbol=symbol, previous_session=sa, session=sb,
                identity_same=p["isin"] == q["isin"], endpoint_hashes=[p["source_sha256"], q["source_sha256"]],
                endpoint_provenance_accepted=p["official_reference_price_verified"] and q["official_reference_price_verified"],
                status="BLOCKED_COMPLETE_INDEPENDENT_ACTION_REVIEW_AND_ENDPOINT_PROVENANCE_MISSING",
                price_return=None, total_return=None, capabilities=[],
                publication_timestamp=None,
                publication_convention="not before next canonical session close, or later evidenced release; no vintage proof"))
    json_new(out / "adjacent_return_review.json", {"schema_version": "recovery-return-review-v1", "observations": pair_rows,
        "certified_price_returns": 0, "certified_total_returns": 0,
        "warning": "No numeric return calculated without complete independent action/identity review; TCS vendor action master flags 2023-06-15 dividend INR24, not independent certification."})
    catalogue = json.loads((root / "FREE_NSE_DATA_MANIFEST.json").read_text())
    inv = []
    for d in catalogue["datasets"]:
        p = Path(d["normalized_path"])
        inv.append(dict(provider="aswinv90 pinned vendor snapshot", symbol=d.get("symbol"), format="parquet",
            path=str(p), sha256=digest(p), first_date=d.get("first_date"), last_date=d.get("last_date"),
            qualified_window="2017-2025 per existing loader; new development limited to 2017-2023",
            adjustment_convention="vendor adjusted reference; raw aliases not authenticated exchange prices",
            license=d.get("license"), quality=d.get("status"),
            research_permission=d.get("research_permission"),
            missing_sessions=d.get("missing_session_count"),
            qualified_start=d.get("qualified_start"), qualified_end=d.get("qualified_end"),
            qualified_observation_count=d.get("qualified_observation_count"),
            downstream="Python analytical only under existing gates"))
    for label, path, scope in [
        ("vendor actions", "research_data/raw/indian_daily/CORPORATE_ACTIONS/corporate_actions.parquet", "vendor event metadata, incomplete independent adjustment evidence; contains future announced events"),
        ("exploratory returns", "outputs/nse_a3_5a_2/v1/exploratory_returns.parquet", "VENDOR_QUALIFIED_EXPLORATORY_RETURN only; no rerun"),
        ("C++ order/trade catalogue", "NSE_A3_2_DATA_CATALOGUE.json", "2024-04-10; 625 entries; zero qualified; parser/replay unchanged"),
        ("strict return gate", "A3_5A_1_VERIFIED_RETURN_MANIFEST.json", "zero independently certified returns"),
        ("vendor licence", "research_data/raw/indian_daily/source/LICENSE", "noncommercial/personal research; preserve attribution"),
        ("vendor receipt", "research_data/manifests/indian_daily_download_receipt.json", "original source and object hashes retained"),
    ]:
        p = root / path
        inv.append(dict(dataset=label, path=path, sha256=digest(p), scope=scope))
    json_new(out / "dataset_inventory.json", {"schema_version": "recovery-inventory-v1", "datasets": inv,
        "official_sources": sources, "source_hash_inventory": "protected_before.json",
        "loaders": ["research_pipeline/loader.py", "research/nse_recovery_stage25d/batch.py:RecoveryStore", "research/nse_return_bridge/bridge.py", "research/nse_exploratory_a352/data.py"]})
    print(json.dumps({"local_archives": len(sources), "structurally_valid_rows": len(prices),
        "accepted_reference_rows": sum(p["official_reference_price_verified"] for p in prices),
        "adjacent_candidate_observations": len(pair_rows), "missing_pilot_archives": sum(p["status"] == "MISSING" for p in plan),
        "comparison_counts": pd.Series([r["status"] for r in reconciliation]).value_counts().to_dict()}, indent=2))


if __name__ == "__main__":
    local_audit()
