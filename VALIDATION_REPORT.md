# Validation Report

## Protocol

The evaluation starts after 31 December 2017 and ends on 29 May 2026. It uses
17 contiguous outer test folds of up to 126 trading days. For every fold, all
data through the preceding trading close form an expanding training window.
The scaler, each Gaussian HMM, regime labels, return moments, covariance, and
portfolio rules are frozen before processing that fold.

Within a test fold, state inference is recursive forward filtering. An
observation at `t` updates the filtered posterior at `t`; the transition matrix
then forecasts the state at `t+1`. The resulting close-`t` portfolio decision
earns the close-`t` to close-`t+1` return. No smoothed test posterior is used.

No hyperparameter search was executed in this phase: state counts (2/3),
retraining interval, risk aversion, confidence thresholds, band, and costs were
preconfigured. Therefore an inner validation loop was unnecessary for this run.
Any future tuning must use chronological validation nested inside each outer
training window, never the 2018–2026 outer results.

## Automated checks

Nine tests cover chronological cutoff behavior, future-price perturbation
invariance, one-day state forecasts, conditional moments, long-only unit-sum
weights, lagged execution, transaction costs, and benchmark definitions.

## Data quality

The active cache spans 1 January 2015–29 May 2026 with 2,814 rows, no duplicate
dates, missing values, nonpositive prices, or absolute log returns above 20%.
The backup contains demonstrably mis-scaled values for 19–20 December 2019.
Those dates are absent from the active cache; no other rows were altered or
deleted during this work. See `outputs/walk_forward/data_quality_audit.csv`.

## Limitations

These outer results have now been inspected repeatedly, including in the prior
project baseline. They are out-of-sample by fold, but no longer constitute a
pristine final confirmation set for human model selection. The next defensible
step is a locked specification evaluated by forward paper trading or on a later,
untouched time interval. Results also depend on Yahoo adjusted-price quality,
the HMM distributional assumptions, and simplified proportional trading costs.

