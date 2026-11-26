import json
from pathlib import Path

import pytest

from research.nse_alpha_repair.reporting import record_evaluation, render_report, read_run


def publish(store, **kwargs):
    return record_evaluation(store, {"summary.json": b'{"nav":100,"units":"synthetic"}', "nav.json": b'[100]'},
                             dataset_sha256="a" * 64, configuration={"engine": "v2"}, code_version="fixture_code_hash",
                             start="2024-01-01", end="2025-12-31", **kwargs)


def test_reporting_is_byte_stable_and_leaves_evaluation_unchanged(tmp_path):
    run_id = publish(tmp_path)
    before = {str(path): path.read_bytes() for path in tmp_path.rglob("*") if path.is_file()}
    destination = tmp_path / "reports/view.md"
    one = render_report(tmp_path, run_id, destination)
    two = render_report(tmp_path, run_id, destination)
    assert one == two
    assert before == {name: Path(name).read_bytes() for name in before}


def test_missing_saved_artifact_fails_without_regeneration(tmp_path):
    run_id = publish(tmp_path)
    path = tmp_path / "runs" / run_id / "nav.json"
    path.unlink()
    with pytest.raises(FileNotFoundError, match="cannot regenerate"):
        render_report(tmp_path, run_id, tmp_path / "reports/view.md")
    assert not path.exists()


def test_receipt_and_artifact_tampering_rejected(tmp_path):
    run_id = publish(tmp_path)
    path = tmp_path / "runs" / run_id / "summary.json"
    path.write_text('{"nav":9000}')
    with pytest.raises(ValueError, match="checksum"):
        read_run(tmp_path, run_id)


def test_receipt_tampering_rejected(tmp_path):
    run_id = publish(tmp_path)
    path = tmp_path / "runs" / run_id / "receipt.json"
    record = json.loads(path.read_text())
    record["holdout_classification"] = "fresh"
    path.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="registry"):
        read_run(tmp_path, run_id)


def test_same_execution_id_cannot_be_overwritten(tmp_path):
    publish(tmp_path, run_id="fixed_fixture")
    with pytest.raises(FileExistsError):
        publish(tmp_path, run_id="fixed_fixture")


def test_repeated_explicit_evaluations_have_different_ids_and_complete_registry(tmp_path):
    one, two = publish(tmp_path), publish(tmp_path)
    assert one != two
    events = [json.loads(x) for x in (tmp_path / "trial_registry.jsonl").read_text().splitlines()]
    assert {item["run_id"] for item in events} == {one, two}
    receipt, _ = read_run(tmp_path, one)
    assert receipt["execution_timestamp_utc"] and len(receipt["configuration_sha256"]) == 64
    assert receipt["code_version"] and receipt["artifact_checksums"]


def test_exposed_period_never_becomes_fresh_holdout(tmp_path):
    run_id = publish(tmp_path, kind="historical_exploratory")
    receipt, _ = read_run(tmp_path, run_id)
    assert receipt["holdout_classification"] == "NON_PRISTINE_PREVIOUSLY_EXAMINED_2024_2025"


def test_report_cannot_overwrite_run_receipt(tmp_path):
    run_id = publish(tmp_path)
    with pytest.raises(ValueError, match="overwrite"):
        render_report(tmp_path, run_id, tmp_path / "runs" / run_id / "receipt.json")


def test_report_cannot_overwrite_trial_registry(tmp_path):
    run_id = publish(tmp_path)
    with pytest.raises(ValueError, match="overwrite"):
        render_report(tmp_path, run_id, tmp_path / "trial_registry.jsonl")


def test_report_rejects_missing_summary(tmp_path):
    with pytest.raises(ValueError, match="summary"):
        record_evaluation(tmp_path, {}, dataset_sha256="a" * 64, configuration={},
                          code_version="v2", start="2020-01-01", end="2020-01-02")
