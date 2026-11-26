# Phase A3.3 HMM regime report

## Model

The market model uses lagged NIFTY return, lagged 21-session realized
volatility, lagged India VIX change, lagged 63-session NIFTY momentum, and
lagged downside volatility. Inputs are standardized within each expanding
training set. Gaussian HMM candidates have diagonal covariance and fixed seeds.

The forward filter updates the posterior one row at a time. The next-session
forecast is `filtered_posterior @ transition_matrix`; historical test rows are
never smoothed using later observations. Missing feature rows carry the prior
state distribution through the transition step and are flagged.

## Retraining and alignment

Models refit annually. All 2-state and 3-state fits for 2020-2025 converged (12
successful fits, zero failed fits). Training grew from 670 complete observations
for the 2020 refit to 1,879 for 2025. Numerical states are relabeled on each
training sample using a documented risk score that combines realized/downside
volatility, return, and momentum. Aligned state 0 is calm/bullish; the final
state is defensive/crisis.

## Selection

The 2023 matched momentum validation was:

| Regime rule | Net annual return | Volatility | Sharpe | Exposure |
|---|---:|---:|---:|---:|
| 2-state HMM | 43.19% | 9.50% | 3.215 | 94.55% |
| 3-state HMM | 39.01% | 8.83% | 3.115 | 86.75% |
| Volatility terciles | 38.10% | 8.98% | 2.993 | 88.28% |

The two-state model was frozen. Its 2023 mean exposure, 99.03% at decision
timestamps used for the constant comparison, was frozen as the risk-matched
exposure. The lower realized 2024-2025 HMM exposure (88.17% for momentum)
illustrates regime-distribution drift; the constant comparator was not
retroactively changed using holdout information.

## Final finding

HMM-conditioned momentum returned 1.77% annualized versus 4.33% for momentum.
HMM-conditioned multi-factor returned 7.92% versus 9.43%. HMM-conditioned MVO
returned 5.77% versus 8.77%. The volatility-rule momentum returned 2.83%.

The evidence does not support an HMM alpha claim. Conditioning reduced exposure
and sometimes volatility, but did not improve matched net performance.
