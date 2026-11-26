from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

import pandas as pd

from .models import QualityStatus


class ResearchDataStore:
    """Chronological, provenance-preserving access to normalized OHLCV bars."""

    def __init__(self, manifest_path: str | Path):
        self.manifest_path = Path(manifest_path)
        self.manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        self._entries = {
            (item["symbol"], item["frequency"], item["source_id"]): item
            for item in self.manifest.get("datasets", [])
        }

    def available(self, *, qualified_only: bool = False) -> list[dict]:
        values = list(self._entries.values())
        if qualified_only:
            values = [x for x in values if x["status"] == QualityStatus.QUALIFIED.value]
        return sorted(values, key=lambda x: (x["frequency"], x["symbol"], x["source_id"]))

    def load_bars(
        self,
        symbol: str,
        *,
        frequency: str = "1d",
        source_id: str = "aswinv90_indian_market_historical_data",
        start: str | None = None,
        end: str | None = None,
        as_of: str | None = None,
        qualified_only: bool = True,
        include_flagged: bool = False,
    ) -> pd.DataFrame:
        key = (symbol, frequency, source_id)
        if key not in self._entries:
            raise KeyError(f"dataset not catalogued: {key}")
        entry = self._entries[key]
        if qualified_only and entry["status"] != QualityStatus.QUALIFIED.value:
            raise PermissionError(f"dataset is not qualified: {entry['status']}")
        if as_of is not None and end is not None and pd.Timestamp(end) > pd.Timestamp(as_of):
            raise ValueError("end date exceeds as_of boundary (future-data leakage)")
        boundary = pd.Timestamp(as_of) if as_of is not None else None
        frame = pd.read_parquet(entry["normalized_path"]).sort_values(["date", "timestamp"])
        if qualified_only:
            frame = frame[
                (frame["date"] >= pd.Timestamp(entry["qualified_start"]))
                & (frame["date"] <= pd.Timestamp(entry["qualified_end"]))
            ]
        if qualified_only and not include_flagged:
            structural = "duplicate_timestamp|unexpected_weekend|unexpected_non_session|invalid_price|invalid_volume|ohlc_inconsistent"
            frame = frame[~frame["quality_flags"].str.contains(structural, regex=True)]
        if start is not None:
            frame = frame[frame["date"] >= pd.Timestamp(start)]
        if end is not None:
            frame = frame[frame["date"] <= pd.Timestamp(end)]
        if boundary is not None:
            frame = frame[frame["date"] <= boundary]
        return frame.reset_index(drop=True)

    def synchronize(
        self,
        symbols: Iterable[str],
        *,
        field: str = "close",
        join: str = "inner",
        **load_options,
    ) -> pd.DataFrame:
        if join not in {"inner", "outer"}:
            raise ValueError("join must be 'inner' or 'outer'")
        series = []
        for symbol in symbols:
            frame = self.load_bars(symbol, **load_options)
            key = "timestamp" if load_options.get("frequency") == "1m" else "date"
            series.append(frame.set_index(key)[field].rename(symbol))
        return pd.concat(series, axis=1, join=join).sort_index()

    def metadata(self, symbol: str, frequency: str = "1d", source_id: str = "aswinv90_indian_market_historical_data") -> dict:
        return dict(self._entries[(symbol, frequency, source_id)])
