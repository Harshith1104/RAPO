# Controlled Stage A provisional forecast results

PROVISIONAL_VENDOR_HISTORICAL_PREDICTIVE_RESEARCH_NOT_INDEPENDENTLY_VERIFIED. No independently certified returns, trading fills, allocations, portfolio performance or alpha claims.

Seven unchanged Stage A definitions, no added signals/configuration search. Training is rolling 252 sessions with 126 observations/completed labels; clipping ±.02 daily, ridge10 and 50/50 combination fixed. Historical/shrinkage definitions unchanged. Signal ranks use original compounded reversal3, lowvol63, volatility-adjusted momentum126 and residual reversal3 negative comparison. Market residual proxy is the existing StageA default equal-mean eligible-stock return, NOT the NIFTY index. No new VIX/HMM features.

For signal origin s, information is s, decision s+1 and scored daily return s+2. Training signal labels must complete by s. The vectorized implementation reproduces existing forecast() on synthetic fixtures for all seven models including missing observations; no new estimator invented for speed. Historical output dates are decisions in 2021/22/23 whose targets also finish within the same year. Rolling refits may use previously observed development-fold labels; no future labels or test-driven tuning.

| model | mse | mae | bias | rank_ic | direction_accuracy_DESCRIPTIVE | residual_1_96sigma_coverage_DESCRIPTIVE_UNCALIBRATED | common_assets |
| --- | --- | --- | --- | --- | --- | --- | --- |
| historical_mean | nan | nan | nan | nan | nan | nan | 0 |
| pooled_shrinkage | nan | nan | nan | nan | nan | nan | 0 |
| robust_combination | nan | nan | nan | nan | nan | nan | 0 |
| signal_lowvol63 | nan | nan | nan | nan | nan | nan | 0 |
| signal_residual_reversal3_NEGATIVE_CONTROL | nan | nan | nan | nan | nan | nan | 0 |
| signal_reversal3 | nan | nan | nan | nan | nan | nan | 0 |
| signal_volmom126 | nan | nan | nan | nan | nan | nan | 0 |

Chronological fold results:

| model | fold | mse | mae | bias | rank_ic |
| --- | --- | --- | --- | --- | --- |
| historical_mean | 2021 | nan | nan | nan | nan |
| historical_mean | 2022 | nan | nan | nan | nan |
| historical_mean | 2023 | nan | nan | nan | nan |
| pooled_shrinkage | 2021 | nan | nan | nan | nan |
| pooled_shrinkage | 2022 | nan | nan | nan | nan |
| pooled_shrinkage | 2023 | nan | nan | nan | nan |
| robust_combination | 2021 | nan | nan | nan | nan |
| robust_combination | 2022 | nan | nan | nan | nan |
| robust_combination | 2023 | nan | nan | nan | nan |
| signal_lowvol63 | 2021 | nan | nan | nan | nan |
| signal_lowvol63 | 2022 | nan | nan | nan | nan |
| signal_lowvol63 | 2023 | nan | nan | nan | nan |
| signal_residual_reversal3_NEGATIVE_CONTROL | 2021 | nan | nan | nan | nan |
| signal_residual_reversal3_NEGATIVE_CONTROL | 2022 | nan | nan | nan | nan |
| signal_residual_reversal3_NEGATIVE_CONTROL | 2023 | nan | nan | nan | nan |
| signal_reversal3 | 2021 | nan | nan | nan | nan |
| signal_reversal3 | 2022 | nan | nan | nan | nan |
| signal_reversal3 | 2023 | nan | nan | nan | nan |
| signal_volmom126 | 2021 | nan | nan | nan | nan |
| signal_volmom126 | 2022 | nan | nan | nan | nan |
| signal_volmom126 | 2023 | nan | nan | nan | nan |

All methods score identical asset/origin intersections, at least 15 common assets. Native predictions and missing/target/matched eligibility are retained rather than discarding unfavorable model-specific rows. Macro averaging gives each scored session equal weight, not more weight to sessions with more names. Native/common coverage:

| fold | model | native_predictions | common_scored_predictions |
| --- | --- | --- | --- |
| 2021 | historical_mean | 9880 | 0 |
| 2021 | pooled_shrinkage | 9880 | 0 |
| 2021 | signal_reversal3 | 9624 | 0 |
| 2021 | signal_lowvol63 | 9880 | 0 |
| 2021 | signal_volmom126 | 1131 | 0 |
| 2021 | signal_residual_reversal3_NEGATIVE_CONTROL | 9624 | 0 |
| 2021 | robust_combination | 9624 | 0 |
| 2022 | historical_mean | 9880 | 0 |
| 2022 | pooled_shrinkage | 9880 | 0 |
| 2022 | signal_reversal3 | 9620 | 0 |
| 2022 | signal_lowvol63 | 9880 | 0 |
| 2022 | signal_volmom126 | 180 | 0 |
| 2022 | signal_residual_reversal3_NEGATIVE_CONTROL | 9620 | 0 |
| 2022 | robust_combination | 9620 | 0 |
| 2023 | historical_mean | 9760 | 0 |
| 2023 | pooled_shrinkage | 9760 | 0 |
| 2023 | signal_reversal3 | 9484 | 0 |
| 2023 | signal_lowvol63 | 9760 | 0 |
| 2023 | signal_volmom126 | 5 | 0 |
| 2023 | signal_residual_reversal3_NEGATIVE_CONTROL | 9484 | 0 |
| 2023 | robust_combination | 9484 | 0 |

Outputs: PROVISIONAL_VENDOR_return_forecasts.parquet includes forecasts, targets, mean IID-SE/training residual sigma diagnostics, counts, information/decision/target dates, training boundaries, model/version/capability and matched-scoring flags; daily matched metrics, fold and pooled metrics are separate. Rank IC is cross-sectional Spearman, not an expected money return or realized portfolio return. Directional accuracy is a sign diagnostic, not a calibrated success probability. Residual ±1.96σ target coverage is explicitly descriptive/uncalibrated; mean-SE is not used as a predictive return interval.

Completed 21 model/fold records and 12 registered paired comparisons. No model is promoted or selected. Favorable IC alone cannot establish usable alpha, nor compensate for worse forecast errors. All weak/negative results remain in outputs.
