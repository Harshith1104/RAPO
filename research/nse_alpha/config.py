from __future__ import annotations

from dataclasses import asdict, dataclass, field
import hashlib
import json
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class CostScenario:
    """Explicit fee assumptions in basis points of executed notional.

    These are research sensitivities, not an effective-dated reconstruction of
    Indian taxes.  Direction-specific charges prevent accidental round-trip
    double counting.
    """

    name: str = "illustrative_current_like"
    brokerage_bps: float = 0.0
    stt_buy_bps: float = 10.0
    stt_sell_bps: float = 10.0
    exchange_bps: float = 0.297
    sebi_bps: float = 0.01
    stamp_buy_bps: float = 1.5
    gst_rate: float = 0.18
    slippage_bps: float = 5.0
    impact_bps: float = 0.0
    verified_historical_schedule: bool = False

    def rate(self, side: str) -> float:
        if side not in {"buy", "sell"}:
            raise ValueError("side must be buy or sell")
        regulatory = self.exchange_bps + self.sebi_bps
        taxable = self.brokerage_bps + regulatory
        direction = self.stt_buy_bps if side == "buy" else self.stt_sell_bps
        if side == "buy":
            direction += self.stamp_buy_bps
        total_bps = (
            taxable + self.gst_rate * taxable + direction
            + self.slippage_bps + self.impact_bps
        )
        return total_bps / 10_000.0


@dataclass(frozen=True)
class ResearchConfig:
    protocol_version: str = "nse-a3.3-frozen-v1"
    seed: int = 20250303
    qualified_start: str = "2017-01-02"
    development_end: str = "2022-12-31"
    validation_start: str = "2023-01-01"
    validation_end: str = "2023-12-31"
    holdout_start: str = "2024-01-01"
    holdout_end: str = "2025-12-31"
    source_id: str = "aswinv90_indian_market_historical_data"
    manifest_path: str = "FREE_NSE_DATA_MANIFEST.json"
    output_dir: str = "outputs/nse_a3_3"
    rebalance: str = "monthly"
    top_n: int = 10
    max_weight: float = 0.10
    max_one_way_turnover: float = 0.50
    max_participation: float = 0.01
    liquidity_lookback: int = 20
    minimum_adv_inr: float = 5_000_000.0
    min_trade_inr: float = 1_000.0
    initial_cash_inr: float = 10_000_000.0
    risk_free_rate: float = 0.06
    trading_days: int = 252
    momentum_horizon: str = "12-1"
    reversal_horizon: int = 5
    volatility_horizon: int = 63
    factor_weights: tuple[float, float, float] = (1 / 3, 1 / 3, 1 / 3)
    mvo_lookback: int = 252
    mvo_risk_aversion: float = 8.0
    mvo_mean_shrinkage: float = 0.75
    hmm_states: int = 2
    hmm_min_train: int = 504
    hmm_retrain_months: int = 12
    hmm_initializations: int = 4
    defensive_exposures_2: tuple[float, float] = (1.0, 0.50)
    defensive_exposures_3: tuple[float, float, float] = (1.0, 0.70, 0.40)
    risk_matched_exposure: float = 0.75
    cost: CostScenario = field(default_factory=CostScenario)
    retrospective_fixed_panel: bool = True

    def validate(self) -> None:
        if self.max_weight <= 0 or self.max_weight > 1:
            raise ValueError("max_weight must be in (0, 1]")
        if self.top_n * self.max_weight < 1 - 1e-12:
            raise ValueError("top_n * max_weight must permit a fully invested portfolio")
        if not (0 <= self.max_participation <= 1):
            raise ValueError("max_participation must be in [0, 1]")
        boundaries = [
            self.qualified_start, self.development_end, self.validation_start,
            self.validation_end, self.holdout_start, self.holdout_end,
        ]
        if boundaries != sorted(boundaries):
            raise ValueError("chronological boundaries are invalid")
        if abs(sum(self.factor_weights) - 1.0) > 1e-9:
            raise ValueError("factor_weights must sum to one")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def canonical_json(self) -> str:
        return json.dumps(self.to_dict(), sort_keys=True, indent=2)

    def sha256(self) -> str:
        return hashlib.sha256(self.canonical_json().encode()).hexdigest()

    def freeze(self, path: str | Path) -> str:
        self.validate()
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if destination.exists():
            existing = json.loads(destination.read_text(encoding="utf-8"))
            if existing.get("sha256") != self.sha256():
                raise RuntimeError("frozen protocol exists with different settings")
            return str(existing["sha256"])
        payload = {
            "schema_version": "nse-a3.3-config-v1",
            "status": "FROZEN_BEFORE_FINAL_HOLDOUT",
            "sha256": self.sha256(),
            "configuration": self.to_dict(),
        }
        destination.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        return self.sha256()

    @classmethod
    def from_frozen(cls, path: str | Path) -> "ResearchConfig":
        payload = json.loads(Path(path).read_text(encoding="utf-8"))
        values = dict(payload["configuration"])
        values["cost"] = CostScenario(**values["cost"])
        values["factor_weights"] = tuple(values["factor_weights"])
        values["defensive_exposures_2"] = tuple(values["defensive_exposures_2"])
        values["defensive_exposures_3"] = tuple(values["defensive_exposures_3"])
        config = cls(**values)
        if config.sha256() != payload["sha256"]:
            raise RuntimeError("frozen protocol checksum mismatch")
        return config
