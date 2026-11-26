# B4 — Chronological prediction results; backtest NOT executed

**B4 incomplete: no historical executions, equity curves, net returns or trade log exist.** This heading records the requested stage's actual disposition, not a claim that predictive losses are a backtest.

## Executed walk-forward models

Train through 2020, evaluate 2021; train through 2021, evaluate 2022; train through 2022, evaluate 2023. HMM/scaling/signal calibration freeze separately within each fold. Rolling historical means update causally using prior data. Signal features use only admitted observations; forecast horizon is daily return at t+1 with information through t−1. All models use the identical intersection for final metrics (714 dates). No 2024–2025 or pre-freeze 2026 historical performance is called independent/prospective.

| Model | Daily MSE | Daily MAE | Mean rank IC | Holm p (12) |
|---|---:|---:|---:|---:|
| ensemble | 0.000288366 | 0.0120784 | 0.00403 | 1.0000 |
| historical_mean | 0.000289195 | 0.0120960 | -0.00157 | 1.0000 |
| hmm2_momentum | 0.000288550 | 0.0120629 | -0.01443 | 1.0000 |
| hmm2_reversal | 0.000288539 | 0.0120630 | -0.00312 | 1.0000 |
| hmm2_shrinkage | 0.000288527 | 0.0120629 | -0.01387 | 1.0000 |
| hmm3_shrinkage | 0.000288617 | 0.0120652 | -0.01437 | 1.0000 |
| low_volatility | 0.000288322 | 0.0120773 | -0.00203 | 1.0000 |
| momentum126 | 0.000288372 | 0.0120781 | -0.00710 | 1.0000 |
| momentum63 | 0.000288372 | 0.0120784 | -0.00794 | 1.0000 |
| pooled_shrinkage | 0.000288325 | 0.0120775 | -0.00157 | 1.0000 |
| reversal3 | 0.000288338 | 0.0120774 | 0.01735 | 0.2594 |
| volatility_momentum | 0.000288352 | 0.0120779 | -0.00328 | 1.0000 |

Daily return errors are decimal returns, not INR price errors. Rank IC is cross-sectional Spearman correlation. Twelve specifications are registered; no discarded configurations or post-hoc parameter hunt. [Per-date scores](outputs/b4/v1/forecast_date_metrics.csv), [fold metrics](outputs/b4/v1/forecast_folds.csv), [timestamped forecasts](outputs/b4/v1/forecasts.parquet).

Reversal's fold rank ICs are **0.01735 / 0.00436 / 0.03049** (2021/2022/2023). HMM2 momentum's are **0.01298 / −0.02165 / −0.03488**. These are development findings, not pristine holdout proof. There is no NIFTY/total-return comparison: the model's market proxy is a fixed-stock basket.

## Why execution-aware testing stopped

Actual provider evidence shows adjusted historical units (HDFCBANK approximately half authentic NSE OHLC) and no development-period action events from the requested endpoint. Existing screened return permissions explicitly do not grant execution. Claiming share quantities, fill prices, overnight action cash/holdings or net costs from these inputs would bypass that boundary. A quiet action endpoint is not a licence to ignore corporate actions. Four isolated matching dates for other symbols do not certify 2017–2023.

[Execution evidence guard](research/b4/audit.py) rejects exploratory/vendor/analytical-return capabilities as execution inputs. Tests demonstrate that even an analytically verified return does not silently become an unadjusted-price capability.

## Costs and missing metrics

The [broker's current fee schedule](https://upstox.com/brokerage-charges/) was checked: equity-delivery STT is 0.1% on both sides; GST is 18% on specified services; current delivery stamp duty is 0.015% buy-side. The page contains differing effective-date blocks and IPFT descriptions, so a historical schedule needs date-specific official reconciliation. Today's schedule was **not applied** to all 2017–2023 dates. No uncalibrated spread/slippage/impact assumptions were converted into “realistic net alpha.”

CAGR, Sharpe/Sortino, drawdown, Calmar, equity curves, gross/net P&L, tracking error, trade durations, actual costs, beta and cash/holdings reconciliation: **NOT ESTIMABLE FROM THIS EXECUTED PILOT**. An execution backtester, cash/buy-hold/rebalanced benchmarks and cost/delay/liquidity stresses remain unimplemented in B4; numerical allocation diagnostics are not substitutes. The B3 live paper engine still uses its original disclosed simplified fee contract and is unchanged.

