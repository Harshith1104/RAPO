import numpy as np
import pandas as pd

from src.config import TRANSACTION_COST


# ============================================================
# TURNOVER
# ============================================================

def calculate_turnover(weights):

    turnover = (
        weights.diff()
        .abs()
        .sum(axis=1)
    )

    # Initial portfolio
    turnover.iloc[0] = 0.0

    return turnover


# ============================================================
# STRATEGY BACKTEST
# ============================================================

def backtest_strategy(
    asset_returns,
    weights
):

    # Align dates
    common_index = (
        asset_returns.index
        .intersection(weights.index)
    )

    asset_returns = asset_returns.loc[
        common_index
    ]

    weights = weights.loc[
        common_index
    ]

    # --------------------------------------------------------
    # Portfolio turnover
    # --------------------------------------------------------

    turnover = calculate_turnover(
        weights
    )

    # --------------------------------------------------------
    # Transaction costs
    # --------------------------------------------------------

    transaction_costs = (
        TRANSACTION_COST
        * turnover
    )

    # --------------------------------------------------------
    # Apply today's weights to next day's return
    # --------------------------------------------------------

    portfolio_weights = (
        weights.shift(1)
    )

    aligned_returns = asset_returns.loc[
        portfolio_weights.index
    ]

    valid = (
        portfolio_weights.notna().all(axis=1)
    )

    portfolio_weights = (
        portfolio_weights.loc[valid]
    )

    aligned_returns = (
        aligned_returns.loc[valid]
    )

    transaction_costs = (
        transaction_costs.loc[valid]
    )

    # --------------------------------------------------------
    # Gross portfolio return
    # --------------------------------------------------------

    gross_returns = (
        portfolio_weights[
            "NIFTYBEES_weight"
        ]
        * aligned_returns[
            "NIFTYBEES.NS"
        ]
        +
        portfolio_weights[
            "GOLDBEES_weight"
        ]
        * aligned_returns[
            "GOLDBEES.NS"
        ]
    )

    # --------------------------------------------------------
    # Net return
    # --------------------------------------------------------

    net_returns = (
        gross_returns
        - transaction_costs
    )

    # --------------------------------------------------------
    # Cumulative return
    # --------------------------------------------------------

    cumulative = np.exp(
        net_returns.cumsum()
    )

    return (
        net_returns,
        cumulative,
        turnover.loc[net_returns.index]
    )


# ============================================================
# BENCHMARKS
# ============================================================

def benchmark_returns(asset_returns):

    nifty_returns = asset_returns[
        "NIFTYBEES.NS"
    ]

    gold_returns = asset_returns[
        "GOLDBEES.NS"
    ]

    static_5050_returns = (
        0.5 * nifty_returns
        +
        0.5 * gold_returns
    )

    benchmarks = pd.DataFrame(
        index=asset_returns.index
    )

    benchmarks[
        "NIFTY Buy & Hold"
    ] = np.exp(
        nifty_returns.cumsum()
    )

    benchmarks[
        "GOLD Buy & Hold"
    ] = np.exp(
        gold_returns.cumsum()
    )

    benchmarks[
        "Static 50-50"
    ] = np.exp(
        static_5050_returns.cumsum()
    )

    return (
        benchmarks,
        static_5050_returns,
        nifty_returns,
        gold_returns
    )