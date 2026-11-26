# Reusable Stage A numerical return engine

A3.5A / Stage A v1. **Historical input gate BLOCKED.** Numerical unit-test components only; no NSE forecasting experiment, covariance evaluation, allocation or trading result.

Implemented research/nse_forecast_a35/return_forecasts.py. Pure numerical functions do not attest their inputs. The real-data entry helper historical_return_read delegates to the unchanged strict CertifiedStore, which currently denies access. The runner audits that denial BEFORE any historical calculation. Historical forecasts export has zero rows.

A1: observed trailing sample mean, bounded, with n/coverage, IID sample standard error and training dispersion. Short-sample securities stay in output as ineligible/NaN; if none eligible the calculation raises.

A2: cross-sectional pooled center; estimated between-mean dispersion less average mean-estimation variance, floored at zero, yields tau. Weight tau/(tau+SE²) shrinks each sample mean toward pool; no future rows used. This normal-normal-style moment approximation is NOT a validated empirical-Bayes dominance result: correlated stock means, common shocks, changing regimes and missing counts undermine simple hierarchical assumptions.

A3: reuse unchanged Stage1 ranks/cumulative_return/market_residuals/residual_reversal primitives. Raw reversal uses the required ORIGINAL compounded three-session reference, not the earlier sum-return alias. Lowvol63 and vol-adjusted momentum126 are existing negative/weak research comparisons; residual reversal explicitly labelled NEGATIVE_CONTROL. Rank scores are centered, not treated as expected money returns. For each stock, fit a historical intercept and ridge slope on COMPLETED signal/return pairs; current missing signals are not forward-filled.

A4: fixed 50/50 pooled-shrinkage mean and ridge-calibrated reversal. No nonlinear learner, stacking search, outcome-selected blending or HMM component. Predictor uncertainty remains descriptive; combination does not manufacture calibrated confidence.

56 demonstration rows (seven definitions × eight SYNTHETIC securities) are saved only as SYNTHETIC_ONLY_return_forecasts.*. They are numerical tests, not evidence of predictive advantage. Columns include decision/information/forecast sessions, horizon/units, mean, uncertainty diagnostics, coverage, eligibility/clipping flags, version, training boundaries, last completed label end and signal provenance. No empirical MSE/MAE/IC win or superiority claim is available.
