# Chronological simple-model forecasts

Stage 2 / stage2-risk-v1. Predictive research only; no trades, investment P&L, portfolio, or alpha claim.

Gate B passed BEFORE the first historical HMM fit; timestamps and baseline parquet hash are in `baseline_gate.json`. All three baseline folds were regenerated exactly before HMM fitting.

Historical = expanding mean squared return through t (minimum 252 observations); rolling = trailing 21 calendar sessions with ≥15 observations; EWMA λ=.94 with missing returns skipped, no fabricated zero-return update. Early training warm-up uses the preceding-year training mean; evaluation starts well after warm-up. Updating observed history during evaluation is permitted; fitted calibration parameters stay fixed. Five-day variance forecasts use the same daily variance persistence approximation.

VIX predictor = training NNLS intercept+slope on (lagged VIX/100)^2/252, independently calibrated to each variance horizon. Missing VIX falls back to historical variance. Non-historical baseline event probabilities use an unweighted regularized logistic mapping of log variance; historical uses training event frequency with Beta(1,1) smoothing. Separate event_logistic uses trailing variance, lagged VIX, trailing five-return sum and 63-session drawdown. Training-only medians and scaling, C=1, no class balancing (which would distort probabilities). Baseline parameters and latest completed calibration labels are exported.

Variance forecasts are squared decimal daily returns. Five-session variance is the mean of five squared returns; its annualized volatility proxy is sqrt(252×variance). This is NOT intraday realized variance, and NIFTY is a price index, not a total-return index.

| model | target | n | primary_loss | mae | rmse |
| --- | --- | --- | --- | --- | --- |
| historical | variance_1 | 738 | -8.29707 | 0.000118612 | 0.000186814 |
| rolling21 | variance_1 | 738 | -8.50749 | 8.80248e-05 | 0.000177917 |
| ewma94 | variance_1 | 738 | -8.52445 | 8.69617e-05 | 0.000176647 |
| vix_calibrated | variance_1 | 738 | -8.40884 | 0.00012011 | 0.000184644 |
| historical | variance_5 | 726 | -8.29105 | 8.76465e-05 | 0.000108605 |
| rolling21 | variance_5 | 726 | -8.48991 | 5.58284e-05 | 9.28815e-05 |
| ewma94 | variance_5 | 726 | -8.50491 | 5.54494e-05 | 9.22227e-05 |
| vix_calibrated | variance_5 | 726 | -8.44169 | 7.41279e-05 | 9.8832e-05 |
| historical | event_1 | 738 | 0.0970675 | 0.186936 | 0.311557 |
| rolling21 | event_1 | 738 | 0.0952092 | 0.178667 | 0.30856 |
| ewma94 | event_1 | 738 | 0.0953068 | 0.177741 | 0.308718 |
| vix_calibrated | event_1 | 738 | 0.0950329 | 0.174997 | 0.308274 |
| event_logistic | event_1 | 738 | 0.0943735 | 0.175655 | 0.307203 |
| historical | event_5 | 726 | 0.105809 | 0.21296 | 0.325282 |
| rolling21 | event_5 | 726 | 0.104404 | 0.208167 | 0.323116 |
| ewma94 | event_5 | 726 | 0.104706 | 0.208098 | 0.323583 |
| vix_calibrated | event_5 | 726 | 0.105029 | 0.208262 | 0.324081 |
| event_logistic | event_5 | 726 | 0.104357 | 0.206328 | 0.323044 |

Event classifier intentionally has no variance forecast; all variance models share matched dates, and all event models share matched dates. GARCH omitted to keep a bounded preregistered challenge.
