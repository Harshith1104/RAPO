"""Preservation checks and release metadata for the completed signal research."""
from datetime import datetime, timezone
from importlib.metadata import version
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

from .data import digest
from .experiment import verify_preservation


def validate(root="."):
    root = Path(root).resolve()
    output = root / "outputs/nse_a3_4_stage1/validation/v1"
    output.mkdir(parents=True, exist_ok=True)
    commands = [[str(root / ".venv/bin/python"), "-m", "pytest", "-q", f"--junitxml={output / 'pytest.xml'}"],
                ["ctest", "--test-dir", "hft_engine/build-release", "--output-on-failure"]]
    results = []
    for index, command in enumerate(commands):
        process = subprocess.run(command, cwd=root, text=True, capture_output=True)
        (output / f"command_{index}.log").write_text(process.stdout + process.stderr)
        results.append({"command": command, "exit_code": process.returncode})
    xml = ET.parse(output / "pytest.xml").getroot()
    counts = {key: sum(int(suite.get(key, 0)) for suite in xml.iter("testsuite")) for key in ["tests", "failures", "errors", "skipped"]}
    archive_count = verify_preservation(root, root / "outputs/nse_a3_4_stage1/v1")
    provenance = pd_read(root / "outputs/nse_a3_4_stage1/v1/data_provenance.csv")
    for item in provenance:
        if digest(item["normalized_path"]) != item["normalized_file_sha256"]:
            raise RuntimeError("research input hash changed")
    source_inputs = [root / "research_data/raw/indian_daily/source/README.md", root / "research_data/raw/indian_daily/source/LICENSE",
                     root / "research_data/raw/indian_daily/CORPORATE_ACTIONS/corporate_actions.parquet", root / "research_data/manifests/indian_daily_download_receipt.json"]
    receipt = {"schema_version": "stage1-validation-v1", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
               "python": sys.version, "packages": {name: version(name) for name in ["numpy", "pandas", "scipy", "pyarrow", "pandas-market-calendars", "pytest"]},
               "commands": results, "pytest": counts, "archive_files_unchanged": archive_count,
               "input_normalized_files_verified": len(provenance),
               "source_input_sha256": {str(path.relative_to(root)): digest(path) for path in source_inputs},
               "code_sha256": {str(path.relative_to(root)): digest(path) for path in (root / "research/nse_alpha_stage1").rglob("*.py")},
               "git_commit": "not-a-git-worktree", "source_repository_revision": "71cce270fbdcca7f94f360f41f3e423725c9734a",
               "new_historical_hmm_fits": 0, "execution": "BLOCKED", "research_period": "2017-2023_ONLY",
               "passed": all(item["exit_code"] == 0 for item in results) and counts["failures"] == counts["errors"] == counts["skipped"] == 0}
    (output / "validation_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({k: receipt[k] for k in ["passed", "pytest", "archive_files_unchanged", "input_normalized_files_verified"]}, indent=2))
    if not receipt["passed"]:
        raise SystemExit(1)
    return receipt


def pd_read(path):
    import csv
    with path.open() as handle:
        return list(csv.DictReader(handle))


if __name__ == "__main__":
    validate()
