"""Read-only verification then exclusive package sealing; no acquisition."""
from datetime import datetime, timezone
import json
from pathlib import Path
import pandas as pd
from research.nse_recovery_stage25d.batch import RecoveryStore
from research.nse_provenance_stage25.controls import ProvenanceError
from .discover import ROOT, OUT
from .controls import digest, json_new
from .runner import run
from .validate import protected_check

REPORTS = ["FREE_SOURCE_DISCOVERY", "OFFICIAL_NSE_PRICE_RECOVERY", "TEJHQ_DATA_PILOT",
           "FULL_ORDERBOOK_SOURCE_AUDIT", "TICK_AND_DEPTH_DATA_AUDIT", "ACADEMIC_ACCESS_OPTIONS",
           "SOURCE_LICENSE_MATRIX", "PROVENANCE_AND_RECONCILIATION", "DATA_COVERAGE_REPORT",
           "FUTURE_HOLDOUT_PLAN", "ACQUISITION_TEST_REPORT", "RECOVERY_GATE_DECISION"]


def main():
    check = protected_check()
    assert check["changed"] == []
    for p in OUT.rglob("*.json"):
        json.loads(p.read_text())
    matrix = pd.read_csv(OUT / "orderbook_source_matrix.csv").fillna("")
    registry = json.loads((OUT / "source_registry.json").read_text())["sources"]
    assert len(matrix) == len(registry) == 12
    for row in registry:
        x = matrix[matrix.id == row["id"]].iloc[0]
        for key in ("license_status", "authentication", "blocker", "download_status"):
            assert x[key] == row[key], (row["id"], key)
    receipts = json.loads((OUT / "download_receipts.json").read_text())["receipts"]
    for r in receipts:
        assert r["status"] == "ACQUIRED"
        p = OUT / "source_evidence" / r["filename"]
        assert digest(p) == r["sha256"] and p.stat().st_size == r["bytes"]
    panel = pd.read_parquet(OUT / "exchange_reference_panel.parquet")
    store = RecoveryStore(OUT)
    accepted = rejected = 0
    for row in panel.itertuples():
        if row.official_reference_price_verified:
            assert float(store.read(row.symbol, row.date).close) == row.close
            accepted += 1
        else:
            try:
                store.read(row.symbol, row.date)
            except ProvenanceError:
                rejected += 1
            else:
                raise AssertionError("unsupported source capability admitted")
    assert accepted == 10 and rejected == 15
    assert len(pd.read_csv(OUT / "price_reconciliation.csv")) == 25
    assert len(pd.read_csv(OUT / "price_identity_action_review.csv")) == 25
    json_new(OUT / "acquisition_dry_run_receipt.json", run(json.loads((OUT / "acquisition_plan.json").read_text()), OUT / "not_created_intake"))
    json_new(OUT / "final_artifact_checks.json", dict(schema_version="recovery-final-artifacts-v1",
        json_parsing="PASS", source_matrix_registry_agreement="PASS",
        captured_document_hashes="PASS", exact_reference_rows_read=accepted,
        unproven_rows_rejected=rejected, market_downloads=0, preservation=check))
    report_hashes = {"A3_5_"+s+".md": digest(ROOT / ("A3_5_"+s+".md")) for s in REPORTS}
    code = {str(p.relative_to(ROOT)): digest(p) for p in (ROOT / "research/nse_data_recovery").rglob("*.py")}
    json_new(OUT / "package_completion_receipt.json", dict(schema_version="a35-recovery-completion-v1",
        sealed_utc=datetime.now(timezone.utc).isoformat(), protected_preservation=protected_check(),
        output_sha256={str(p.relative_to(OUT)): digest(p) for p in OUT.rglob("*") if p.is_file()},
        report_sha256=report_hashes, code_sha256=code, validation_receipt="validation_receipt_final.json",
        research_workflows_executed=False, historical_execution_gate="BLOCKED_UNCHANGED"))
    print(json.dumps(dict(protected_files_unchanged=check["unchanged"], exact_references=accepted,
                         unsupported_rows_rejected=rejected, reports=len(REPORTS), status="SEALED_STOP")))


if __name__ == "__main__":
    main()
