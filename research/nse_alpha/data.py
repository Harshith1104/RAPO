from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from research_pipeline.loader import ResearchDataStore
from .config import ResearchConfig


SURVIVORSHIP_WARNING = (
    "Retrospective fixed panel: membership is not point-in-time and results are "
    "not survivorship-bias-free or a historically investable NSE index replica."
)


@dataclass
class ResearchPanel:
    adjusted_close: pd.DataFrame
    adjusted_open: pd.DataFrame
    raw_open: pd.DataFrame
    raw_close: pd.DataFrame
    volume: pd.DataFrame
    available: pd.DataFrame
    adjustment_factor: pd.DataFrame
    nifty_adjusted_close: pd.Series
    nifty_adjusted_open: pd.Series
    vix_close: pd.Series
    symbols: tuple[str, ...]
    provenance: pd.DataFrame
    manifest_sha256: str
    warning: str = SURVIVORSHIP_WARNING

    @property
    def close_returns(self) -> pd.DataFrame:
        return self.adjusted_close.pct_change(fill_method=None)

    @property
    def overnight_returns(self) -> pd.DataFrame:
        previous = self.adjusted_close.shift(1)
        return self.adjusted_open.divide(previous).subtract(1)

    @property
    def intraday_returns(self) -> pd.DataFrame:
        return self.adjusted_close.divide(self.adjusted_open).subtract(1)


def _manifest_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _instrument_frame(store: ResearchDataStore, symbol: str, config: ResearchConfig) -> pd.DataFrame:
    frame = store.load_bars(
        symbol,
        source_id=config.source_id,
        start=config.qualified_start,
        end=config.holdout_end,
        as_of=config.holdout_end,
        qualified_only=True,
    ).set_index("date").sort_index()
    required = {"open", "close", "adjusted_close", "volume"}
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"{symbol}: missing required columns {sorted(missing)}")
    factor = frame["adjusted_close"].divide(frame["close"])
    if (factor <= 0).any() or not np.isfinite(factor.dropna()).all():
        raise ValueError(f"{symbol}: invalid adjustment factor")
    frame["adjustment_factor"] = factor
    frame["adjusted_open"] = frame["open"] * factor
    return frame


def load_research_panel(config: ResearchConfig, *, symbols: list[str] | None = None) -> ResearchPanel:
    config.validate()
    manifest_path = Path(config.manifest_path).resolve()
    store = ResearchDataStore(manifest_path)
    entries = [
        row for row in store.available(qualified_only=True)
        if row["frequency"] == "1d"
        and row["source_id"] == config.source_id
        and row.get("instrument_type") == "equity"
        and row["symbol"] not in {"NIFTY_50", "INDIA_VIX"}
    ]
    catalogued = tuple(sorted(row["symbol"] for row in entries))
    chosen = tuple(symbols) if symbols is not None else catalogued
    unknown = set(chosen).difference(catalogued)
    if unknown:
        raise ValueError(f"unqualified or unknown symbols: {sorted(unknown)}")
    if symbols is None and len(chosen) != 40:
        raise RuntimeError(f"expected 40 qualified equities, found {len(chosen)}")

    fields: dict[str, list[pd.Series]] = {
        key: [] for key in [
            "adjusted_close", "adjusted_open", "raw_open", "raw_close",
            "volume", "adjustment_factor",
        ]
    }
    provenance_rows = []
    for symbol in chosen:
        frame = _instrument_frame(store, symbol, config)
        mapping = {
            "adjusted_close": "adjusted_close", "adjusted_open": "adjusted_open",
            "raw_open": "open", "raw_close": "close", "volume": "volume",
            "adjustment_factor": "adjustment_factor",
        }
        for target, source in mapping.items():
            fields[target].append(frame[source].rename(symbol))
        metadata = store.metadata(symbol, source_id=config.source_id)
        provenance_rows.append({
            "symbol": symbol,
            "source_id": config.source_id,
            "schema_version": frame["schema_version"].iloc[0],
            "sha256": metadata["sha256"],
            "qualified_start": metadata["qualified_start"],
            "qualified_end": metadata["qualified_end"],
            "license": metadata.get("license"),
            "research_permission": metadata.get("research_permission"),
            "normalized_path": metadata["normalized_path"],
        })
    panels = {name: pd.concat(series, axis=1).sort_index() for name, series in fields.items()}
    available = panels["adjusted_close"].notna() & panels["raw_open"].notna()

    nifty = _instrument_frame(store, "NIFTY_50", config)
    vix = _instrument_frame(store, "INDIA_VIX", config)
    return ResearchPanel(
        adjusted_close=panels["adjusted_close"],
        adjusted_open=panels["adjusted_open"],
        raw_open=panels["raw_open"],
        raw_close=panels["raw_close"],
        volume=panels["volume"],
        available=available,
        adjustment_factor=panels["adjustment_factor"],
        nifty_adjusted_close=nifty["adjusted_close"].rename("NIFTY_50"),
        nifty_adjusted_open=nifty["adjusted_open"].rename("NIFTY_50"),
        vix_close=vix["close"].rename("INDIA_VIX"),
        symbols=chosen,
        provenance=pd.DataFrame(provenance_rows),
        manifest_sha256=_manifest_hash(manifest_path),
    )


def export_data_contract(panel: ResearchPanel, path: str | Path) -> None:
    payload = {
        "schema_version": "nse-a3.3-data-contract-v1",
        "manifest_sha256": panel.manifest_sha256,
        "symbols": list(panel.symbols),
        "observations_per_symbol": panel.available.sum().astype(int).to_dict(),
        "first_date": str(panel.adjusted_close.index.min().date()),
        "last_date": str(panel.adjusted_close.index.max().date()),
        "warning": panel.warning,
    }
    Path(path).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
