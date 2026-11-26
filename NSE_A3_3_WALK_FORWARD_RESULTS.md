# Phase A3.3 walk-forward and holdout results

## Evaluation status

- Development walk-forward: 27 candidate-year observations across 2020-2022.
- Validation: 245 sessions in 2023.
- Final holdout: 495 sessions from 2024-01-01 through 2025-12-31.
- Final configuration evaluated once; receipt status `COMPLETED_ONCE`.

Complete tables are in `outputs/nse_a3_3/development_walk_forward_candidates.csv`,
`validation_summary.csv`, and `final_summary.csv`. The separately exported
`walk_forward_folds.csv` is a post-validation diagnostic of the selected
specification and is not used as leakage-free development evidence.

## Final results after modeled costs

| Strategy | Annual return | Volatility | Sharpe | Sortino | Max DD | Alpha (annual) |
|---|---:|---:|---:|---:|---:|---:|
| Mean reversion | 13.37% | 12.28% | 0.609 | 0.874 | -16.34% | 3.69% |
| Low volatility | 12.65% | 11.00% | 0.608 | 0.901 | -15.25% | 3.35% |
| Equal weight | 12.31% | 12.56% | 0.524 | 0.714 | -15.61% | 2.53% |
| NIFTY 50 price index | 9.84% | 12.97% | 0.339 | 0.456 | -15.77% | 0.00% |
| Multi-factor | 9.43% | 14.23% | 0.295 | 0.359 | -20.70% | -0.14% |
| Robust MVO | 8.77% | 12.49% | 0.269 | 0.348 | -19.88% | -0.34% |
| Momentum | 4.33% | 17.44% | -0.002 | -0.003 | -23.40% | -5.11% |
| Multi-factor + HMM | 7.92% | 13.06% | 0.203 | 0.238 | -19.02% | -1.30% |
| Robust MVO + HMM | 5.77% | 11.61% | 0.040 | 0.049 | -19.08% | -2.95% |
| Momentum + HMM | 1.77% | 16.25% | -0.168 | -0.186 | -22.38% | -7.40% |

The 95% moving-block alpha intervals all span zero. Examples: equal weight
`[-1.79%, 6.77%]`, mean reversion `[-3.20%, 9.81%]`, low volatility
`[-3.12%, 9.19%]`, and momentum + HMM `[-17.21%, 0.72%]`.

These results are retrospective fixed-panel evidence, not a forecast or an
investable performance claim.
