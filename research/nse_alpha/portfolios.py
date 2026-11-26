from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from sklearn.covariance import LedoitWolf


@dataclass
class OptimizerDiagnostics:
    date: pd.Timestamp
    success: bool
    message: str
    observations: int
    expected_return_norm: float


def apply_equity_exposure(weights: pd.DataFrame, exposure: pd.Series) -> pd.DataFrame:
    aligned = exposure.reindex(weights.index).ffill().fillna(0.0).clip(0, 1)
    return weights.mul(aligned, axis=0)


def robust_mvo_targets(
    returns: pd.DataFrame,
    *,
    lookback: int,
    max_weight: float,
    risk_aversion: float,
    mean_shrinkage: float,
    rebalance_dates: pd.DatetimeIndex,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Long-only, fully invested, trailing-only Ledoit-Wolf MVO targets."""
    targets = pd.DataFrame(0.0, index=returns.index, columns=returns.columns)
    diagnostics: list[dict] = []
    for date in rebalance_dates:
        if date not in returns.index:
            continue
        position = returns.index.get_loc(date)
        history = returns.iloc[max(0, position - lookback):position].dropna(axis=1, how="any")
        if len(history) < max(63, lookback // 2) or history.shape[1] * max_weight < 1 - 1e-9:
            diagnostics.append({
                "date": date, "success": False, "message": "insufficient_history_or_assets",
                "observations": len(history), "expected_return_norm": np.nan,
            })
            continue
        columns = history.columns
        sample_mean = history.mean().to_numpy() * 252
        grand_mean = float(np.mean(sample_mean))
        expected = (1 - mean_shrinkage) * sample_mean + mean_shrinkage * grand_mean
        covariance = LedoitWolf().fit(history.to_numpy()).covariance_ * 252
        covariance = (covariance + covariance.T) / 2 + np.eye(len(columns)) * 1e-8
        initial = np.full(len(columns), 1 / len(columns))

        def objective(weight: np.ndarray) -> float:
            return float(-(weight @ expected) + risk_aversion * (weight @ covariance @ weight))

        result = minimize(
            objective, initial, method="SLSQP",
            bounds=[(0.0, max_weight)] * len(columns),
            constraints=[{"type": "eq", "fun": lambda weight: weight.sum() - 1}],
            options={"maxiter": 500, "ftol": 1e-10},
        )
        success = bool(result.success) and np.isfinite(result.x).all()
        if success:
            values = np.clip(result.x, 0, max_weight)
            values /= values.sum()
            targets.loc[date, columns] = values
        else:
            # Transparent feasible fallback; never silently keep optimizer output.
            values = np.full(len(columns), 1 / len(columns))
            if values.max() <= max_weight + 1e-12:
                targets.loc[date, columns] = values
        diagnostics.append({
            "date": date, "success": success,
            "message": str(result.message), "observations": len(history),
            "expected_return_norm": float(np.linalg.norm(expected)),
        })
    return targets, pd.DataFrame(diagnostics)


def carry_targets(targets: pd.DataFrame) -> pd.DataFrame:
    """Carry sparse rebalance targets as decisions; does not move timestamps."""
    nonzero = targets.sum(axis=1) > 0
    carried = targets.where(nonzero, np.nan).ffill().fillna(0.0)
    return carried
