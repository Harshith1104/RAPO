# Dependence, timing and stylized cost sensitivity

The prespecified inference resamples 2,000 blocks of 63 scheduled sessions with seed 49 and retains missing calendar slots. Daily overlapping 20-session outcomes and stock rows are not independent. There are 723 scored dates but only 37 fixed-stride nonoverlap observations and roughly 11.48 scorable 63-session block-equivalents. The interval/p are approximations, not a guarantee of correct small-sample coverage. No multiplicity-adjusted claims are made for secondary sensitivities.

| Frozen scenario | Scored dates | Paired delta IC |95% block interval / status|Two-sided p|
|---|---:|---:|---|---:|
| primary | 723 | -0.00041959 | [-0.00290497, +0.00272824] | 0.7686 |
| lag 1 | 723 | +0.00077496 | [-0.00247284, +0.00292053] | 0.5732 |
| lag 5 | 723 | -0.00047654 | [-0.00289772, +0.00322062] | 0.7536 |
| all_actions_lag2 | Not fit | — | Coverage blocked: 2021 training dates 112 < 126 | — |

The primary and lag 5 increments are negative; lag 1 is positive but its interval includes zero. Timing robustness therefore does not support a stable positive increment. All-actions exclusion is **not demonstrated robust**: the 2021 fold has only 112 valid training dates versus 126 required. No parameter, threshold or fold was changed to force that sensitivity to run. A future separate protocol would need sufficient additional pre 2017 training coverage or a newly specified chronology; inventing fourteen training dates is not permitted.

Source-choice sensitivity is constrained: the alternate vendors contain adjusted and materially conflicting values, with no compatible verified raw unit chain. No alternate-source fit or substitution was attempted. Official versus vendor differences remain in the inherited reconciliation artifacts.

Cost diagnostics use 36 computable fixed 20-stride top 4-minus-bottom 4 paired **price-mark spreads**, gross exposure 2. The forecast selection uses past scores; missing future selected outcomes cause an omitted pair, never replacement. Of 38 scheduled rebalances,2 are uncomputable. Mean absolute one-way weight change is 2.5000 for B2 and 2.4444 for V1, as fractions of reference capital.

|One-way cost bps|B2 mean 20-session spread bps|V1 mean 20-session spread bps|V1−B2 bps|
|---:|---:|---:|---:|
| 0 | +18.492 | -3.223 | -21.715 |
| 5 | +5.992 | -15.446 | -21.438 |
| 10 | -6.508 | -27.668 | -21.160 |
| 25 | -44.008 | -64.334 | -20.326 |
| 50 | -106.508 | -125.446 | -18.938 |

The volume arm does not improve this gross or cost-subtracted spread proxy. **These are not executable net returns**: close marks are not fills, the forecast cutoff does not certify access at the prior close, cash dividends are omitted, short borrow/taxes/impact constraints are absent, and future-label censoring conditions the diagnostic sample. No annualized return, Sharpe, turnover-optimized rule or deployable alpha claim is reported.
