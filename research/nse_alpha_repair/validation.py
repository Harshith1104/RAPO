"""Execute preservation checks and produce a versioned correctness receipt."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
from uuid import uuid4
import xml.etree.ElementTree as ET

from . import ENGINE_VERSION
from .checkpoint import digest, verify_checkpoint
from .reporting import report_legacy_archive


ALLOWED_CHANGES = ["run_nse_a3_3.py", "research/nse_alpha_lab/tests/test_stage0.py"]


def validate(root="."):
    root = Path(root).resolve()
    identifier = "correctness-" + uuid4().hex
    output = root / "outputs/nse_a3_4_1/validation" / identifier
    output.mkdir(parents=True, exist_ok=False)
    before = verify_checkpoint(root, ALLOWED_CHANGES)
    commands = [[str(root / ".venv/bin/python"), "-m", "pytest", "-q", f"--junitxml={output / 'pytest.xml'}"],
                ["ctest", "--test-dir", "hft_engine/build-release", "--output-on-failure"]]
    completed = []
    for index, command in enumerate(commands):
        run = subprocess.run(command, cwd=root, capture_output=True, text=True)
        (output / f"command_{index}.log").write_text(run.stdout + run.stderr)
        completed.append({"command": command, "exit_code": run.returncode})
    suites = ET.parse(output / "pytest.xml").getroot()
    totals = {key: sum(int(suite.get(key, 0)) for suite in suites.iter("testsuite")) for key in ["tests", "failures", "errors", "skipped"]}
    first = report_legacy_archive(root)
    second = report_legacy_archive(root)
    if first != second:
        raise RuntimeError("report refresh is not byte-stable")
    after = verify_checkpoint(root, ALLOWED_CHANGES)
    legacy_receipt = json.loads((root / "outputs/nse_a3_4/stage0/preservation_receipt.json").read_text())
    original_69 = legacy_receipt["a3_3_archive_hashes"]
    archive_unchanged = all(digest(root / path) == checksum for path, checksum in original_69.items())
    passed = all(run["exit_code"] == 0 for run in completed) and totals["failures"] == totals["errors"] == totals["skipped"] == 0 and archive_unchanged
    source_files = list((root / "research/nse_alpha_repair").rglob("*.py")) + [root / "run_nse_a3_4_1.py", root / "run_nse_a3_3.py", root / "research/nse_alpha_lab/tests/test_stage0.py"]
    receipt = {"schema_version": "nse-correctness-validation-v2", "engine_version": ENGINE_VERSION,
               "validation_run_id": identifier, "timestamp_utc": datetime.now(timezone.utc).isoformat(),
               "python": sys.version, "commands": completed, "pytest": totals,
               "passed": passed, "expected_failures": 0,
               "inventory_before": before, "inventory_after": after,
               "a3_3_archive_files_checked": len(original_69), "a3_3_archive_unchanged": archive_unchanged,
               "manifest_sha256": digest(root / "FREE_NSE_DATA_MANIFEST.json"),
               "engine_code_sha256": {str(path.relative_to(root)): digest(path) for path in sorted(source_files)},
               "report_refresh_byte_stable": first == second,
               "new_historical_strategy_trials": 0, "new_historical_hmm_fits": 0,
               "synthetic_fixtures_only": True, "realistic_historical_execution": "BLOCKED_PRICE_PROVENANCE",
               "stage1_started": False}
    (output / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    (root / "outputs/nse_a3_4_1/validation_summary.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({key: receipt[key] for key in ["validation_run_id", "passed", "pytest", "a3_3_archive_unchanged", "realistic_historical_execution"]}, indent=2))
    if not passed:
        raise SystemExit(1)
    return receipt


if __name__ == "__main__":
    validate()
