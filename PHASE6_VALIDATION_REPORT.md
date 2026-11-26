# Phase 6 Validation Report

## Nested chronology

For every outer fold:

1. The expanding outer training history ends before the outer test starts.
2. Its final 126 feature days are reserved as inner validation.
3. A separate scaler, HMM, state labeling, return moments, and covariance model
   are fitted only through the day before inner validation.
4. Candidate strategy parameters are scored using inner validation net returns.
5. Candidates satisfying the predeclared -30% drawdown limit are ranked by
   standard Sharpe after costs, then annual return as a deterministic tie-break.
6. The selected specification is frozen for the following outer fold.
7. The outer HMM/statistics are refit using all information available before
   that outer fold, never the fold itself.

`validate_nested_boundaries` fails closed unless:

`inner_train_end < inner_validation_start <= inner_validation_end < outer_test_start`.

The exact boundaries and choices are saved in `phase6_folds.csv` and
`selected_parameters_by_fold.csv`. All 102 family/state/fold selections satisfy
the chronological assertion.

## Execution and accounting

A close-`t` decision is the target earning the `t+1` asset return. On each return
date, the simulator compares that target with actual weights drifted by earlier
asset returns. A trade occurs only when the date satisfies the selected schedule
and the L1 required trade meets the selected band. Cost is 0.1% times L1 turnover.
After the return, holdings drift according to each asset’s realized performance.

Initial acquisition costs are omitted consistently for all strategies. Buy and
hold has no subsequent turnover. Daily rebalanced 50-50 trades back from drifted
weights, which explains its many small trades.

## Candidate definitions

- Turnover: 24 combinations of 3 frequencies, 4 bands, and 2 penalties.
- Robust MVO: baseline plus two return shrinkages, two covariance shrinkages,
  three tighter bounds, and two alternative risk aversions; dimensions are
  ablated independently.
- Hybrid: five fixed strengths, calibrated confidence, and uncertainty-penalized
  utility blending.

Covariance shrinkage is a convex combination with the diagonal target and is
checked/repaired for numerical PSD within floating-point tolerance. Expected
returns shrink toward the current training-window unconditional mean.

## Automated verification

The complete 19-test suite covers prior Phase 5 chronology plus Phase 6 hybrid
arithmetic, unit-sum and bound constraints, drift-aware bands, schedules,
turnover, costs, execution lag, covariance PSD behavior, deterministic math,
and strict nested boundaries. All tests pass.

## Interpretation boundary

Outer-fold returns are historically out of sample with respect to each fold’s
training and inner selection. They are not wholly untouched confirmation because
the research design was developed after earlier 2018–2026 results were viewed.
No Phase 6 plot labeled as performance uses inner validation data; diagnostic
candidate plots explicitly say “INNER-validation”.

