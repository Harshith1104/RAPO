import numpy as np

from .signals import ranks, cumulative_return


def build_secondary(data, protocol, h1):
    returns = data.returns
    volatility = returns.rolling(protocol["momentum_volatility_lookback"], min_periods=200).std()
    low_vol = returns.rolling(protocol["low_volatility_lookback"], min_periods=50).std()
    momentum_126 = cumulative_return(returns, 126)
    # Return from t-252 to t-21: 231 returns ending 21 sessions before t.
    momentum_12_1 = cumulative_return(returns, 231).shift(21)
    signals = dict(h1)
    signals["C_momentum_126"] = ranks(momentum_126)
    signals["C_momentum_12_1"] = ranks(momentum_12_1)
    signals["H3_vol_mom_126"] = ranks(momentum_126 / volatility.where(volatility > 1e-8))
    signals["H3_vol_mom_12_1"] = ranks(momentum_12_1 / volatility.where(volatility > 1e-8))
    signals["C_low_volatility_63"] = ranks(-low_vol)
    traded = data.traded_proxy.rolling(20, min_periods=20).mean().shift(1)
    traded_rank = ranks(traded)
    signals["H2_high_activity_residual_3"] = signals["H1_residual_3"].where(traded_rank >= .5)
    components = [signals[name] for name in protocol["composite_components"]]
    signals["H4_equal_composite"] = (components[0] + components[1] + components[2]) / 3
    return signals, {"traded_proxy": traded, "traded_rank": traded_rank,
                     "volume_shock": data.volume / data.volume.rolling(20, min_periods=20).mean().shift(1),
                     "realized_vol": returns.rolling(21, min_periods=21).std(),
                     "absolute_return": returns.abs(), "low_volatility": low_vol}


def activity_partitions(activity, training_end):
    train_vol = activity["realized_vol"].loc[:training_end].stack().dropna()
    train_abs = activity["absolute_return"].loc[:training_end].stack().dropna()
    if train_vol.empty or train_abs.empty:
        raise ValueError("insufficient historical partition thresholds")
    thresholds = {"volatility_median": float(train_vol.median()), "absolute_return_75pct": float(train_abs.quantile(.75)),
                  "traded_rank": .5, "volume_shock": 1.0, "training_end": str(training_end)}
    partitions = {}
    for key, values, threshold in [
        ("traded_proxy", activity["traded_rank"], .5),
        ("volume_shock", activity["volume_shock"], 1.0),
        ("realized_vol", activity["realized_vol"], thresholds["volatility_median"]),
        ("absolute_return", activity["absolute_return"], thresholds["absolute_return_75pct"]),
    ]:
        partitions[key + "_high"] = values.notna() & values.ge(threshold)
        partitions[key + "_low"] = values.notna() & values.lt(threshold)
    return partitions, thresholds
