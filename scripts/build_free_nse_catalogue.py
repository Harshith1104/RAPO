#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research_pipeline.models import SourceRecord, SourceStatus  # noqa: E402
from research_pipeline.pipeline import build_daily_catalogue  # noqa: E402


def main() -> int:
    sources = [
        SourceRecord(
            source_id="aswinv90_indian_market_historical_data",
            url="https://github.com/aswinv90/indian-market-historical-data",
            status=SourceStatus.DOWNLOADED,
            license="NON-COMMERCIAL RESEARCH AND PERSONAL USE LICENSE",
            permission="personal, non-commercial, and educational research only; attribution required; no website redistribution",
            frequency="1d",
            published_size_bytes=1086132253,
            revision="71cce270fbdcca7f94f360f41f3e423725c9734a",
            notes="40-equity plus two-index pilot; source pipeline uses yfinance/Yahoo; 13,688,083 downloaded bytes including metadata and corporate actions",
        ),
        SourceRecord(
            source_id="kaggle_hk7797_stock_market_india",
            url="https://www.kaggle.com/datasets/hk7797/stock-market-india",
            status=SourceStatus.AUTH_REQUIRED,
            license="CC BY-NC-SA 4.0 (as reported by Kaggle API)",
            permission="non-commercial use with attribution and share-alike; verify underlying-data terms before redistribution",
            frequency="1m",
            published_size_bytes=6216364607,
            revision="version 6; 2021-01-02",
            notes="not downloaded: no credentials; full dataset also exceeds the 5 GiB approval threshold; authenticated per-file pilot is supported",
        ),
        SourceRecord(
            source_id="rahulkanadia_indianmarkets_databackfill",
            url="https://github.com/rahulkanadia/IndianMarkets_DataBackfill",
            status=SourceStatus.PERMISSION_UNCLEAR,
            license=None,
            permission="no repository license and no documented upstream provider; permission required before acquisition",
            frequency="1m",
            published_size_bytes=5869464065,
            revision="af4d583e9bc0b5d7567b33bd5ec575cee5cbae3a",
            notes="554 direct Git blobs, including five requested pilot symbols; not downloaded",
        ),
        SourceRecord(
            source_id="debaonline4u_nse_data",
            url="https://github.com/debaonline4u/NSE-Data",
            status=SourceStatus.PERMISSION_UNCLEAR,
            license=None,
            permission="repository author disclaims ownership of linked Drive data; no usable grant found",
            frequency="1m/3m/5m/10m/15m/30m/60m/1d",
            published_size_bytes=6979321856,
            revision="d2b152d36c8d246fceb90707562870db619c7097",
            notes="6.5 GB linked collection not downloaded; no quota bypass or mirror used",
        ),
    ]
    manifest = build_daily_catalogue(
        raw_dir=ROOT / "research_data/raw/indian_daily/NSE",
        normalized_dir=ROOT / "research_data/normalized/daily/aswinv90",
        quality_dir=ROOT / "research_data/quality/aswinv90",
        quarantine_dir=ROOT / "research_data/quarantine/aswinv90",
        source=sources[0],
        catalogue_path=ROOT / "FREE_NSE_DATA_CATALOGUE.csv",
        manifest_path=ROOT / "FREE_NSE_DATA_MANIFEST.json",
    )
    manifest["sources"] = [source.to_dict() for source in sources]
    manifest["auxiliary_assets"] = {
        "download_receipt": str((ROOT / "research_data/manifests/indian_daily_download_receipt.json").resolve()),
        "corporate_actions": {
            "path": str((ROOT / "research_data/raw/indian_daily/CORPORATE_ACTIONS/corporate_actions.parquet").resolve()),
            "records": 43797,
            "first_ex_date": "1995-01-04",
            "last_ex_date": "2026-10-28",
            "note": "includes announced future actions; not all rows are equities",
        },
    }
    (ROOT / "FREE_NSE_DATA_MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    summary: dict[str, int] = {}
    for item in manifest["datasets"]:
        summary[item["status"]] = summary.get(item["status"], 0) + 1
    print(json.dumps({"datasets": len(manifest["datasets"]), "quality": summary, "quarantined": len(manifest["quarantined"])}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
