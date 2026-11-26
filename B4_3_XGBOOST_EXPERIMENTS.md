# B4.3 — measured stock-ranking results

104,250 saved model/stock predictions =20,850 distinct stock decisions ×5 controls across676 predicted dates. **544 dates** support matched label scoring; invalid future intervals remain absent rather than silently changing the forecast universe. All are2017–2023 development-derived forecasts, with outer evaluation2021–2023.

| Rank model | Mean IC | Median IC | Positive IC dates | Non-overlap mean IC (26dates) |
|---|---:|---:|---:|---:|
| Momentum20 | −.064709 | −.045821 | 40.63% | −.033231 |
| Reversal5 | .009273 | .006016 | 50.74% | −.000137 |
| Vol-adjusted momentum | −.077254 | −.089702 | 35.48% | −.063369 |
| Ridge | **.049566** | .067859 | 59.38% | **.027359** |
| XGBRegressor | .015749 | .021365 | 54.60% | .010377 |

| Year | XGB IC | Ridge IC | Momentum IC |
|---|---:|---:|---:|
| 2021 | −.050045 | −.005213 | −.064404 |
| 2022 | .019872 | .023132 | −.034219 |
| 2023 | .086859 | .140760 | −.097713 |

XGBoost beats the negative momentum control on average, but **underperforms Ridge in every fold**. Its absolute IC is not consistently positive. Its95%40-date-block interval is[−.039544,.073103]. No predictive promotion. No feature/horizon search was added to rescue the result.

XGB daily Top10 retention is.80207 versus Ridge.81719; mean Jaccard.68422 versus.70496. These are selection-stability diagnostics, not holding turnover. Vol60 is among the strongest split-gain features in all years, but importance-rank correlations across folds are only.643–.789; gain is not causal importance. [Feature stability](outputs/b4_3/v2/feature_stability.json).

On52 shared dates with complete top10 **and** bottom10 labels for all controls, XGB's unexecuted20-session top-minus-bottom label spread is−.002061, Ridge−.000422, momentum+.006752. This small outcome-complete subset is selected by future evidence availability and is **not** a portfolio-return estimator. On the full matched ranking sample the IC comparison is the primary result. No share positions, financial compounding, CAGR or Sharpe are inferred.

[Predictions](outputs/b4_3/v2/predictions.parquet), [date metrics](outputs/b4_3/v2/rank_ic.csv), [folds](outputs/b4_3/v2/fold_metrics.csv), [training trials](outputs/b4_3/v2/trials.csv), [model files](outputs/b4_3/v2/selected_parameters.json). Plausible weaknesses include reduced/missing paper inputs, survivor/vintage limitations, modest sample length, nonstationary signals and estimation noise; this experiment does not identify a unique cause or disprove XGBoost generally.
