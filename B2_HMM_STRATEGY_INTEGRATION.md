# B2 — HMM and Markowitz integration without promotion

## Historical HMM display is now evidence-supported

B0 withheld regime visualization because display semantics had not been established. B2 inspected `research/nse_risk_stage2/hmm.py`, `research/nse_alpha_repair/filtering.py`, `filtered_and_next_session_probabilities.parquet`, and `hmm_parameters_and_diagnostics.json` under Stage2/v1. Each is hash-bound through the existing read-only archive adapter.

The stored H1/H2 models are two-/three-state Gaussian HMMs. Diagnostics identify convergence, yearly training/refit boundaries, model versions, parameter/state ordering, transition matrices, training moments and missing-feature filtering behavior. Training states are ordered by the standardized log-variance feature; the display therefore uses **lower/middle/higher risk**, not arbitrary bull/bear/crisis semantics. Stored `filtered_t` uses observations through t; `forecast_t+1` is the next-session transition forecast. Refits replay training under the new parameters rather than carrying a posterior from an old parameterization. Diagnostics explicitly specify no smoothing.

The endpoint exposes the latest 252 supported historical rows per model and normalized posterior entropy, not a current 2026 signal. One final boundary row per model has no next session in the stored clock; it is counted and excluded from the joint filtered/next-session view. The original archive is unchanged. Probabilities, sums, dates and refit boundaries are checked before display. Unsupported semantics fail closed.

The previous HMM incremental-value gate remains failed and visible. No fresh HMM fit, new favorable backtest, current regime assertion or production activation was performed. Existing regression tests may exercise their original small model fixtures; no historical research pipeline or Phase 5/6 production fit was rerun.

## Forecast and allocation integration

Stored Stage A mean, pooled-shrinkage and reversal forecasts retain daily units, uncertainty and information cutoffs. Stored direct-v2 covariance diagnostics remain daily squared-decimal-return estimates. The underlying 40-name panel contains 67,336 admitted exploratory observations, not independently certified returns. Publication vintage, action completeness and the exposed 2024–2025 period remain limitations.

Strategy Lab compares equal weight, capped minimum variance, regularized MVO and shrinkage MVO using existing A3.5C/v2 targets and solver records. No optimizer runs to render a page. Weight/cash/cap/constraint checks remain enforced. Minimum variance is the conditional non-HMM analytical baseline; shrinkage/regularized variants remain experimental and unpromoted. Large covariance-assumption sensitivity is visible. These saved 2023 allocations are not current target instructions.

## Current signal and execution policy

The daily-signal status boundary exposes model version, unavailable signal/feature timestamps and probabilities, abstention reasons, data-quality needs and disabled order permissions. It is **not yet a runnable qualified 2026 inference adapter**. Current qualified feature history, publication times, model validity/convergence evidence, a frozen strategy and prospective pre-outcome registry are missing.

| Mode | B2 state |
| --- | --- |
| A — Research preview | Working stored, theoretical comparisons; no orders |
| B — Manual model rebalance | Unavailable: stale historical forecasts cannot become current buy/sell proposals |
| C — Automated forward experiment | Disabled; prerequisites not met, no scheduler or unattended orders activated |

Current manual synthetic orders are real timestamped demo ledger events, not HMM decisions. They do not constitute an HMM forward-performance record. No strategy signals, target decisions, profits or comparative track records were fabricated for blocked strategies. A later qualified implementation would need an independently reviewed input/model contract and prospective decision records before outcome observation. No fresh holdout, certified return capability or historical-fill permission was granted.
