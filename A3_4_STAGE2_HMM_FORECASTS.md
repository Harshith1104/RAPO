# Corrected Gaussian HMM risk forecasts

Stage 2 / stage2-risk-v1. Predictive research only; no trades, investment P&L, portfolio, or alpha claim.

H1=2 states, H2=3 states; diagonal Gaussian emissions, one fixed seed, at most 200 EM iterations, tolerance .01. No restart selection. Labels sorted by TRAINING mean log trailing variance; refits never inherit an old label/posterior. Repaired A3.4.1 filtering is reused unchanged.

EM fits complete contiguous training runs using hmmlearn lengths; incomplete emissions break sequences rather than create false transitions across gaps. This independent-segment likelihood sacrifices information: it is NOT exact missing-data EM. At inference/refiltering all canonical sessions are retained: Gaussian marginal likelihood for partial observations, transition-only for fully missing rows. Scaling is learned only on fitted training observations.

Each new fit re-filters its full training calendar under new parameters, initializes evaluation from that terminal posterior, consumes each test session once, then computes q(t+1)=p(t)T. State-conditional risk moments are soft training filtered-state-weighted completed outcomes, anchored at the FIRST future session; five-session outcomes must finish in training. Shrinkage adds 30 training-unconditional pseudo-observations per state. Prediction is q times state moments. Training future outcomes are allowed only as historical labels, never as evaluation information. These are empirical soft-state risk mixtures, not exact HMM-implied multi-day path probabilities.

| model | fold | status | iterations | training_sessions | fitted_observations | training_missing_rows |
| --- | --- | --- | --- | --- | --- | --- |
| H1 | 2021 | CONVERGED | 9 | 990 | 962 | 28 |
| H2 | 2021 | CONVERGED | 26 | 990 | 962 | 28 |
| H1 | 2022 | CONVERGED | 8 | 1238 | 1199 | 38 |
| H2 | 2022 | CONVERGED | 17 | 1238 | 1199 | 38 |
| H1 | 2023 | CONVERGED | 17 | 1486 | 1446 | 39 |
| H2 | 2023 | CONVERGED | 24 | 1486 | 1446 | 39 |

| model | target | n | primary_loss | mae | rmse |
| --- | --- | --- | --- | --- | --- |
| H1 | variance_1 | 738 | -8.44352 | 0.00012548 | 0.000198764 |
| H2 | variance_1 | 738 | -8.49838 | 9.84841e-05 | 0.000205181 |
| H1 | variance_5 | 726 | -8.42989 | 9.20545e-05 | 0.000127595 |
| H2 | variance_5 | 726 | -8.48238 | 7.20864e-05 | 0.000137828 |
| H1 | event_1 | 738 | 0.0934783 | 0.181591 | 0.305742 |
| H2 | event_1 | 738 | 0.0945437 | 0.176238 | 0.30748 |
| H1 | event_5 | 726 | 0.104554 | 0.210011 | 0.323347 |
| H2 | event_5 | 726 | 0.103799 | 0.206742 | 0.322179 |

Convergence uses finite likelihood, iterations below limit and no terminal likelihood drop >.001. Failure falls back visibly to historical forecasts on the same dates and disqualifies promotion. Full transition matrices, covariance, state duration, entropy, scaler, terminal posterior and refit diagnostics are exported; no H3 was tuned after results.

`economic_diagnostics_DESCRIPTIVE.csv` compares current-volatility correlation, future target correlation and outcomes at high/low risk probability. `calm_stress_entropy_refit_diagnostics.csv` reports losses in training-defined calm/stress partitions, high/low entropy (.75 fixed), and first 21 sessions after annual refits versus later. These are descriptive small-sample checks, not additional hypothesis wins or causal proof.

Current volatility versus genuinely future changes (pooled, descriptive; a negative increase correlation means high-risk states do not simply predict further volatility increases):

| model | target | forecast_current_variance_correlation | forecast_future_variance_correlation | risk_probability_future_variance_INCREASE_correlation | high_risk_n | high_risk_fraction_future_variance_increases | low_risk_fraction_future_variance_increases |
| --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | variance_1 | 0.772313 | 0.256482 | -0.0272836 | 326 | 0.300613 | 0.334951 |
| H1 | variance_5 | 0.773224 | 0.474352 | -0.049409 | 322 | 0.385093 | 0.455446 |
| H2 | variance_1 | 0.711279 | 0.174204 | -0.0932069 | 27 | 0.259259 | 0.322082 |
| H2 | variance_5 | 0.739053 | 0.250206 | -0.288335 | 27 | 0.037037 | 0.439199 |
