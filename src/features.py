import numpy as np
import pandas as pd

from src.config import MARKET_TICKER, ROLLING_VOL_WINDOW, TICKERS


def prepare_features(prices):
    log_returns = np.log(prices / prices.shift(1)).dropna()

    market_features = pd.DataFrame(index=log_returns.index)
    market_features["log_return"] = log_returns[MARKET_TICKER]
    market_features["rolling_vol"] = log_returns[MARKET_TICKER].rolling(
        ROLLING_VOL_WINDOW
    ).std()
    market_features["trend"] = log_returns[MARKET_TICKER].rolling(
        ROLLING_VOL_WINDOW
    ).mean()
    market_features["drawdown"] = (
        prices[MARKET_TICKER] / prices[MARKET_TICKER].rolling(60).max() - 1
    )

    market_features = market_features.dropna()

    market_features = market_features[
        market_features["log_return"].abs() < 0.20
    ]

    for column in ["log_return", "rolling_vol", "trend", "drawdown"]:
        lower = market_features[column].quantile(0.01)
        upper = market_features[column].quantile(0.99)
        market_features[column] = market_features[column].clip(lower, upper)

    common_index = market_features.index.intersection(log_returns.index)

    market_features = market_features.loc[common_index]
    asset_returns = log_returns.loc[common_index, TICKERS]

    return market_features, asset_returns
