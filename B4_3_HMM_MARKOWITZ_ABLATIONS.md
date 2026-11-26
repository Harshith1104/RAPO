# B4.3 — risk and numerical target ablations

**No incremental HMM/financial promotion.** The required A–G controls ran, plus universe/reversal/vol-momentum, signal-weighted Top10, minimum variance, three-state and uncertainty sensitivities:14 configurations. 462 attempted target snapshots;438 succeeded. All accepted weights are long-only,90% equities/10% cash,≤10% per stock. Maximum numerical violation2.45e−15.33 dates support main non-three-state controls;22 dates support the complete primary matrix. Eleven three-state target dates fail state support; thirteen uncertainty targets fail constraints/solver checks and emit **no fallback**. Last supported target is2023-11-01; there is no invented December rebalance.

Expected returns enter MVO only after held-out calibration, daily-unit conversion and shrinkage. Same universe, cutoffs, budget, cap and optimizer curvature are used for D/E/F/G. Daily objective: mu'w −10w'Cw −.02||w−anchor||² −tau*T, with optional1.96×residual-uncertainty penalty. Tau=0 for D and.0001 for E/F/G. T is halfL1 **including cash and disappeared holdings**, relative to the previous theoretical target, not drifted executed holdings. Primary maximum target distance.9 preserves exact Top10 controls; only the separately labeled uncertainty sensitivity uses.2 after initial deployment. This clarification was frozen before risk fits, not selected from risk outcomes.

MVO operates on the identical eligible universe rather than requiring all models to hold the same ten securities; changing the constructor is the tested allocation component. Signal-weighted Top10 uses ordinal score strengths, not uncalibrated scores as monetary expected returns. Minimum variance is independent of alpha calibration.

| Control | Median target distance | Plain-covariance daily ex-ante risk | Effective holdings |
|---|---:|---:|---:|
| A momentum Top10 | .720000 | .012787 | 10.00 |
| B Ridge Top10 | .630000 | .011698 | 10.00 |
| C XGB Top10 | .630000 | .011548 | 10.00 |
| D conventional MVO | .313141 | .009371 | 11.80 |
| E cost-aware MVO | .306780 | .009371 | 11.82 |
| F two-state covariance | .316172 | .009462 | 12.19 |
| G volatility covariance | .349573 | .010017 | 11.26 |

These22 paired targets show a small penalty-associated reduction in **target distance**, not proven trading-cost savings. Lower model-implied risk is not realized risk/alpha. Values are evaluated on common plain covariance to avoid declaring a risk model superior merely because it forecasts smaller variances. [All constructors, failures and diagnostics](outputs/b4_3/v2/allocation_diagnostics.csv).

## Risk forecasts

Six annual HMM fits passed fit checks; sparse state-conditioned covariances can still fail later support. Fit data ends previous year; forward-filtered state probabilities only. Weighted state moments use≥50 state mass/effective observations,126-row pooling toward Ledoit–Wolf, and the full within-state plus between-state-mean covariance mixture. No smoothed states or fitted state labels enter the stock ranker. Simple volatility scales shrinkage covariance using past60-session variance ratios, clipped.25–4 in variance space.

On387 common subsequent daily observations, per-dimension Gaussian covariance losses (lower better): plain−7.384029; volatility−7.388114; HMM2−7.414985; HMM3−7.427351. HMM2-minus-plain mean−.030956, Holm p=.226810; HMM2-minus-volatility−.026871, Holm p=.395176. The latter reverses sign in2022. No risk challenger passes both gates; three-state results remain a sensitivity, not a post-hoc winner. Average basket variance forecasts are.00017344/plain,.00011818/vol,.00016356/HMM2 against realized basket square.00010049, so simple volatility has better aggregate scale calibration even though its multivariate loss is worse.

Risk forecasts are **one session**, while ranks target20 sessions. Optimizer units remain daily; no assumption that a daily state covariance automatically solves a20-session execution problem. [Matrices and asset order](outputs/b4_3/v2/covariance_forecasts.npz), [state diagnostics](outputs/b4_3/v2/hmm_diagnostics.json), [losses](outputs/b4_3/v2/risk_forecasts.csv). Net utility and portfolio performance remain unavailable.
