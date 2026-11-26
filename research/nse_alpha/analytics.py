from __future__ import annotations

import math
from typing import Iterable

import numpy as np
import pandas as pd


def drawdown(nav: pd.Series) -> pd.Series:
    return nav.divide(nav.cummax()).subtract(1)


def _alpha_beta(strategy: pd.Series, benchmark: pd.Series, rf_annual: float) -> tuple[float, float]:
    aligned = pd.concat([strategy, benchmark], axis=1).dropna()
    if len(aligned) < 30:
        return np.nan, np.nan
    rf_daily = (1 + rf_annual) ** (1 / 252) - 1
    y = aligned.iloc[:, 0].to_numpy() - rf_daily
    x = aligned.iloc[:, 1].to_numpy() - rf_daily
    design = np.column_stack([np.ones(len(x)), x])
    coefficients = np.linalg.lstsq(design, y, rcond=None)[0]
    return float(coefficients[0] * 252), float(coefficients[1])


def moving_block_alpha_ci(
    strategy: pd.Series,
    benchmark: pd.Series,
    *,
    rf_annual: float,
    repetitions: int = 500,
    block: int = 10,
    seed: int = 20250303,
) -> tuple[float, float]:
    aligned = pd.concat([strategy, benchmark], axis=1).dropna().to_numpy()
    n = len(aligned)
    if n < max(60, block * 3):
        return np.nan, np.nan
    rng = np.random.default_rng(seed)
    alphas = []
    max_start = n - block
    for _ in range(repetitions):
        starts = rng.integers(0, max_start + 1, size=math.ceil(n / block))
        sample = np.concatenate([aligned[start:start + block] for start in starts], axis=0)[:n]
        alpha, _ = _alpha_beta(pd.Series(sample[:, 0]), pd.Series(sample[:, 1]), rf_annual)
        alphas.append(alpha)
    return tuple(np.quantile(alphas, [0.025, 0.975]).tolist())


def performance_summary(
    strategy: str,
    daily: pd.DataFrame,
    benchmark: pd.Series,
    *,
    rf_annual: float,
    period_label: str,
    bootstrap_repetitions: int = 500,
) -> dict[str, float | str]:
    returns = daily["net_return"].dropna()
    gross = daily["gross_return"].reindex(returns.index)
    benchmark = benchmark.reindex(returns.index)
    years = len(returns) / 252
    total = float((1 + returns).prod() - 1)
    gross_total = float((1 + gross).prod() - 1)
    annual_return = (1 + total) ** (1 / years) - 1 if years > 0 and total > -1 else np.nan
    gross_annual = (1 + gross_total) ** (1 / years) - 1 if years > 0 and gross_total > -1 else np.nan
    volatility = float(returns.std(ddof=1) * np.sqrt(252))
    rf_daily = (1 + rf_annual) ** (1 / 252) - 1
    sharpe = float((returns.mean() - rf_daily) / returns.std(ddof=1) * np.sqrt(252)) if returns.std() else np.nan
    downside = returns[returns < rf_daily] - rf_daily
    sortino = float((returns.mean() - rf_daily) / downside.std(ddof=1) * np.sqrt(252)) if downside.std() else np.nan
    max_dd = float(drawdown(daily["nav"]).min())
    calmar = annual_return / abs(max_dd) if max_dd < 0 else np.nan
    alpha, beta = _alpha_beta(returns, benchmark, rf_annual)
    alpha_low, alpha_high = moving_block_alpha_ci(
        returns, benchmark, rf_annual=rf_annual,
        repetitions=bootstrap_repetitions,
    )
    active = returns.subtract(benchmark).dropna()
    information = float(active.mean() / active.std(ddof=1) * np.sqrt(252)) if active.std() else np.nan
    return {
        "period": period_label, "strategy": strategy,
        "start": str(returns.index.min().date()), "end": str(returns.index.max().date()),
        "observations": len(returns), "total_return": total,
        "annualized_return": annual_return, "gross_annualized_return": gross_annual,
        "annualized_volatility": volatility, "sharpe": sharpe, "sortino": sortino,
        "max_drawdown": max_dd, "calmar": calmar, "beta_nifty": beta,
        "alpha_annualized": alpha, "alpha_ci_low": alpha_low, "alpha_ci_high": alpha_high,
        "information_ratio": information,
        "annual_turnover": float(daily["turnover"].mean() * 252),
        "transaction_cost_inr": float(daily["transaction_cost"].sum()),
        "cost_drag_annualized": gross_annual - annual_return,
        "daily_win_rate": float((returns > 0).mean()),
        "average_holdings": float(daily["holdings_count"].mean()),
        "average_concentration_hhi": float(daily["concentration_hhi"].mean()),
        "average_market_exposure": float(daily["equity_exposure"].mean()),
    }


def paired_block_test(
    strategy: pd.Series,
    control: pd.Series,
    *,
    repetitions: int = 1000,
    block: int = 10,
    seed: int = 20250303,
) -> dict[str, float]:
    aligned = pd.concat([strategy.rename("strategy"), control.rename("control")], axis=1).dropna()
    difference = (aligned["strategy"] - aligned["control"]).to_numpy()
    n = len(difference)
    if n < 60:
        return {"mean_difference": np.nan, "p_value": np.nan}
    rng = np.random.default_rng(seed)
    sampled = []
    for _ in range(repetitions):
        starts = rng.integers(0, n - block + 1, size=math.ceil(n / block))
        values = np.concatenate([difference[s:s + block] for s in starts])[:n]
        sampled.append(values.mean())
    sampled = np.asarray(sampled)
    p_value = 2 * min(float((sampled <= 0).mean()), float((sampled >= 0).mean()))
    return {"mean_difference": float(difference.mean()), "p_value": min(1.0, p_value)}


def benjamini_hochberg(p_values: Iterable[float]) -> np.ndarray:
    values = np.asarray(list(p_values), dtype=float)
    output = np.full_like(values, np.nan)
    valid = np.isfinite(values)
    if not valid.any():
        return output
    valid_values = values[valid]
    order = np.argsort(valid_values)
    ranked = valid_values[order]
    adjusted = ranked * len(ranked) / np.arange(1, len(ranked) + 1)
    adjusted = np.minimum.accumulate(adjusted[::-1])[::-1].clip(max=1)
    restored = np.empty_like(adjusted)
    restored[order] = adjusted
    output[np.where(valid)[0]] = restored
    return output


def regime_return_table(returns: pd.DataFrame, probabilities: pd.DataFrame) -> pd.DataFrame:
    probability_columns = [column for column in probabilities if column.startswith("p_state_")]
    labels = probabilities[probability_columns].idxmax(axis=1).str.replace("p_state_", "state_", regex=False)
    joined = returns.join(labels.rename("regime"), how="inner")
    rows = []
    for strategy in returns.columns:
        for regime, values in joined.groupby("regime")[strategy]:
            rows.append({
                "strategy": strategy, "regime": regime, "observations": int(values.count()),
                "mean_daily_return": float(values.mean()),
                "annualized_return_approx": float(values.mean() * 252),
                "annualized_volatility": float(values.std() * np.sqrt(252)),
            })
    return pd.DataFrame(rows)
