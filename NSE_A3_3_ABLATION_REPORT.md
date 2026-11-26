# Phase A3.3 ablation report

## Matched comparisons

All pairs share the universe, decision timestamps, next-open simulator, target
bounds, rebalance schedule, and cost model.

| HMM strategy vs control | Mean daily difference | Raw p | BH-adjusted p | Result |
|---|---:|---:|---:|---|
| Momentum + HMM vs momentum | -0.0107% | 0.058 | 0.087 | Not significant |
| Multi-factor + HMM vs multi-factor | -0.0062% | 0.158 | 0.158 | Not significant |
| MVO + HMM vs MVO | -0.0115% | 0.010 | 0.030 | HMM significantly worse |
| Momentum + HMM vs frozen exposure match | -0.0105% | 0.050 | 0.087 | Not significant |
| Multi-factor + HMM vs frozen exposure match | -0.0060% | 0.154 | 0.158 | Not significant |
| MVO + HMM vs frozen exposure match | -0.0113% | 0.010 | 0.030 | HMM significantly worse |

P-values use paired 10-session moving-block resampling with 1,000 deterministic
replications. Six comparisons are adjusted together using Benjamini-Hochberg.

## Interpretation

The HMM variants did not improve any base strategy. HMM portfolios generally
held less equity, so part of their lower volatility is mechanical. The
validation-frozen constant-exposure controls avoid using the final-period mean
exposure, which would have leaked holdout information. Even against those
controls, there is no positive HMM effect.

The result for MVO is evidence of degradation under this specification, not
proof that HMMs can never help. The short two-year holdout, fixed panel,
diagonal-Gaussian state model, and daily execution abstraction constrain that
inference.
