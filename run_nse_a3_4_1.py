"""Correctness-only commands: validate source provenance, report, verify."""
import argparse
import json
from pathlib import Path

from research.nse_alpha_repair.checkpoint import verify_checkpoint
from research.nse_alpha_repair.provenance import audit_source_prices
from research.nse_alpha_repair.reporting import report_legacy_archive


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["audit-provenance", "report-legacy", "verify"])
    args = parser.parse_args()
    if args.command == "audit-provenance":
        result = audit_source_prices()
    elif args.command == "report-legacy":
        result = {"presentation_sha256": report_legacy_archive()}
    else:
        result = verify_checkpoint(allowed_changes=["run_nse_a3_3.py", "research/nse_alpha_lab/tests/test_stage0.py"])
    print(json.dumps(result, indent=2))
