# Phase 6 Experiment Report

## Scope and execution

Phase 6 was executed on the unchanged adjusted-price cache. The outer test is
1 January 2018–29 May 2026. Each of 17 expanding-window outer folds contains a
126-day inner chronological validation window. Candidate parameters are chosen
on that inner window, frozen, and then used on the following outer fold.

Phase 6 uses drift-aware accounting: actual holdings move with asset returns,
and turnover is measured from those pre-trade holdings to the new target. This
is more exact than the Phase 5 target-to-target turnover approximation, so the
Phase 6 baseline numbers differ slightly from the preserved Phase 5 results.

The run performed 68 HMM fits and 1,394 inner candidate evaluations. All
reported strategy results below are concatenated unseen outer-fold returns.

## Phase 5 reference baseline

| Strategy | Annual return | Sharpe | Max drawdown |
|---|---:|---:|---:|
| Predictive 2-State | 14.01% | 0.642 | -19.73% |
| Predictive 3-State | 14.92% | 0.711 | -23.88% |
| Static initial 50-50 | 17.17% | 0.896 | -20.18% |
| Rebalanced 50-50 | 16.95% | 0.921 | -22.08% |

## Phase 6 outer-test results

| Strategy | Ann. return | Sharpe | Max DD | Ann. turnover | Costs | Final ₹100 |
|---|---:|---:|---:|---:|---:|---:|
| Gold buy & hold | 21.29% | 0.895 | -24.44% | 0.00 | 0.0000 | ₹489.76 |
| Static initial 50-50 | 17.17% | 0.896 | -20.18% | 0.00 | 0.0000 | ₹368.34 |
| Rebalanced 50-50 | 16.95% | **0.921** | -22.08% | 1.21 | 0.0100 | ₹362.73 |
| Hybrid Predictive 2-State | **15.95%** | **0.830** | **-18.98%** | 3.76 | 0.0310 | ₹338.01 |
| Turnover-Controlled Predictive 3-State | 15.00% | 0.718 | -20.31% | 10.87 | 0.0895 | ₹315.98 |
| Original 3-State | 14.99% | 0.700 | -25.61% | 16.13 | 0.1327 | ₹315.71 |
| Turnover-Controlled Predictive 2-State | 14.95% | 0.702 | -20.05% | 5.66 | 0.0465 | ₹314.76 |
| Predictive 3-State | 14.92% | 0.710 | -23.94% | 14.73 | 0.1213 | ₹314.10 |
| Robust-MVO Predictive 3-State | 14.80% | 0.711 | -22.37% | 12.88 | 0.1060 | ₹311.36 |
| Robust-MVO Predictive 2-State | 14.44% | 0.692 | -19.52% | 7.15 | 0.0588 | ₹303.39 |
| Hybrid Predictive 3-State | 14.15% | 0.663 | -20.61% | 8.91 | 0.0733 | ₹297.12 |
| Predictive 2-State | 14.08% | 0.645 | -19.68% | 7.98 | 0.0657 | ₹295.60 |
| Original 2-State | 13.81% | 0.619 | -19.83% | 8.15 | 0.0670 | ₹289.94 |
| NIFTY buy & hold | 11.61% | 0.413 | -36.34% | 0.00 | 0.0000 | ₹246.92 |

Costs are summed proportional return deductions, not currency amounts.

## Experiment A — turnover reduction

The nested candidates combined daily/weekly/monthly schedules, L1 no-trade
bands of 0/5/10/15%, and turnover penalties of 0/0.002.

- Two-state selection chose weekly in 7 folds, monthly in 6, and daily in 4.
  A nonzero turnover penalty was chosen in 8 of 17 folds.
- Three-state selection chose weekly in 9 folds, monthly in 4, and daily in 4.
  A nonzero penalty was chosen in 7 folds.
- Two-state annual turnover fell from 7.98 to 5.66; return increased from
  14.08% to 14.95% and Sharpe from 0.645 to 0.702.
- Three-state turnover fell from 14.73 to 10.87; return increased slightly
  from 14.92% to 15.00%, Sharpe from 0.710 to 0.718, and drawdown improved from
  -23.94% to -20.31%.

Lower turnover helped in this run, although selected frequency/band choices
varied substantially between folds and are not evidence of a universal setting.

## Experiment B — robust MVO

Expected-return shrinkage, diagonal covariance shrinkage, 5/10/20% allocation
floors, and risk aversion 2.5/5/10 were tested one change at a time.

- The 2-state robust strategy improved return (14.44%), Sharpe (0.692),
  volatility, and drawdown relative to its predictive baseline.
- The 3-state robust strategy reduced volatility, drawdown, and turnover, and
  increased Sharpe only marginally (0.710 to 0.711), but return fell to 14.80%.
- The 20–80% bounds were selected in 4 of 17 two-state folds and 6 of 17
  three-state folds. Risk aversion 10 was selected frequently for two states;
  return shrinkage 50% and risk aversion 2.5 were frequent for three states.

Robustness controls improved stability, but did not reliably improve net return.

## Experiment C — hybrid HMM + static 50-50

Candidates were fixed tactical strengths 0/0.25/0.5/0.75/1, calibrated
confidence blending, and uncertainty-penalized utility blending.

- The 2-state hybrid achieved the strongest HMM result: 15.95% return, 0.830
  Sharpe, -18.98% drawdown, and 3.76 annual turnover.
- Inner validation selected lambda zero in 10 of 17 two-state folds. This is
  direct evidence that abstaining from tactical allocation was often preferred.
- The 3-state hybrid deteriorated to 14.15% return and 0.663 Sharpe, although
  drawdown improved to -20.61%. Lambda zero was selected in 7 folds.
- Confidence calibration was never selected. The confidence rule frequently
  abstained, but did not offer enough inner-validation advantage to win a fold.

## Winners and benchmark comparison

- Highest annual return overall: Gold buy & hold, 21.29%.
- Highest Sharpe overall: Rebalanced 50-50, 0.921.
- Best (least severe) maximum drawdown: Hybrid Predictive 2-State, -18.98%.
- Highest HMM return and Sharpe: Hybrid Predictive 2-State, 15.95% and 0.830.
- No HMM strategy beat Static 50-50 or Rebalanced 50-50 on annual return or
  Sharpe. Hybrid Predictive 2-State did beat both on maximum drawdown.

## Why HMM Did or Did Not Outperform Static 50-50

The evidence suggests that predicted regimes contained some useful risk-control
information: turnover control improved both models, and the two-state hybrid
produced the lowest drawdown. However, the tactical forecasts were not accurate
or stable enough to overcome estimation error and trading costs. Unshrunk MVO
amplified small conditional-mean differences, particularly in a two-asset
universe where every tactical decision is essentially one equity-versus-gold
bet. The repeated selection of lambda zero shows that historical inner windows
often found no reliable advantage over 50-50. The 3-state hybrid’s deterioration
also indicates that additional state complexity did not translate into more
useful allocation decisions.

## Limitations and risks

The 2018–2026 history has now been examined repeatedly. Nested validation
protects fold-level parameter selection, but it cannot undo research-level
selection bias from designing Phase 6 after seeing earlier results. The small
universe, vendor-price assumptions, proportional-cost model, HMM Gaussian
assumptions, and one 126-day inner validation block per fold remain material
limitations. Freeze the design and conduct forward paper trading on new data
before making an independent performance claim.

