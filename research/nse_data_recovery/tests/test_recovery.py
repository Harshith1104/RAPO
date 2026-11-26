import copy
import io
import json
from pathlib import Path
import urllib.request

import pandas as pd
import pytest

from research.nse_data_recovery.controls import acquire, classify, digest, json_new, validate_request, validate_snapshot
from research.nse_data_recovery.runner import run
from research.nse_recovery_stage25d.batch import RecoveryStore, merge, provenance, read_source
from research.nse_provenance_stage25.pipeline import clock
from research.nse_provenance_stage25.controls import ProvenanceError, permit_feature
from research.nse_return_bridge.bridge import certify_files, validate_pair

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "outputs/nse_a3_5_data_recovery/v1"


def request(**kw):
    return dict(dict(url="https://huggingface.co/api/datasets/tejhq/indian-markets", filename="metadata.json",
                     kind="repository_metadata", access="public", permission="approved_for_requested_use", max_bytes=1000), **kw)


@pytest.mark.parametrize("changes", [
    {"url": "https://nseindia.com.evil.example/file"}, {"url": "http://www.nseindia.com/file"},
    {"url": "https://user:pass@www.nseindia.com/file"}, {"url": "https://www.nseindia.com/file?access_token=SECRET"},
    {"permission": "MIT_label_only"}, {"access": "login_required"}, {"known_blocked": True},
    {"filename": "../escape"}, {"max_bytes": 1_000_000_001}, {"kind": "unknown"},
    {"kind": "market_data"},
    {"url": "https://huggingface.co/data.parquet", "kind": "documentation"},
])
def test_fail_closed_requests(changes):
    with pytest.raises(ValueError):
        validate_request(request(**changes))


def test_default_is_dry_no_network(tmp_path, monkeypatch):
    monkeypatch.setattr(urllib.request, "build_opener", lambda *x: pytest.fail("network in dry-run"))
    assert acquire(request(), tmp_path)["status"] == "DRY_RUN"
    assert not list(tmp_path.iterdir())


def test_budget_and_whole_batch_validation(tmp_path):
    with pytest.raises(ValueError):
        validate_request(request(), used=100_000_000)
    m = {"schema_version": "bounded-recovery-requests-v1", "requests": [request(), request(permission="unknown")]}
    with pytest.raises(ValueError):
        run(m, tmp_path, execute=True)
    assert not list(tmp_path.iterdir())


def test_scope_across_files(tmp_path):
    rows = [request(kind="market_data", provider_id="tejhq", symbols=[s], dates=["2023-06-15"],
                    rights_evidence="synthetic-review", expected_sha256="0"*64) for s in ["A", "B", "C", "D"]]
    with pytest.raises(ValueError, match="combined"):
        run({"schema_version": "bounded-recovery-requests-v1", "requests": rows}, tmp_path)


def test_exact_hash_resume_and_duplicate_conflict(tmp_path):
    f = tmp_path / "metadata.json"
    f.write_bytes(b"test")
    assert acquire(request(expected_sha256=digest(f)), tmp_path, execute=True)["status"] == "RESUMED_VERIFIED_COMPLETE"
    with pytest.raises(ValueError):
        acquire(request(expected_sha256="0"*64), tmp_path, execute=True)
    with pytest.raises(FileExistsError):
        json_new(f, {"no": "overwrite"})


def test_interrupted_alias_never_overwrites_protected_file(tmp_path):
    import os
    original = tmp_path / "protected"
    original.write_bytes(b"unchanged")
    part = tmp_path / "metadata.json.part"
    part.symlink_to(original)
    with pytest.raises(ValueError, match="alias"):
        acquire(request(), tmp_path, execute=True)
    part.unlink()
    os.link(original, part)
    with pytest.raises(ValueError, match="alias"):
        acquire(request(), tmp_path, execute=True)
    assert original.read_bytes() == b"unchanged"


class Response(io.BytesIO):
    status = 200
    headers = {}
    url = "https://huggingface.co/api/datasets/tejhq/indian-markets"


@pytest.mark.parametrize("mode", ["good", "hash", "oversize", "interrupted"])
def test_atomic_transfer(tmp_path, monkeypatch, mode):
    import hashlib
    r = Response(b"test")
    if mode == "interrupted":
        r.headers = {"Content-Length": "8"}
    class Opener:
        def open(self, *a, **kw):
            return r
    monkeypatch.setattr(urllib.request, "build_opener", lambda *a: Opener())
    item = request(expected_sha256=hashlib.sha256(b"test").hexdigest())
    if mode == "hash": item["expected_sha256"] = "0"*64
    if mode == "oversize": item["max_bytes"] = 2
    (tmp_path / "metadata.json.part").write_bytes(b"stale interrupted transfer")
    if mode == "good":
        assert acquire(item, tmp_path, execute=True)["status"] == "ACQUIRED"
        assert (tmp_path / "metadata.json").read_bytes() == b"test"
    else:
        with pytest.raises(ValueError):
            acquire(item, tmp_path, execute=True)
        assert not (tmp_path / "metadata.json").exists()


def snapshot():
    return dict(instrument="NSE_EQ|INE002A01018", timestamp="2023-06-15T10:00:00+05:30",
                session="2023-06-15", bids=[[100., 10], [99., 5]], asks=[[101., 10], [102., 5]], connection=1, sequence=1)


@pytest.mark.parametrize("change", [
    {"instrument": ""}, {"timestamp": "2023-06-15T10:00:00"}, {"session": "2023-06-16"},
    {"bids": [[100., -1]]}, {"bids": [[99., 5], [100., 5]]}, {"asks": [[102., 5], [101., 5]]},
    {"asks": [[99., 5]]}, {"bids": [[float("nan"), 5]]}, {"asks": []},
])
def test_depth_integrity(change):
    r = snapshot(); r.update(change)
    with pytest.raises(ValueError): validate_snapshot(r)


def test_depth_sequence_reconnect_reset():
    a = snapshot(); b = dict(a, timestamp="2023-06-15T10:00:01+05:30", sequence=3)
    with pytest.raises(ValueError): validate_snapshot(b, a)
    assert validate_snapshot(dict(b, gap_flag=True), a)["gap_flag"]
    b.update(sequence=2, connection=2)
    with pytest.raises(ValueError): validate_snapshot(b, a)
    b.update(timestamp="2023-06-16T10:00:00+05:30", session="2023-06-16", sequence=1)
    with pytest.raises(ValueError): validate_snapshot(b, a)
    assert not validate_snapshot(dict(b, session_reset=True), a)["queue_reconstruction"]
    with pytest.raises(ValueError):
        validate_snapshot(dict(a, session="2023-06-14", timestamp="2023-06-14T10:00:00+05:30", session_reset=True), b)


def test_classification_does_not_promote_depth_ticks_or_bars():
    assert classify(["bid_price", "ask_price", "bid_quantity", "ask_quantity"]) == "MBP"
    assert classify(["timestamp", "trade_price", "trade_quantity"]) == "TRADE_PRINTS"
    assert classify(["open", "high", "low", "close", "volume"]).startswith("OHLCV")
    assert classify(["order_id", "timestamp"]) == "UNCLASSIFIED"
    assert classify(["order_id", "event_type", "sequence", "timestamp", "trade_order_reference"]).startswith("MBO_CANDIDATE")


def test_real_archives_old_hashes_and_new_provenance():
    sources = json.loads((OUT / "source_manifest.json").read_text())
    assert len(sources) == 5
    for s in sources: assert digest(s["path"]) == s["sha256"]
    assert next(s for s in sources if s["session"] == "2023-01-16")["sha256"] == "0e6647522a43a0401bb9480e178b94e3d2bf24805011de2dd108e4a54fcabcf3"
    assert next(s for s in sources if s["session"] == "2023-06-15")["sha256"] == "872d0bbc89f2575cbafd5f1fc082113228f5487ec4e0c3f8f613c34bb38479f4"
    for name in ("cm14JUN2023bhav.csv.zip", "cm16JUN2023bhav.csv.zip"):
        p = ROOT / name
        assert not provenance(p, read_source(p, clock()), ROOT)["accepted"]


def test_no_capability_upgrade_without_complete_evidence(tmp_path):
    with pytest.raises(ProvenanceError):
        certify_files(ROOT, ROOT/"cm14JUN2023bhav.csv.zip", ROOT/"cm15JUN2023bhav.csv.zip", "TCS", tmp_path/"absent.json", "dividend_entitlement_total_return")
    for cap in ("VERIFIED_ANALYTICAL_RETURN", "execution", "simulated_fill", "certified_performance"):
        with pytest.raises(ProvenanceError): RecoveryStore(OUT).read("TCS", "2023-06-15", cap)


def test_known_discrepancies_not_relabelled_raw():
    r = pd.read_csv(OUT / "price_reconciliation.csv")
    june = r[r.date.isin(["2023-06-14", "2023-06-15", "2023-06-16"])]
    assert len(june) == 15
    assert june[june.symbol == "HDFCBANK"].vendor_price_ratio.between(.49999, .50001).all()
    assert june[june.symbol == "RELIANCE"].vendor_price_ratio.between(.4614, .4616).all()
    assert (june[june.symbol.isin(["ICICIBANK", "INFY", "TCS"])].status == "MATCH").all()


def test_calendar_missing_session_and_publication():
    c = clock()
    assert pd.Timestamp("2023-06-28") in c and pd.Timestamp("2023-06-29") not in c
    p = dict(session="2023-06-14", symbol="TCS", series="EQ")
    with pytest.raises(ProvenanceError): validate_pair(p, dict(p, session="2023-06-16"), c)
    with pytest.raises(ProvenanceError): permit_feature("2023-06-15", "2023-06-15", c)
    with pytest.raises(ProvenanceError): validate_pair(p, dict(p, session="2023-06-15", series="BE"), c)


def test_duplicate_conflicts_atomic():
    p = dict(symbol="TCS", date="2023-06-15", series="EQ", open=1, high=2, low=1, close=2, volume=100, isin="INE467B01029", source_sha256="A")
    original = copy.deepcopy(p)
    assert len(merge([p], [dict(p, source_sha256="B")])) == 1
    with pytest.raises(ProvenanceError): merge([p], [dict(p, close=1.5)])
    assert p == original
