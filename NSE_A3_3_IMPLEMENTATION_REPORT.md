# Phase A3.3 implementation report

## Outcome

Phase A3.3 is complete. The independent `research/nse_alpha` package uses all
40 qualified equities plus NIFTY 50 and India VIX from 2017-01-02 through
2025-12-31. It leaves the Phase 5/6 Python modules, C++ matching/replay engine,
and prior outputs unchanged.

The final 2024-2025 experiment was executed once after configuration freeze.
The receipt is `outputs/nse_a3_3/FINAL_HOLDOUT_RUN_RECEIPT.json`; the frozen
configuration SHA-256 is
`226fcce9570ce506702e84314c68b6641a9e51fd12a452965e98494ce43fa42c`.

The central result is negative: HMM conditioning did not add out-of-sample
alpha to momentum, multi-factor, or robust MVO after costs. This is reported
without post-holdout strategy reselection.

## Implemented components

- Qualified-only, provenance-preserving multi-stock panels.
- Adjusted close/open return accounting with raw open and volume retained for
  execution and liquidity calculations.
- Monthly equal weight, momentum, mean reversion, low volatility, multi-factor,
  and Ledoit-Wolf covariance-shrunk long-only MVO.
- Expanding two- and three-state Gaussian HMMs, plus a training-only volatility
  tercile baseline.
- Forward filtering and next-session probabilities; no HMM smoothing is used.
- Next-open execution, direction-specific costs, prior-data ADV capacity,
  turnover limits, minimum trade size, partial fills, and cash funding.
- Matched HMM/non-HMM and validation-frozen constant-exposure comparisons.
- Block-bootstrap alpha intervals and paired tests with Benjamini-Hochberg
  multiple-testing adjustment.

## Stage gates

| Stage | Evidence | Status |
|---|---|---|
| A: five-stock pilot | 496 days, 119 trades, maximum exposure 1.0 | PASS |
| B: 40-stock baselines | 40/40 qualified symbols and development folds | PASS |
| C: regime models | all 12 HMM refits converged; causal-filter tests pass | PASS |
| D: frozen final | 495 sessions, 13 portfolios, guarded receipt | COMPLETE ONCE |

The pilot minimum cash was `-4.66e-10` INR, floating-point roundoff inside the
`1e-6` accounting tolerance, not an economic overdraft.

## Architecture

- `config.py`: immutable protocol, fee scenario, checksum/freeze guard.
- `data.py`: A3.2B loader adapter, adjustment factors, provenance.
- `signals.py`: time-safe ranks and portfolio target construction.
- `regimes.py`: causal features, expanding HMMs, alignment, diagnostics.
- `portfolios.py`: exposure conditioning and constrained robust MVO.
- `backtest.py`: next-open cash/holdings ledger and execution constraints.
- `analytics.py`: performance, bootstrap uncertainty, multiple testing.
- `experiment.py`: staged selection, guarded final run, exports.

## Preservation

All 61 Python tests passed. The Release C++ suite passed 5/5 targets, and the
synthetic exchange demo completed normally. No HFT strategy, artificial
order-book reconstruction, live brokerage integration, or website work was
added.

## Remaining limitations

Corporate actions are represented through the vendor's ex-post adjusted-close
factor, applied to that session's raw open for return continuity. The simulator
does not maintain explicit share-count transformations or independently
reconstruct every dividend/split. Intervals with invalid factors are rejected,
but vendor adjustment accuracy remains a dependency. A hard ex-ante portfolio
volatility cap was not activated; risk is controlled through long-only bounds,
MVO risk aversion, concentration, turnover, liquidity, and optional regime cash.
