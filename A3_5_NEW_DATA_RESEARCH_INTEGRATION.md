# Actual exploratory integration and research

Capability: `FREE_SOURCE_EXPLORATORY_RETURN`, separate from VERIFIED_ANALYTICAL_RETURN and every execution/performance gate. A hash-bound `FreeSourceStore` composes the unchanged `ResearchDataStore` using the new source manifest; all strict capability requests reject. It verifies original/normalized bytes and gates exposed years out. Working access:

```python
from research.nse_direct_a35 import CAPABILITY
from research.nse_direct_a35.data import FreeSourceStore
s = FreeSourceStore()  # selects current v2, rejects superseded v1
r = s.load_returns(capability=CAPABILITY, as_of="2023-12-31")
bars = s.load_bars("TCS", capability=CAPABILITY,
                   as_of="2023-06-15", start="2023-06-14", end="2023-06-15")
```

Qualification is private exploratory percentage-price-return screening, not an independently certified adjusted series. Publication/revision vintages remain unknown. The conservative convention observes only through the prior session close and predicts the next session; it cannot prove exact historical availability. Corporate-action metadata are retrospective audit exclusions, never forward predictors; future-effective events do not change earlier screening.2024–2025 is excluded, not a fresh holdout.2026 sample observations are exposed, not future validation.

## Expected-return forecasts actually executed

The existing StageA historical mean, pooled shrinkage and ordinary reversal functions were reused unchanged. Minimum126 observations,252-slot trailing window, fixed bound/ridge and21-session evaluation stride were frozen. Version2 generated108 model/date attempts on36 development dates2021–2023. Thirty-four dates/1,296 matched asset-date labels per model qualified; identical eligible intersections were scored without imputation. No historical trading path was constructed.

| Model | Scored dates / observations | MSE | Bias | Rank IC / defined dates |
| --- | --- | --- | --- | --- |
| historical_mean | 34 / 1296 | 0.000214645 | -0.0009508 | -0.00898 / 34 |
| pooled_shrinkage | 34 / 1296 | 0.000213746 | -0.0009483 | -0.18000 / 4 |
| signal_reversal3 | 34 / 1296 | 0.000213459 | -0.0009659 | 0.01007 / 34 |

Shrinkage's mean IC is based on only4 dates;30 constant-forecast dates have undefined IC, not zero. Compare its baseline on those same4 dates (`paired_forecast_comparisons.csv`), not the baseline's34-date mean. Descriptive relative MSE reductions are0.419% for shrinkage and0.553% for reversal; this small, sparse development exercise is not significant alpha, independent validation or a model-promotion result. Fold, coverage, uncertainty and saved-prediction outputs are retained. Version1 pre-calendar-fix metrics remain superseded, not selected against for better results.

## Covariance research actually executed

No standalone existing A3.5B module was present. Small isolated wrappers reuse installed sklearn LedoitWolf and numerical libraries; no archived estimator was changed. Diagonal/sample/Ledoit-Wolf/EWMA(.94 fixed, not tuned) use the same40-name complete-case training rows and cutoff. All144 matrices passed symmetry/finite/PSD checks; condition/eigenvalue/ridge diagnostics and NPZ matrices are exported. The36 forecast dates used at least126 synchronous observations;24 dates had complete target innovations for matched risk scoring.

| Covariance | Scored dates | Mean QLIKE (lower better) | Mean squared-innovation / predicted variance |
| --- | --- | --- | --- |
| diagonal | 24 | -6.94876 | 4.5949 |
| ewma | 24 | -8.70926 | 0.6782 |
| ledoit_wolf | 24 | -8.70241 | 0.4101 |
| sample | 24 | -8.64702 | 0.3731 |

QLIKE uses the same fixed equal-weight basket and squared return innovation, not trading performance. Losses are conditional on complete, non-action-event observations; missing/event screening and small sample can bias risk calibration. The diagonal baseline underestimates correlated basket risk here; covariance-inclusive methods have average innovation/forecast ratios below1. Differences are descriptive only, not estimator promotion or unconditional market-risk calibration.

## Mathematical allocation demonstration

Final predeclared valid decision20-Dec-2023, information through19-Dec. Identical40-name inputs, daily-decimal expected returns and daily-squared-return covariance;90% equity/10% explicit cash for all methods, long-only/no leverage,10% maximum stock weight. Fixed equity budget avoids an all-cash minimum-variance triviality. Objective is mu'w minus gamma w'Cov w with gamma10 in inverse-return units; no annual/daily mixing. SciPy solves the convex quadratic with analytic gradients and explicit residual checks, no silent fallback/renormalization.

| Theoretical allocation | Cash | Largest stock | Effective holdings | Daily forecast volatility |
| --- | --- | --- | --- | --- |
| equal_weight | 10.0% | 2.250% | 40.00 | 0.4978% |
| minimum_variance | 10.0% | 9.391% | 16.94 | 0.3926% |
| regularized_mvo | 10.0% | 9.391% | 16.94 | 0.3926% |

All three daily ex-ante expected returns are approximately0.000821789 because shrinkage collapses to a common mean. MVO therefore nearly coincides with minimum variance; no extra alpha is demonstrated. A fixed1bp daily-mu perturbation moves MVO weights by **0.83576 L1**, a large instability warning, not executed turnover. Full targets, cash and solver residuals are exported. These are mathematical weights, not historical trades or validated investment recommendations. No cash-yield/fill/cost/CAGR/Sharpe/P&L calculation occurred. HMM remains inactive and prior negative findings stand.

Current results: `outputs/nse_a3_5_direct/v2/`; acquired originals and initial inspection: `outputs/nse_a3_5_direct/v1/` and `research_data/free_sources/v1/`. Label: PROVISIONAL_FREE_SOURCE_EXPLORATORY_RESEARCH_NOT_CERTIFIED_PERFORMANCE. No execution, portfolio P&L, HMM activation or independent return certification.
