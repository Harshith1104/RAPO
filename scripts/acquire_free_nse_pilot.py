#!/usr/bin/env python3
from __future__ import annotations

import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research_pipeline.acquisition import download  # noqa: E402
from research_pipeline.models import DownloadSpec  # noqa: E402


REPOSITORY = "aswinv90/indian-market-historical-data"
REVISION = "71cce270fbdcca7f94f360f41f3e423725c9734a"
SYMBOLS = (
    "RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "TCS", "BHARTIARTL", "ITC", "LT",
    "SBIN", "AXISBANK", "KOTAKBANK", "HINDUNILVR", "BAJFINANCE", "MARUTI", "SUNPHARMA",
    "TITAN", "ASIANPAINT", "NTPC", "POWERGRID", "ULTRACEMCO", "ONGC", "DIVISLAB",
    "TATASTEEL", "WIPRO", "HCLTECH", "TECHM", "DRREDDY", "CIPLA", "COALINDIA",
    "ADANIPORTS", "BAJAJ-AUTO", "BAJAJFINSV", "BRITANNIA", "EICHERMOT", "GRASIM",
    "HINDALCO", "INDUSINDBK", "JSWSTEEL", "NESTLEIND", "APOLLOHOSP",
)
EXTRA_PATHS = (
    "data/INDICES/NIFTY_50.parquet",
    "data/INDICES/INDIA_VIX.parquet",
    "data/INDICES/index_list.csv",
    "data/CORPORATE_ACTIONS/corporate_actions.parquet",
    "LICENSE",
    "README.md",
)


def main() -> int:
    raw_root = ROOT / "research_data/raw/indian_daily"
    raw_nse = raw_root / "NSE"
    raw_nse.mkdir(parents=True, exist_ok=True)
    tree_url = f"https://api.github.com/repos/{REPOSITORY}/git/trees/{REVISION}?recursive=1"
    response = requests.get(tree_url, timeout=60)
    response.raise_for_status()
    tree = {item["path"]: item for item in response.json()["tree"] if item["type"] == "blob"}
    wanted = [f"data/NSE/{symbol}_NS.parquet" for symbol in SYMBOLS] + list(EXTRA_PATHS)
    absent = sorted(set(wanted).difference(tree))
    if absent:
        raise RuntimeError(f"source revision is missing expected files: {absent}")
    estimate = sum(int(tree[path]["size"]) for path in wanted)
    free = shutil.disk_usage(ROOT).free
    if estimate > 5 * 1024**3:
        raise RuntimeError("pilot exceeds the 5 GiB approval threshold")
    if free < estimate * 3:
        raise RuntimeError(f"insufficient free disk: need safety allowance for {estimate} source bytes")

    receipt = {
        "receipt_version": "free-nse-download-v1",
        "repository": REPOSITORY,
        "revision": REVISION,
        "downloaded_at": datetime.now(timezone.utc).isoformat(),
        "estimated_bytes": estimate,
        "files": [],
    }
    for path in wanted:
        relative = Path(path)
        destination = raw_root / (Path(*relative.parts[1:]) if relative.parts[0] == "data" else Path("source", relative))
        url = f"https://raw.githubusercontent.com/{REPOSITORY}/{REVISION}/{path}"
        result = download(
            DownloadSpec(
                source_id="aswinv90_indian_market_historical_data",
                url=url,
                destination=destination,
                expected_size=int(tree[path]["size"]),
            )
        )
        receipt["files"].append(
            {**result.__dict__, "source_path": path, "git_blob_sha1": tree[path]["sha"], "url": url}
        )
    receipt_path = ROOT / "research_data/manifests/indian_daily_download_receipt.json"
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"verified {len(receipt['files'])} files ({sum(x['size_bytes'] for x in receipt['files'])} bytes)")
    print(receipt_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
