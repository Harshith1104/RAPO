import numpy as np
import pandas as pd
from scipy.stats import norm


def daily_quality(signal, target, *, minimum=15, tail_count=10):
    valid = signal.notna() & target.notna()
    score = signal.where(valid)
    label = target.where(valid)
    n = valid.sum(axis=1)
    ic = score.rank(axis=1).corrwith(label.rank(axis=1), axis=1).where(n >= minimum)
    ordering = score.rank(axis=1, method="first", ascending=False)
    bottom_ordering = score.rank(axis=1, method="first", ascending=True)
    top = label.where(ordering.le(tail_count)).mean(axis=1)
    bottom = label.where(bottom_ordering.le(tail_count)).mean(axis=1)
    spread = (top - bottom).where(n >= 2 * tail_count)
    return pd.DataFrame({"ic": ic, "paired_names": n, "top_minus_bottom_forward_return_NON_EXECUTABLE": spread})


def hac_mean(series, lags=10):
    values = series.to_numpy(dtype=float)
    valid = np.isfinite(values)
    n = int(valid.sum())
    if n < 30:
        return {"mean_ic": np.nan, "hac_se": np.nan, "hac_p_value": np.nan}
    mean = values[valid].mean()
    centered = np.where(valid, values - mean, 0.)
    variance_sum = centered @ centered
    for lag in range(1, min(lags, len(values) - 1) + 1):
        variance_sum += 2 * (1 - lag / (lags + 1)) * (centered[lag:] @ centered[:-lag])
    standard_error = np.sqrt(max(0, variance_sum)) / n
    p_value = 2 * norm.sf(abs(mean / standard_error)) if standard_error > 0 else np.nan
    return {"mean_ic": float(mean), "hac_se": float(standard_error), "hac_p_value": float(p_value)}


def block_mean_ci(series, *, block=10, repetitions=999, seed=20261021):
    """Year-stratified blocks, never spanning gaps or fold boundaries."""
    rng = np.random.default_rng(seed)
    sums = np.zeros(repetitions)
    count = 0
    for _, group in series.groupby(series.index.year):
        array = group.to_numpy(dtype=float)
        n = np.isfinite(array).sum()
        if n == 0:
            continue
        windows = np.lib.stride_tricks.sliding_window_view(array, block) if len(array) >= block else np.empty((0, block))
        windows = windows[np.isfinite(windows).all(axis=1)]
        if len(windows) == 0 or n < 30:
            return np.nan, np.nan
        draws = rng.integers(0, len(windows), size=(repetitions, int(np.ceil(n / block))))
        samples = windows[draws].reshape(repetitions, -1)[:, :n]
        sums += samples.sum(axis=1)
        count += n
    return tuple(np.quantile(sums / count, [.025, .975])) if count else (np.nan, np.nan)


def bh_adjust(values):
    x = np.asarray(values, dtype=float)
    valid = np.isfinite(x)
    q = np.full(len(x), np.nan)
    if not valid.any():
        return q
    ids = np.where(valid)[0]
    order = np.argsort(x[valid])
    adjusted = np.minimum.accumulate((x[valid][order] * len(ids) / np.arange(1, len(ids) + 1))[::-1])[::-1]
    q[ids[order]] = np.minimum(adjusted, 1)
    return q


def summarize_quality(daily, signal, beta, volatility, protocol):
    ic = daily.ic
    inference = hac_mean(ic, protocol["hac_lags"])
    lo, hi = block_mean_ci(ic, block=protocol["bootstrap_block_sessions"], repetitions=protocol["bootstrap_repetitions"], seed=protocol["seed"])
    std = ic.std()
    paired = daily.paired_names
    stability = signal.rank(axis=1).corrwith(signal.shift().rank(axis=1), axis=1).mean()
    lag_autocorrelation = np.mean([signal[column].autocorr(1) for column in signal if signal[column].notna().sum() > 30])
    order = signal.rank(axis=1, method="first", ascending=False).le(10) & signal.notna()
    eligible = order.sum(axis=1).ge(10) & order.shift().fillna(False).sum(axis=1).ge(10)
    churn = (1 - (order & order.shift().fillna(False)).sum(axis=1) / 10).where(eligible).mean()
    beta_exposure = signal.corrwith(beta.reindex(signal.index), axis=1, method="spearman").mean()
    vol_exposure = signal.corrwith(volatility.reindex(signal.index), axis=1, method="spearman").mean()
    return {**inference, "ic_std": std, "ic_information_ratio_mean_over_daily_std_NOT_ANNUALIZED": inference["mean_ic"] / std if std > 0 else np.nan,
            "bootstrap_ci_low": lo, "bootstrap_ci_high": hi,
            "evaluated_ic_days": int(ic.notna().sum()), "eligible_session_count": len(daily),
            "ic_session_coverage": float(ic.notna().mean()), "mean_paired_names": paired.mean(),
            "signal_stockday_coverage": float(signal.notna().to_numpy().mean()),
            "positive_ic_day_fraction": float((ic.dropna() > 0).mean()) if ic.notna().any() else np.nan,
            "positive_ic_month_fraction": float((ic.groupby(ic.index.to_period("M")).mean().dropna() > 0).mean()),
            "rank_stability_lag1": stability, "mean_stock_signal_autocorrelation_lag1": lag_autocorrelation,
            "top10_membership_churn_proxy_NOT_EXECUTED": churn,
            "rank_exposure_to_market_beta": beta_exposure, "rank_exposure_to_trailing_volatility": vol_exposure,
            "mean_top_bottom_spread_NON_EXECUTABLE": daily["top_minus_bottom_forward_return_NON_EXECUTABLE"].mean()}
