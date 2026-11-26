# Stage A uncertainty contract and limitations

A3.5A / Stage A v1. **Historical input gate BLOCKED.** Numerical unit-test components only; no NSE forecasting experiment, covariance evaluation, allocation or trading result.

Mean standard error = sample std/sqrt(n), explicitly labelled IID_DIAGNOSTIC. It is not serial-dependence-robust, a calibrated predictive interval, or probability of investment success. Signal residual_sigma is training residual RMS with fixed ridge, not an independently validated test residual interval or parameter-posterior variance. In-sample fit can be optimistic.

Return volatility/dispersion and uncertainty of its mean are different units of uncertainty; separate fields avoid their interchange. Shrinkage weights are training-only and bounded; forecast clipping flags unrealistic means without changing original observations. No price reconstruction, future-label imputation or missing return zeros. Cross-stock dependence and pooled-center uncertainty are not solved by the simple moment approximation.

No empirical uncertainty coverage, bootstrap interval, forecast-error calibration, covariance instability, HMM entropy or optimized-weight perturbation study was run because real adjusted-return data are not certified and later stages were not reached. These limitations are not numerical-test failures or successful finance validation.
