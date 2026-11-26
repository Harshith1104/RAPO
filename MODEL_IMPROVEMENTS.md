# Model Improvements (Phases 1–5)

## Implemented

- Preserved the legacy in-sample entry point and the original walk-forward 2/3-state HMM strategies.
- Added separate Predictive 2-State and Predictive 3-State HMM-MVO strategies.
- At decision close `t`, the fitted HMM forward filter produces
  `p(S_t | x_<=t)`. The one-day forecast is `p(S_t | x_<=t) @ transmat_`.
- State-conditional means and covariances are estimated only from the current
  expanding training window. Sparse states use explicitly documented
  training-window unconditional moments.
- The predicted mean is the probability-weighted conditional mean. Predicted
  covariance uses the law of total covariance (within-state plus between-state
  uncertainty). Both are annualized before the existing long-only Markowitz optimization.
- Retained confidence adjustment, the 5% no-trade band, 0.1% proportional cost,
  and close-`t` decision / return-`t+1` execution convention.
- Added initial 50/50 buy-and-hold and maintained 50/50 as distinct benchmarks.
- Added standard arithmetic-return Sharpe with an explicit 6% annual risk-free
  rate. Legacy return/Sharpe definitions remain labeled in the output table.
- Added cumulative return, Calmar, estimated costs, and final value from ₹100.

## Audit findings

- `legacy_in_sample_main.py` fits on the full sample; its artifacts are exploratory,
  not out-of-sample evidence. `main.py` uses the causal walk-forward implementation.
- `src/features.py` uses full-sample 1%/99% quantiles and is unsafe for historical
  out-of-sample evaluation. The walk-forward path instead uses fixed clipping and
  backward-looking rolling features in `prepare_causal_features`.
- Test probabilities are explicitly forward-filtered. `predict_proba`/Viterbi
  outputs on the training window are used only to estimate training parameters.
- Scalers, HMM fits, state labels, state moments, and optimizers are fit only on
  the expanding training portion of each fold.
- Active `price_cache.csv` has positive, unique, complete rows. The backup shows
  scale-corrupted values on 19–20 December 2019 (roughly 1/100 for gold and 1/10
  for equity); those two rows were already excluded from the active cache. The
  backup is preserved and the exclusion is recorded by `data_quality_audit.csv`.
- HMM turnover is the sum of absolute target-weight changes. As in the baseline,
  it does not reconstruct small pre-trade weight drift between signals; this is a
  disclosed cost approximation, not hidden precision.

## Deliberately not implemented

Per the requested stop point, no weekly/monthly frequency sweep, band sweep,
turnover penalty, new feature set, covariance shrinkage, return shrinkage,
weight caps, or risk-aversion tuning was performed.

