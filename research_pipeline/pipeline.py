from __future__ import annotations

import csv
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .adapters import normalize_daily, read_tabular
from .integrity import sha256_file
from .models import MANIFEST_VERSION, QualityMetrics, SourceRecord
from .quality import audit_bars


def compare_daily_sources(
    left: pd.DataFrame,
    right: pd.DataFrame,
    *,
    close_relative_threshold: float = 0.01,
    volume_relative_threshold: float = 0.10,
) -> pd.DataFrame:
    """Report disagreements; neither source is treated as authoritative."""
    fields = ["date", "close", "volume", "adjusted_close"]
    merged = left[fields].merge(right[fields], on="date", suffixes=("_left", "_right"))
    merged["close_relative_difference"] = (
        (merged["close_left"] - merged["close_right"]).abs()
        / merged[["close_left", "close_right"]].abs().max(axis=1).replace(0, pd.NA)
    )
    merged["volume_relative_difference"] = (
        (merged["volume_left"] - merged["volume_right"]).abs()
        / merged[["volume_left", "volume_right"]].abs().max(axis=1).replace(0, pd.NA)
    )
    merged["close_mismatch"] = merged["close_relative_difference"] > close_relative_threshold
    merged["volume_mismatch"] = merged["volume_relative_difference"] > volume_relative_threshold
    return merged


def _quality_entry(metrics: QualityMetrics) -> dict:
    return metrics.to_dict()


def build_daily_catalogue(
    *,
    raw_dir: Path,
    normalized_dir: Path,
    quality_dir: Path,
    quarantine_dir: Path,
    source: SourceRecord,
    catalogue_path: Path,
    manifest_path: Path,
) -> dict:
    normalized_dir.mkdir(parents=True, exist_ok=True)
    quality_dir.mkdir(parents=True, exist_ok=True)
    quarantine_dir.mkdir(parents=True, exist_ok=True)
    metrics_list: list[QualityMetrics] = []
    errors: list[dict] = []

    candidates = [
        (path, path.stem.removesuffix("_NS"), "equity", "EQ")
        for path in sorted(raw_dir.glob("*_NS.parquet"))
    ]
    index_dir = raw_dir.parent / "INDICES"
    candidates.extend(
        (path, path.stem, "index", None)
        for path in (index_dir / "NIFTY_50.parquet", index_dir / "INDIA_VIX.parquet")
        if path.is_file()
    )
    for raw_path, symbol, instrument_type, series in candidates:
        try:
            source_frame = read_tabular(raw_path)
            normalized = normalize_daily(
                source_frame,
                source_id=source.source_id,
                symbol=symbol,
                instrument_type=instrument_type,
                trading_series=series,
            )
            metrics = audit_bars(
                normalized,
                source_id=source.source_id,
                symbol=symbol,
                qualification_start="2017-01-01",
                qualification_end="2025-12-31",
            )
            normalized_path = normalized_dir / f"{symbol}.parquet"
            normalized.to_parquet(normalized_path, index=False)
            metrics.raw_path = str(raw_path.resolve())
            metrics.normalized_path = str(normalized_path.resolve())
            metrics.sha256 = sha256_file(raw_path)
            metrics.size_bytes = raw_path.stat().st_size
            metrics.source_status = source.status.value
            metrics.license = source.license
            metrics.research_permission = source.permission
            (quality_dir / f"{symbol}.json").write_text(
                json.dumps(metrics.to_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            metrics_list.append(metrics)
        except Exception as exc:  # quarantine remains non-destructive
            marker = {
                "source_path": str(raw_path.resolve()),
                "reason": str(exc),
                "quarantined_at": datetime.now(timezone.utc).isoformat(),
            }
            marker_path = quarantine_dir / f"{raw_path.name}.json"
            marker_path.write_text(json.dumps(marker, indent=2) + "\n", encoding="utf-8")
            errors.append(marker)

    fieldnames = list(QualityMetrics.__dataclass_fields__.keys())
    catalogue_path.parent.mkdir(parents=True, exist_ok=True)
    with catalogue_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for metrics in metrics_list:
            row = asdict(metrics)
            row["status"] = metrics.status.value
            row["reasons"] = "; ".join(metrics.reasons)
            writer.writerow(row)

    manifest = {
        "manifest_version": MANIFEST_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "sources": [source.to_dict()],
        "datasets": [_quality_entry(item) for item in metrics_list],
        "quarantined": errors,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest
