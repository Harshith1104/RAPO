"""Bounded real Hub transfers at one revision; no credentials or remote code."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import time
import urllib.request

from research.nse_data_recovery.controls import digest, json_new, write_new

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs/nse_a3_5_direct/v1"
DATA = ROOT / "research_data/free_sources/v1"
REPO = "tejhq/indian-markets"
BASE = "https://huggingface.co"


def metadata(url, filename, limit=2_000_000):
    with urllib.request.urlopen(url, timeout=15) as r:
        payload = r.read(limit + 1)
    if len(payload) > limit:
        raise ValueError("metadata byte ceiling")
    write_new(OUT / filename, payload)
    return payload


def setup():
    if shutil.disk_usage(ROOT).free < 500_000_000:
        raise ValueError("insufficient disk")
    info = json.loads(metadata(BASE+"/api/datasets/"+REPO, "hub_info.json"))
    rev = info["sha"]
    tree = json.loads(metadata(BASE+"/api/datasets/"+REPO+"/tree/"+rev+"?recursive=true&limit=1000", "hub_tree.json"))
    card = metadata(BASE+"/datasets/"+REPO+"/raw/"+rev+"/README.md", "publisher_README.md").decode()
    if info.get("gated") or info.get("private") or info.get("cardData", {}).get("license") != "mit":
        raise ValueError("source access/permission requires new review")
    if "Source and license" not in card or "Redistribution as cleaned parquet is permitted" not in card:
        raise ValueError("expected publisher data grant absent; do not infer rights from code MIT")
    json_new(OUT/"permission_review.json", dict(schema_version="direct-permission-v1", reviewed_at_utc=datetime.now(timezone.utc).isoformat(),
        publisher_url=BASE+"/datasets/"+REPO, revision=rev, card_sha256=digest(OUT/"publisher_README.md"),
        access="public ungated files", local_use="PROCEED_PRIVATE_EDUCATIONAL_EXPLORATORY_USE_BASED_ON_PUBLISHER_DATA_GRANT_AND_USER_SCOPE",
        basis="dataset card separately asserts exchange-derived data redistribution permission; not merely pipeline MIT",
        limitations="underlying exchange authority not independently established; no public redistribution/commercial licence or independent price/return certification inferred",
        research_scope="2017-2023; 40 fixed survivor equities; no execution/PnL or HMM promotion",
        source_budget_bytes=2_000_000_000, aggregate_budget_bytes=3_000_000_000,
        actual_free_bytes_before=shutil.disk_usage(ROOT).free))
    return rev, tree


def download_one(filename, rev, tree, receipts):
    item = next(x for x in tree if x["path"] == filename and x["type"] == "file")
    expected = item.get("lfs", {}).get("oid")
    if not expected or len(expected) != 64:
        raise ValueError("missing published content hash")
    if sum(r.get("bytes", 0) for r in receipts if r.get("status") in {"DOWNLOADED", "EXISTING_VERIFIED"}) + item["size"] > 2_000_000_000:
        raise ValueError("source budget exceeded")
    target = DATA / "raw/tejhq" / filename
    if target.exists():
        if digest(target) != expected:
            raise ValueError("existing original hash conflict")
        return dict(filename=filename, path=str(target), status="EXISTING_VERIFIED", sha256=expected, bytes=target.stat().st_size)
    os.environ["HF_HUB_DISABLE_TELEMETRY"] = "1"
    os.environ["HF_HUB_DISABLE_XET"] = "1"
    os.environ["HF_HUB_ETAG_TIMEOUT"] = "10"
    os.environ["HF_HUB_DOWNLOAD_TIMEOUT"] = "30"
    from huggingface_hub import hf_hub_download
    url = f"{BASE}/datasets/{REPO}/resolve/{rev}/{filename}"
    started = datetime.now(timezone.utc).isoformat()
    attempts = []
    try:
        path = hf_hub_download(repo_id=REPO, filename=filename, repo_type="dataset", revision=rev,
                               token=False, local_dir=DATA/"raw/tejhq")
        attempts.append(dict(url=url, status="SUCCESS_HUB_CLIENT"))
    except Exception as exc:
        status = getattr(getattr(exc, "response", None), "status_code", None)
        attempts.append(dict(url=url, status="FAILED", http_status=status, error_type=type(exc).__name__))
        if status in {401,403,429}:
            return dict(filename=filename, status="ACCESS_DENIED_STOP_SOURCE", attempts=attempts)
        # Only the publisher's explicitly supplied public endpoint; never a
        # mirror, proxy, authentication workaround or denial fallback.
        fallback = "https://data.tejhq.dev/"+filename
        target.parent.mkdir(parents=True, exist_ok=True)
        part = target.with_suffix(target.suffix+".part")
        try:
            with urllib.request.urlopen(fallback, timeout=30) as r:
                payload = r.read(item["size"]+1)
            if len(payload) != item["size"]:
                raise ValueError("unexpected R2 length")
            write_new(part, payload)
            if digest(part) != expected:
                raise ValueError("R2 bytes do not match pinned Hub hash")
            os.link(part, target)
            part.unlink()
            path = target
            attempts.append(dict(url=fallback,status="SUCCESS_DOCUMENTED_R2"))
        except Exception as error:
            attempts.append(dict(url=fallback,status="FAILED",error_type=type(error).__name__,reason=str(error)[:300]))
            return dict(filename=filename,status="FAILED_BOUNDED_BOTH_ENDPOINTS",attempts=attempts)
    if digest(path) != expected or Path(path).stat().st_size != item["size"]:
        raise ValueError("download hash/size mismatch; do not normalize")
    return dict(filename=filename, path=str(path), status="DOWNLOADED", source_url=attempts[-1]["url"],
                revision=rev, started_utc=started, finished_utc=datetime.now(timezone.utc).isoformat(),
                sha256=digest(path), expected_lfs_sha256=expected, bytes=item["size"], attempts=attempts,
                provider="TejHQ; publisher claims exchange-derived", independent_certification=False)


def main(pilot=True):
    if (OUT/"hub_info.json").exists():
        rev=json.loads((OUT/"hub_info.json").read_text())["sha"]
        tree=json.loads((OUT/"hub_tree.json").read_text())
    else:
        rev,tree=setup()
    prior=[]
    if not pilot:
        gate=json.loads((OUT/"pilot_gate.json").read_text())
        if not gate["basic_checks_pass"] or not gate["bulk_permitted"]:
            raise ValueError("pilot gate failed")
        prior=json.loads((OUT/"pilot_downloads.json").read_text())["files"]
        if digest(prior[0]["path"])!=gate["source_sha256"]:
            raise ValueError("pilot source changed")
    receipt_path=OUT/("pilot_downloads.json" if pilot else "development_downloads.json")
    if receipt_path.exists():
        raise FileExistsError("completed transfer receipt exists; inspect, do not overwrite")
    files=["nse/year=2023/nse_2023.parquet"] if pilot else [
        *[f"nse/year={y}/nse_{y}.parquet" for y in range(2017,2023)],
        *[f"actions/nse_{y}.parquet" for y in range(2017,2024)],
        *[f"prices_adjusted/nse_{y}.parquet" for y in range(2017,2024)],
        "symbol_history/nse.parquet"]
    receipts=[]
    for filename in files:
        r=download_one(filename,rev,tree,prior+receipts);receipts.append(r)
        print(filename,r["status"],r.get("bytes"),flush=True)
        if r["status"].startswith(("ACCESS_DENIED", "FAILED")):
            break
        time.sleep(1)
    json_new(receipt_path,dict(schema_version="direct-downloads-v1",revision=rev,files=receipts,
                               total_bytes=sum(x.get("bytes",0) for x in receipts)))


if __name__ == "__main__":
    main()
