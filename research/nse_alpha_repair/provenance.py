"""Price-unit evidence and a fail-closed realistic-execution gate."""
from dataclasses import asdict, dataclass
from enum import StrEnum
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .checkpoint import digest


class PriceConvention(StrEnum):
    EXCHANGE_TRADED = "historical_exchange_traded"
    SPLIT_ADJUSTED = "split_adjusted_evidence"
    DIVIDEND_ADJUSTED = "dividend_adjusted"
    TOTAL_RETURN = "total_return_adjusted"
    UNKNOWN = "unknown_or_mixed"
    SYNTHETIC = "synthetic_mechanical_fixture"


class ExecutionPriceError(ValueError):
    pass


@dataclass(frozen=True)
class PriceEvidence:
    symbol: str
    dataset_sha256: str
    convention: PriceConvention
    verified: bool
    evidence_reference: str
    start: str
    end: str
    quantity_unit: str = "shares_at_session"
    price_unit: str = "INR_per_session_share"

    def require_execution(self, dataset_sha256, session, *, synthetic=False):
        allowed = self.convention == PriceConvention.EXCHANGE_TRADED
        allowed |= synthetic and self.convention == PriceConvention.SYNTHETIC
        if not self.verified or not allowed or not self.evidence_reference:
            raise ExecutionPriceError(f"{self.symbol}: executable-price provenance unresolved")
        if self.dataset_sha256 != dataset_sha256 or not self.start <= str(pd.Timestamp(session).date()) <= self.end:
            raise ExecutionPriceError("execution-price evidence does not cover dataset/session")
        if self.quantity_unit != "shares_at_session" or self.price_unit != "INR_per_session_share":
            raise ExecutionPriceError("inconsistent executable price/quantity units")


def audit_source_prices(root="."):
    root = Path(root).resolve()
    manifest = json.loads((root / "FREE_NSE_DATA_MANIFEST.json").read_text())
    rows, events = [], []
    for entry in manifest["datasets"]:
        if entry["status"] != "QUALIFIED" or entry["frequency"] != "1d":
            continue
        path = Path(entry["normalized_path"])
        frame = pd.read_parquet(path).set_index("date").sort_index().loc["2017-01-02":"2025-12-31"]
        splits = frame.get("stock_splits", pd.Series(0.0, index=frame.index)).fillna(0)
        evidence = 0
        for date in splits[(splits > 0) & (splits != 1)].index:
            location = frame.index.get_loc(date)
            if location == 0:
                continue
            ratio = float(splits.loc[date])
            continuity = float(frame.loc[date, "open"] / frame.iloc[location - 1].close)
            split_distance = abs(np.log(continuity * ratio))
            continuous_distance = abs(np.log(continuity))
            adjusted = continuous_distance + 0.20 < split_distance
            evidence += int(adjusted)
            events.append({"symbol": entry["symbol"], "session": str(date.date()), "reported_split_ratio": ratio,
                           "open_over_previous_close": continuity, "supports_already_split_adjusted": adjusted})
        convention = PriceConvention.SPLIT_ADJUSTED if evidence else PriceConvention.UNKNOWN
        for field in ["open", "high", "low", "close"]:
            rows.append({"symbol": entry["symbol"], "field": field, "convention": convention.value,
                         "verified_historical_execution": False, "classification_basis": "split_metadata_and_price_continuity" if evidence else "no_independent_exchange_quote_verification",
                         "adjusted_close_convention": "vendor_adjusted_series_dividend_total_return_details_unverified",
                         "volume_unit": "upstream_unit_transformation_unverified",
                         "source_id": entry["source_id"], "source_manifest_sha256": digest(root / "FREE_NSE_DATA_MANIFEST.json"),
                         "upstream_sha256_as_catalogued": entry.get("sha256"),
                         "normalized_file_sha256": digest(path), "original_values_preserved": True,
                         "start": "2017-01-02", "end": "2025-12-31"})
    output = root / "outputs/nse_a3_4_1/provenance"
    output.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(output / "price_series_classification.csv", index=False)
    pd.DataFrame(events).to_csv(output / "split_evidence.csv", index=False)
    decision = {"schema_version": "price-execution-gate-v2", "realistic_historical_execution": "BLOCKED",
                "reason": "No independently verified historical exchange-traded OHLC/share-volume units",
                "qualified_instruments_audited": len({row["symbol"] for row in rows}),
                "historical_strategy_evaluations": 0, "factor_inversion_performed": False}
    (output / "execution_gate.json").write_text(json.dumps(decision, indent=2) + "\n")
    return decision
