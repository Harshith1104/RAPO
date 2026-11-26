# Phase A3.3 signal report

## Definitions

- Momentum: cross-sectional percentile rank of trailing adjusted return;
  12-minus-1 excludes the most recent 21 sessions.
- Mean reversion: descending rank of the negative recent adjusted return.
- Low volatility: descending rank of trailing realized-volatility safety
  (lower volatility receives the higher score).
- Multi-factor: weighted average of complete-case cross-sectional ranks.
- Equal weight: all currently available fixed-panel names.
- Robust MVO: 252-session trailing mean with 75% cross-sectional mean shrinkage,
  Ledoit-Wolf covariance, long-only 10% bounds, and risk aversion 8.

Ranks preserve missing values. A security is excluded when any required signal
or execution observation is unavailable; no future-aware fill is used.

## Development walk-forward

Mean results across the 2020, 2021, and 2022 one-year development folds were:

| Family | Candidate with highest mean fold Sharpe | Mean annual return | Mean Sharpe |
|---|---:|---:|---:|
| Momentum | 126 sessions | 26.87% | 0.789 |
| Reversal | 10 sessions | 35.16% | 1.278 |
| Low volatility | 63 sessions | 23.86% | 1.150 |

These folds diagnose candidate stability; they do not use 2024-2025.

## 2023 validation selection

Validation selected 12-minus-1 momentum (Sharpe 3.220), 3-day reversal (2.497),
21-day volatility (2.690), and factor weights `(0.50,0.25,0.25)` (3.087).
The selections differ from the best average development candidates, an early
warning that one-year validation rankings were unstable.

## Final signal outcomes

| Strategy | Net annual return | Volatility | Sharpe | Max drawdown |
|---|---:|---:|---:|---:|
| Equal weight | 12.31% | 12.56% | 0.524 | -15.61% |
| Momentum | 4.33% | 17.44% | -0.002 | -23.40% |
| Mean reversion | 13.37% | 12.28% | 0.609 | -16.34% |
| Low volatility | 12.65% | 11.00% | 0.608 | -15.25% |
| Multi-factor | 9.43% | 14.23% | 0.295 | -20.70% |
| Robust MVO | 8.77% | 12.49% | 0.269 | -19.88% |
| NIFTY 50 price index | 9.84% | 12.97% | 0.339 | -15.77% |

None of the portfolio alpha confidence intervals excluded zero. Equity returns
use adjusted histories while the NIFTY series is identified as a price-index
benchmark; dividend and investability differences limit direct comparison.
