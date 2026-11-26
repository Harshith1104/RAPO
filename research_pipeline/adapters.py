from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import h5py
import pandas as pd

from .models import DataFrequency, SCHEMA_VERSION


_ALIASES = {
    "date": ("date", "datetime", "timestamp", "time"),
    "open": ("open", "o"),
    "high": ("high", "h"),
    "low": ("low", "l"),
    "close": ("close", "c"),
    "volume": ("volume", "vol", "v"),
    "adjusted_close": ("adj close", "adj_close", "adjusted close", "adjusted_close"),
    "dividends": ("dividends", "dividend"),
    "stock_splits": ("stock splits", "stock_splits", "splits"),
}


def _column_map(frame: pd.DataFrame) -> dict[str, str]:
    available = {str(column).strip().lower(): str(column) for column in frame.columns}
    result: dict[str, str] = {}
    for canonical, aliases in _ALIASES.items():
        for alias in aliases:
            if alias in available:
                result[canonical] = available[alias]
                break
    return result


def _materialize_index(frame: pd.DataFrame) -> pd.DataFrame:
    if isinstance(frame.index, pd.RangeIndex):
        return frame.copy()
    name = frame.index.name or "Date"
    if name in frame.columns:
        return frame.reset_index(drop=True)
    return frame.reset_index(names=name)


def _required(mapping: dict[str, str]) -> None:
    missing = [name for name in ("date", "open", "high", "low", "close", "volume") if name not in mapping]
    if missing:
        raise ValueError(f"bar source is missing required columns: {', '.join(missing)}")


def normalize_daily(
    frame: pd.DataFrame,
    *,
    source_id: str,
    symbol: str,
    exchange: str = "NSE",
    trading_series: str | None = "EQ",
    instrument_type: str = "equity",
    adjustment_convention: str = "adjusted_close_supplied_separately",
) -> pd.DataFrame:
    source = _materialize_index(frame)
    mapping = _column_map(source)
    _required(mapping)
    dates = pd.to_datetime(source[mapping["date"]], errors="coerce")
    if getattr(dates.dt, "tz", None) is not None:
        dates = dates.dt.tz_localize(None)

    normalized = pd.DataFrame(
        {
            "schema_version": SCHEMA_VERSION,
            "source_id": source_id,
            "exchange": exchange,
            "symbol": symbol,
            "instrument_type": instrument_type,
            "trading_series": trading_series,
            "date": dates.dt.normalize(),
            "timestamp": pd.Series(pd.NaT, index=source.index, dtype="datetime64[ns, Asia/Kolkata]"),
            "timezone": None,
            "open": pd.to_numeric(source[mapping["open"]], errors="coerce"),
            "high": pd.to_numeric(source[mapping["high"]], errors="coerce"),
            "low": pd.to_numeric(source[mapping["low"]], errors="coerce"),
            "close": pd.to_numeric(source[mapping["close"]], errors="coerce"),
            "volume": pd.to_numeric(source[mapping["volume"]], errors="coerce"),
            "adjusted_close": (
                pd.to_numeric(source[mapping["adjusted_close"]], errors="coerce")
                if "adjusted_close" in mapping
                else pd.Series(float("nan"), index=source.index)
            ),
            "frequency": DataFrequency.DAILY.value,
            "quality_flags": "",
            "adjustment_convention": adjustment_convention,
            "raw_timestamp": source[mapping["date"]].astype(str),
            "raw_open": source[mapping["open"]],
            "raw_high": source[mapping["high"]],
            "raw_low": source[mapping["low"]],
            "raw_close": source[mapping["close"]],
            "raw_volume": source[mapping["volume"]],
            "dividends": (
                pd.to_numeric(source[mapping["dividends"]], errors="coerce").fillna(0.0)
                if "dividends" in mapping else 0.0
            ),
            "stock_splits": (
                pd.to_numeric(source[mapping["stock_splits"]], errors="coerce").fillna(0.0)
                if "stock_splits" in mapping else 0.0
            ),
        }
    )
    normalized.attrs["source_columns"] = json.dumps(list(map(str, source.columns)))
    return normalized


def normalize_intraday(
    frame: pd.DataFrame,
    *,
    source_id: str,
    symbol: str,
    source_timezone: str | None,
    exchange: str = "NSE",
    trading_series: str | None = "EQ",
) -> pd.DataFrame:
    source = _materialize_index(frame)
    mapping = _column_map(source)
    _required(mapping)
    timestamps = pd.to_datetime(source[mapping["date"]], errors="coerce")
    current_tz = getattr(timestamps.dt, "tz", None)
    if current_tz is None:
        if not source_timezone:
            raise ValueError("naive intraday timestamps require an explicit source_timezone")
        timestamps = timestamps.dt.tz_localize(source_timezone, ambiguous="NaT", nonexistent="NaT")
    elif source_timezone and str(current_tz) != source_timezone:
        raise ValueError(f"timestamp timezone {current_tz} conflicts with declared {source_timezone}")
    timestamps = timestamps.dt.tz_convert("Asia/Kolkata")

    normalized = pd.DataFrame(
        {
            "schema_version": SCHEMA_VERSION,
            "source_id": source_id,
            "exchange": exchange,
            "symbol": symbol,
            "instrument_type": "equity",
            "trading_series": trading_series,
            "date": timestamps.dt.tz_localize(None).dt.normalize(),
            "timestamp": timestamps,
            "timezone": "Asia/Kolkata",
            "open": pd.to_numeric(source[mapping["open"]], errors="coerce"),
            "high": pd.to_numeric(source[mapping["high"]], errors="coerce"),
            "low": pd.to_numeric(source[mapping["low"]], errors="coerce"),
            "close": pd.to_numeric(source[mapping["close"]], errors="coerce"),
            "volume": pd.to_numeric(source[mapping["volume"]], errors="coerce"),
            "adjusted_close": float("nan"),
            "frequency": DataFrequency.MINUTE.value,
            "quality_flags": "",
            "adjustment_convention": "unadjusted_intraday",
            "raw_timestamp": source[mapping["date"]].astype(str),
            "raw_open": source[mapping["open"]],
            "raw_high": source[mapping["high"]],
            "raw_low": source[mapping["low"]],
            "raw_close": source[mapping["close"]],
            "raw_volume": source[mapping["volume"]],
            "dividends": 0.0,
            "stock_splits": 0.0,
        }
    )
    return normalized


def read_tabular(path: Path, *, hdf_key: str | None = None) -> pd.DataFrame:
    suffix = path.suffix.lower()
    if suffix == ".csv":
        return pd.read_csv(path)
    if suffix in {".parquet", ".pq"}:
        return pd.read_parquet(path)
    if suffix in {".h5", ".hdf5"}:
        try:
            return pd.read_hdf(path, key=hdf_key)
        except (ImportError, KeyError, ValueError):
            with h5py.File(path, "r") as handle:
                datasets: list[Any] = []
                handle.visititems(lambda _name, obj: datasets.append(obj) if isinstance(obj, h5py.Dataset) else None)
                if not datasets:
                    raise ValueError(f"no datasets found in {path}")
                dataset = datasets[0]
                values = dataset[()]
                if getattr(values.dtype, "names", None):
                    return pd.DataFrame.from_records(values)
                if values.ndim != 2:
                    raise ValueError(f"unsupported HDF5 dataset shape {values.shape}")
                columns = [str(x) for x in dataset.attrs.get("columns", range(values.shape[1]))]
                return pd.DataFrame(values, columns=columns)
    raise ValueError(f"unsupported data format: {path.suffix}")
