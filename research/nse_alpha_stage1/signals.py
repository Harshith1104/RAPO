import numpy as np
import pandas as pd


def ranks(frame):
    return frame.rank(axis=1, method="average", pct=True)


def market_residuals(returns, market, lookback=126, min_observations=100):
    """At t, alpha/beta fit through t-1; residual uses observed close-t return."""
    if lookback < min_observations or min_observations < 3:
        raise ValueError("invalid trailing OLS window")
    beta, intercept, residual = {}, {}, {}
    for symbol in returns:
        y = returns[symbol]
        x = market.reindex(y.index).where(y.notna())
        y = y.where(x.notna())
        variance = x.rolling(lookback, min_periods=min_observations).var()
        fitted_b = y.rolling(lookback, min_periods=min_observations).cov(x).div(variance.where(variance > 1e-12))
        b = fitted_b.shift(1)
        a = (y.rolling(lookback, min_periods=min_observations).mean() - fitted_b * x.rolling(lookback, min_periods=min_observations).mean()).shift(1)
        beta[symbol], intercept[symbol] = b, a
        residual[symbol] = y - a - b * x
    return pd.DataFrame(beta), pd.DataFrame(intercept), pd.DataFrame(residual)


def residual_reversal(residual, horizon, vol_lookback=63, min_observations=50):
    sigma = residual.rolling(vol_lookback, min_periods=min_observations).std().shift(1)
    deviation = residual.rolling(horizon, min_periods=horizon).sum()
    standardized = -deviation / (sigma.where(sigma > 1e-8) * np.sqrt(horizon))
    return ranks(standardized), standardized, sigma


def cumulative_return(returns, horizon):
    log_returns = np.log1p(returns)
    return np.expm1(log_returns.rolling(horizon, min_periods=horizon).sum())


def forward_labels(returns, horizon):
    if horizon not in {1, 5}:
        raise ValueError("only prespecified one/five-session targets allowed")
    future = [np.log1p(returns.shift(-k)) for k in range(1, horizon + 1)]
    total = future[0].copy()
    valid = future[0].notna()
    for item in future[1:]:
        total = total + item
        valid &= item.notna()
    label = np.expm1(total).where(valid)
    end_dates = pd.Series(returns.index, index=returns.index).shift(-horizon)
    return label, end_dates


def fold_mask(index, label_end, year):
    start, end = pd.Timestamp(f"{year}-01-01"), pd.Timestamp(f"{year}-12-31")
    return pd.Series((index >= start) & (index <= end), index=index) & label_end.notna() & label_end.le(end)


def build_h1(returns, market, protocol):
    beta, alpha, residual = market_residuals(returns, market, protocol["beta_lookback"], protocol["beta_min_observations"])
    signals, raw = {}, {}
    for horizon in protocol["reversal_horizons"]:
        score, standardized, sigma = residual_reversal(residual, horizon, protocol["idiosyncratic_vol_lookback"], protocol["idiosyncratic_vol_min_observations"])
        signals[f"H1_residual_{horizon}"] = score
        signals[f"C_raw_reversal_{horizon}"] = ranks(-returns.rolling(horizon, min_periods=horizon).sum())
        raw[f"residual_standardized_{horizon}"] = standardized
    return signals, {"beta": beta, "intercept": alpha, "residual": residual, "idiosyncratic_vol": sigma, **raw}


def conditioning_interface(signals, forecast_probabilities):
    """Alignment contract for a later stage; does not allocate or fit an HMM."""
    if not forecast_probabilities.index.isin(signals.index).all():
        raise ValueError("regime observations not on signal session clock")
    if not np.isfinite(forecast_probabilities.to_numpy()).all() or (forecast_probabilities < 0).any().any():
        raise ValueError("invalid regime probabilities")
    if not np.allclose(forecast_probabilities.sum(axis=1), 1):
        raise ValueError("probability rows must sum to one")
    return signals.join(forecast_probabilities.add_prefix("future_stage_regime_"), how="left")
