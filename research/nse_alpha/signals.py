from __future__ import annotations

import numpy as np
import pandas as pd


def cross_sectional_rank(values: pd.DataFrame, *, ascending: bool = True) -> pd.DataFrame:
    """Percentile ranks, preserving missing securities as unavailable."""
    return values.rank(axis=1, method="average", pct=True, ascending=ascending)


def momentum(prices: pd.DataFrame, horizon: int | str) -> pd.DataFrame:
    if horizon == "12-1":
        raw = prices.shift(21).divide(prices.shift(252)).subtract(1)
    else:
        days = int(horizon)
        if days not in {21, 63, 126}:
            raise ValueError("momentum horizon must be 21, 63, 126, or 12-1")
        raw = prices.divide(prices.shift(days)).subtract(1)
    return cross_sectional_rank(raw, ascending=True)


def mean_reversion(prices: pd.DataFrame, lookback: int) -> pd.DataFrame:
    if lookback not in {3, 5, 10}:
        raise ValueError("mean-reversion lookback must be 3, 5, or 10")
    recent_return = prices.divide(prices.shift(lookback)).subtract(1)
    return cross_sectional_rank(recent_return, ascending=False)


def low_volatility(prices: pd.DataFrame, lookback: int) -> pd.DataFrame:
    if lookback not in {21, 63}:
        raise ValueError("volatility lookback must be 21 or 63")
    realized = prices.pct_change(fill_method=None).rolling(lookback, min_periods=lookback).std()
    return cross_sectional_rank(realized, ascending=False)


def combine_factors(
    momentum_rank: pd.DataFrame,
    reversal_rank: pd.DataFrame,
    low_vol_rank: pd.DataFrame,
    weights: tuple[float, float, float],
) -> pd.DataFrame:
    if any(weight < 0 for weight in weights) or not np.isclose(sum(weights), 1):
        raise ValueError("nonnegative factor weights must sum to one")
    available = momentum_rank.notna() & reversal_rank.notna() & low_vol_rank.notna()
    combined = (
        weights[0] * momentum_rank
        + weights[1] * reversal_rank
        + weights[2] * low_vol_rank
    )
    return combined.where(available)


def monthly_rebalance_dates(index: pd.DatetimeIndex) -> pd.DatetimeIndex:
    dates = pd.Series(index=index, data=index)
    return pd.DatetimeIndex(dates.groupby(index.to_period("M")).first().values)


def rank_to_weights(
    signal: pd.DataFrame,
    *,
    top_n: int,
    max_weight: float,
    availability: pd.DataFrame | None = None,
) -> pd.DataFrame:
    if top_n <= 0 or max_weight <= 0 or max_weight > 1:
        raise ValueError("invalid portfolio constraints")
    usable = signal.notna()
    if availability is not None:
        usable &= availability.reindex_like(signal).fillna(False)
    output = pd.DataFrame(0.0, index=signal.index, columns=signal.columns)
    for date in signal.index:
        row = signal.loc[date].where(usable.loc[date]).dropna().sort_values(ascending=False)
        selected = row.iloc[:top_n].index
        if not len(selected):
            continue
        desired = min(max_weight, 1.0 / len(selected))
        output.loc[date, selected] = desired
    return output


def equal_weight_targets(
    availability: pd.DataFrame, *, max_weight: float
) -> pd.DataFrame:
    output = pd.DataFrame(0.0, index=availability.index, columns=availability.columns)
    for date, row in availability.iterrows():
        names = row[row].index
        if not len(names):
            continue
        weight = min(max_weight, 1.0 / len(names))
        output.loc[date, names] = weight
    return output
