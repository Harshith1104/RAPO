from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
import pandas_market_calendars as mcal

from research_pipeline.acquisition import DownloadInterrupted, detect_duplicate_content, download
from research_pipeline.adapters import normalize_daily, normalize_intraday, read_tabular
from research_pipeline.loader import ResearchDataStore
from research_pipeline.models import DownloadSpec, QualityStatus, SourceRecord, SourceStatus
from research_pipeline.pipeline import build_daily_catalogue, compare_daily_sources
from research_pipeline.quality import audit_bars


def daily_source(dates: pd.DatetimeIndex, *, bad_rows: int = 0) -> pd.DataFrame:
    count = len(dates)
    close = np.linspace(100.0, 200.0, count)
    frame = pd.DataFrame(
        {
            "Open": close - 0.5,
            "High": close + 1.0,
            "Low": close - 1.0,
            "Close": close,
            "Adj Close": close,
            "Volume": np.full(count, 1000),
            "Dividends": np.zeros(count),
            "Stock Splits": np.zeros(count),
        },
        index=dates,
    )
    frame.index.name = "Date"
    if bad_rows:
        frame.iloc[:bad_rows, frame.columns.get_loc("Low")] = frame.iloc[:bad_rows]["High"] + 1
    return frame


class AcquisitionTests(unittest.TestCase):
    def test_interruption_and_resume(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            content = b"0123456789" * 100
            source = root / "source.bin"
            source.write_bytes(content)
            target = root / "target.bin"
            spec = DownloadSpec("fixture", source.as_uri(), target, len(content), hashlib.sha256(content).hexdigest())
            with self.assertRaises(DownloadInterrupted):
                download(spec, interrupt_after=137)
            self.assertEqual(target.with_name("target.bin.part").stat().st_size, 137)
            result = download(spec)
            self.assertTrue(result.resumed)
            self.assertEqual(target.read_bytes(), content)

    def test_checksum_validation_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            source = root / "source"
            source.write_bytes(b"source")
            target = root / "target"
            target.write_bytes(b"other!")
            with self.assertRaises(ValueError):
                download(DownloadSpec("x", source.as_uri(), target, 6, hashlib.sha256(b"source").hexdigest()))
            self.assertEqual(target.read_bytes(), b"other!")

    def test_duplicate_content_detection(self):
        with tempfile.TemporaryDirectory() as td:
            paths = [Path(td) / name for name in ("a", "b", "c")]
            paths[0].write_bytes(b"same")
            paths[1].write_bytes(b"same")
            paths[2].write_bytes(b"different")
            duplicates = detect_duplicate_content(paths)
            self.assertEqual(len(duplicates), 1)
            self.assertEqual(len(next(iter(duplicates.values()))), 2)


class AdapterTests(unittest.TestCase):
    def test_csv_parsing(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "bars.csv"
            daily_source(pd.date_range("2024-01-01", periods=2)).reset_index().to_csv(path, index=False)
            self.assertEqual(len(read_tabular(path)), 2)

    def test_parquet_reading(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "bars.parquet"
            daily_source(pd.date_range("2024-01-01", periods=2)).to_parquet(path)
            self.assertEqual(list(read_tabular(path).columns)[:4], ["Open", "High", "Low", "Close"])

    def test_hdf5_parsing(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "bars.h5"
            dtype = np.dtype([("date", "S19"), ("open", "f8"), ("high", "f8"), ("low", "f8"), ("close", "f8"), ("volume", "i8")])
            rows = np.array([(b"2024-01-01 09:15", 1, 2, 1, 2, 10)], dtype=dtype)
            with h5py.File(path, "w") as handle:
                handle.create_dataset("bars", data=rows)
            self.assertEqual(len(read_tabular(path)), 1)

    def test_timezone_normalization_requires_declared_zone(self):
        raw = pd.DataFrame({"timestamp": ["2024-01-02 03:45:00"], "open": [1], "high": [2], "low": [1], "close": [2], "volume": [3]})
        with self.assertRaises(ValueError):
            normalize_intraday(raw, source_id="x", symbol="X", source_timezone=None)
        normalized = normalize_intraday(raw, source_id="x", symbol="X", source_timezone="UTC")
        self.assertEqual(str(normalized.timestamp.iloc[0]), "2024-01-02 09:15:00+05:30")

    def test_daily_schema_separates_date_from_timestamp(self):
        normalized = normalize_daily(daily_source(pd.DatetimeIndex(["2024-01-02"])), source_id="x", symbol="X")
        self.assertTrue(pd.isna(normalized.timestamp.iloc[0]))
        self.assertEqual(normalized.frequency.iloc[0], "1d")
        self.assertEqual(normalized.raw_close.iloc[0], normalized.close.iloc[0])


class QualityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sessions = mcal.get_calendar("NSE").schedule("2017-01-01", "2025-12-31").index.tz_localize(None)

    def test_qualification(self):
        normalized = normalize_daily(daily_source(self.sessions), source_id="x", symbol="X")
        metrics = audit_bars(normalized, source_id="x", symbol="X", qualification_start="2017-01-01", qualification_end="2025-12-31")
        self.assertEqual(metrics.status, QualityStatus.QUALIFIED)
        self.assertEqual(metrics.qualified_missing_percentage, 0.0)

    def test_rejection_on_duplicates(self):
        dates = self.sessions.append(pd.DatetimeIndex([self.sessions[0]]))
        normalized = normalize_daily(daily_source(dates), source_id="x", symbol="X")
        metrics = audit_bars(normalized, source_id="x", symbol="X", qualification_start="2017-01-01", qualification_end="2025-12-31")
        self.assertNotEqual(metrics.status, QualityStatus.QUALIFIED)
        self.assertGreater(metrics.duplicate_timestamps, 0)

    def test_ohlc_and_missing_value_flags(self):
        raw = daily_source(self.sessions)
        raw.iloc[0, raw.columns.get_loc("Low")] = 300
        raw.iloc[1, raw.columns.get_loc("Close")] = np.nan
        normalized = normalize_daily(raw, source_id="x", symbol="X")
        metrics = audit_bars(normalized, source_id="x", symbol="X")
        self.assertGreaterEqual(metrics.ohlc_inconsistencies, 1)
        self.assertGreaterEqual(metrics.invalid_prices, 1)

    def test_intraday_session_grouping(self):
        timestamps = pd.date_range("2024-01-02 09:15", "2024-01-02 15:30", freq="1min")
        raw = pd.DataFrame({"timestamp": timestamps, "open": 1, "high": 2, "low": 1, "close": 2, "volume": 3})
        normalized = normalize_intraday(raw, source_id="x", symbol="X", source_timezone="Asia/Kolkata")
        metrics = audit_bars(normalized, source_id="x", symbol="X")
        self.assertEqual(metrics.missing_session_count, 0)

    def test_corporate_action_anomaly_reporting(self):
        dates = pd.DatetimeIndex(["2024-01-02", "2024-01-03", "2024-01-04"])
        raw = daily_source(dates)
        raw.iloc[1, raw.columns.get_loc("Close")] = 20
        raw.iloc[1, raw.columns.get_loc("Low")] = 19
        raw.iloc[1, raw.columns.get_loc("Open")] = 20
        raw.iloc[1, raw.columns.get_loc("High")] = 21
        normalized = normalize_daily(raw, source_id="x", symbol="X")
        metrics = audit_bars(normalized, source_id="x", symbol="X")
        self.assertGreater(metrics.corporate_action_candidates, 0)

    def test_cross_source_discrepancy_is_report_only(self):
        left = normalize_daily(daily_source(pd.DatetimeIndex(["2024-01-02"])), source_id="a", symbol="X")
        right = left.copy()
        right.loc[0, "close"] *= 1.1
        report = compare_daily_sources(left, right)
        self.assertTrue(bool(report.close_mismatch.iloc[0]))
        self.assertNotEqual(left.close.iloc[0], right.close.iloc[0])


class CatalogueAndLoaderTests(unittest.TestCase):
    def _store(self, root: Path) -> ResearchDataStore:
        dates = pd.date_range("2024-01-01", periods=5)
        datasets = []
        for symbol in ("A", "B"):
            frame = normalize_daily(daily_source(dates), source_id="fixture", symbol=symbol)
            path = root / f"{symbol}.parquet"
            frame.to_parquet(path, index=False)
            datasets.append({
                "symbol": symbol, "frequency": "1d", "source_id": "fixture",
                "status": "QUALIFIED", "normalized_path": str(path),
                "qualified_start": "2024-01-01", "qualified_end": "2024-01-05",
            })
        manifest = root / "manifest.json"
        manifest.write_text(json.dumps({"datasets": datasets}))
        return ResearchDataStore(manifest)

    def test_chronological_filter_and_no_future_leakage(self):
        with tempfile.TemporaryDirectory() as td:
            store = self._store(Path(td))
            frame = store.load_bars("A", source_id="fixture", start="2024-01-02", end="2024-01-04", as_of="2024-01-04")
            self.assertEqual(len(frame), 3)
            self.assertTrue(frame.date.is_monotonic_increasing)
            with self.assertRaises(ValueError):
                store.load_bars("A", source_id="fixture", end="2024-01-05", as_of="2024-01-04")

    def test_multi_symbol_synchronization(self):
        with tempfile.TemporaryDirectory() as td:
            store = self._store(Path(td))
            synchronized = store.synchronize(["A", "B"], source_id="fixture")
            self.assertEqual(synchronized.shape, (5, 2))
            self.assertFalse(synchronized.isna().any().any())

    def test_manifest_and_source_discovery(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            raw = root / "raw/NSE"
            raw.mkdir(parents=True)
            daily_source(pd.date_range("2024-01-01", periods=10)).to_parquet(raw / "X_NS.parquet")
            source = SourceRecord("fixture", "file://fixture", SourceStatus.DOWNLOADED, "test", "test only", "1d")
            manifest = build_daily_catalogue(
                raw_dir=raw,
                normalized_dir=root / "normalized",
                quality_dir=root / "quality",
                quarantine_dir=root / "quarantine",
                source=source,
                catalogue_path=root / "catalogue.csv",
                manifest_path=root / "manifest.json",
            )
            self.assertEqual(len(manifest["datasets"]), 1)
            self.assertTrue((root / "catalogue.csv").is_file())
            self.assertEqual(json.loads((root / "manifest.json").read_text())["manifest_version"], "free-nse-manifest-v1")


if __name__ == "__main__":
    unittest.main()
