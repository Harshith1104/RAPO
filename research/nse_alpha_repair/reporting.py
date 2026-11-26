"""Immutable run receipts and read-only reporting. No model/engine imports."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from uuid import uuid4
import fcntl

from . import ENGINE_VERSION


def hash_bytes(value):
    return hashlib.sha256(value).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def classification(start, end, kind):
    if kind == "synthetic_mechanical":
        return "SYNTHETIC_MECHANICAL_NOT_MARKET_PERFORMANCE"
    if end >= "2024-01-01" and start <= "2025-12-31":
        return "NON_PRISTINE_PREVIOUSLY_EXAMINED_2024_2025"
    return "HISTORICAL_EXPLORATORY_NO_FRESH_HOLDOUT_CLAIM"


def record_evaluation(store, artifacts, *, dataset_sha256, configuration, code_version,
                      start, end, kind="synthetic_mechanical", run_id=None):
    """Publish an already explicitly evaluated result; never perform evaluation.

    Append-only receipts define each execution, including identical repeated
    configurations. Realistic execution must separately pass provenance gates.
    """
    store = Path(store)
    if not re.fullmatch(r"[0-9a-f]{64}", dataset_sha256) or not code_version:
        raise ValueError("dataset checksum and code version required")
    if kind not in {"synthetic_mechanical", "historical_exploratory", "imported_legacy"}:
        raise ValueError("fresh holdout classification requires a separate future protocol")
    if start > end:
        raise ValueError("invalid evaluation boundary")
    run_id = run_id or f"v2-{uuid4().hex}"
    if not re.fullmatch(r"[A-Za-z0-9_-]+", run_id):
        raise ValueError("invalid run identifier")
    if "summary.json" not in artifacts:
        raise ValueError("saved summary.json required")
    for name, value in artifacts.items():
        if Path(name).name != name or name in {"receipt.json", ".", ".."} or not isinstance(value, bytes):
            raise ValueError("safe artifact basename and byte payload required")
    summary = json.loads(artifacts["summary.json"])
    if not isinstance(summary, dict):
        raise ValueError("summary must be a JSON object")
    directory = store / "runs" / run_id
    directory.mkdir(parents=True, exist_ok=False)
    receipt = {"schema_version": "nse-evaluation-receipt-v2", "engine_version": ENGINE_VERSION,
               "run_id": run_id, "execution_timestamp_utc": datetime.now(timezone.utc).isoformat(),
               "dataset_sha256": dataset_sha256, "configuration_sha256": hash_bytes(canonical(configuration)),
               "configuration": configuration, "code_version": code_version,
               "start": start, "end": end, "evaluation_kind": kind,
               "holdout_classification": classification(start, end, kind),
               "artifact_checksums": {name: hash_bytes(value) for name, value in sorted(artifacts.items())}}
    for name, value in artifacts.items():
        with (directory / name).open("xb") as handle:
            handle.write(value)
    receipt_bytes = canonical(receipt)
    with (directory / "receipt.json").open("xb") as handle:
        handle.write(receipt_bytes)
    event = {"run_id": run_id, "receipt_sha256": hash_bytes(receipt_bytes),
             "kind": kind, "timestamp_utc": receipt["execution_timestamp_utc"]}
    store.mkdir(parents=True, exist_ok=True)
    with (store / "trial_registry.jsonl").open("a", encoding="utf-8") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        handle.write(json.dumps(event, sort_keys=True) + "\n")
        handle.flush()
        fcntl.flock(handle, fcntl.LOCK_UN)
    return run_id


def read_run(store, run_id):
    store = Path(store)
    if not re.fullmatch(r"[A-Za-z0-9_-]+", run_id):
        raise ValueError("invalid run identifier")
    directory = store / "runs" / run_id
    receipt_bytes = (directory / "receipt.json").read_bytes()
    receipt = json.loads(receipt_bytes)
    events = [json.loads(line) for line in (store / "trial_registry.jsonl").read_text().splitlines()]
    matches = [event for event in events if event["run_id"] == run_id]
    if len(matches) != 1 or matches[0]["receipt_sha256"] != hash_bytes(receipt_bytes):
        raise ValueError("receipt does not match append-only registry")
    if receipt["run_id"] != run_id or receipt["configuration_sha256"] != hash_bytes(canonical(receipt["configuration"])):
        raise ValueError("receipt/configuration checksum mismatch")
    for name, checksum in receipt["artifact_checksums"].items():
        path = directory / name
        if not path.is_file():
            raise FileNotFoundError(f"required saved artifact missing: {name}; reporting cannot regenerate it")
        if hash_bytes(path.read_bytes()) != checksum:
            raise ValueError(f"artifact checksum mismatch: {name}")
    return receipt, json.loads((directory / "summary.json").read_text())


def render_report(store, run_id, destination):
    receipt, summary = read_run(store, run_id)
    destination = Path(destination).resolve()
    immutable_run = (Path(store) / "runs").resolve()
    if destination == immutable_run or immutable_run in destination.parents or destination == (Path(store) / "trial_registry.jsonl").resolve():
        raise ValueError("reports cannot overwrite evaluation artifacts")
    lines = ["# Saved evaluation report", "", f"Run: {run_id}",
             f"Classification: {receipt['holdout_classification']}",
             f"Configuration SHA-256: {receipt['configuration_sha256']}", ""]
    lines += [f"- {key}: {json.dumps(value, sort_keys=True)}" for key, value in sorted(summary.items())]
    payload = ("\n".join(lines) + "\n").encode()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(payload)
    return hash_bytes(payload)


def report_legacy_archive(root=".", destination=None):
    """Read protected old summaries only; do not import the old experiment code."""
    import csv
    root = Path(root).resolve()
    checkpoint = json.loads((root / "outputs/nse_a3_4_1/checkpoint/before.json").read_text())
    archive = root / "outputs/nse_a3_3"
    destination = Path(destination) if destination else root / "outputs/nse_a3_4_1/reports/a3_3_saved_summary.md"
    destination = destination.resolve()
    if destination == archive or archive in destination.parents or destination.relative_to(root).as_posix() in checkpoint["files"]:
        raise ValueError("report destination must not overwrite protected evidence")
    tables = []
    for period in ["validation", "final"]:
        path = archive / f"{period}_summary.csv"
        name = str(path.relative_to(root))
        payload = path.read_bytes()
        if hash_bytes(payload) != checkpoint["files"][name]:
            raise ValueError(f"archived summary changed: {name}")
        values = list(csv.DictReader(payload.decode().splitlines()))
        if not values:
            raise ValueError("empty archived summary")
        tables.extend([f"## Archived {period}", "", "| Strategy | Annualized return | Sharpe |", "|---|---:|---:|"])
        for row in values:
            tables.append(f"| {row['strategy']} | {row['annualized_return']} | {row['sharpe']} |")
        tables.append("")
    text = "# Archived A3.3 results — presentation only\n\n2024–2025 is NON-PRISTINE, previously examined. Legacy execution count is unverified.\n\n" + "\n".join(tables) + "\n"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(text)
    return hash_bytes(text.encode())
