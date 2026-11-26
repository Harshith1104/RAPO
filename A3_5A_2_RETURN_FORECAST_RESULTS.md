# Controlled Stage A provisional forecast results

PROVISIONAL_VENDOR_HISTORICAL_PREDICTIVE_RESEARCH_NOT_INDEPENDENTLY_VERIFIED. No independently certified returns, trading fills, allocations, portfolio performance or alpha claims.

Seven unchanged Stage A definitions, no added signals/configuration search. Training is rolling 252 sessions with 126 observations/completed labels; clipping ±.02 daily, ridge10 and 50/50 combination fixed. Historical/shrinkage definitions unchanged. Signal ranks use original compounded reversal3, lowvol63, volatility-adjusted momentum126 and residual reversal3 negative comparison. Market residual proxy is the existing StageA default equal-mean eligible-stock return, NOT the NIFTY index. No new VIX/HMM features.

For signal origin s, information is s, decision s+1 and scored daily return s+2. Training signal labels must complete by s. The vectorized implementation reproduces existing forecast() on synthetic fixtures for all seven models including missing observations; no new estimator invented for speed. Historical output dates are decisions in 2021/22/23 whose targets also finish within the same year. Rolling refits may use previously observed development-fold labels; no future labels or test-driven tuning.

| model | mse | mae | bias | rank_ic | direction_accuracy_DESCRIPTIVE | residual_1_96sigma_coverage_DESCRIPTIVE_UNCALIBRATED | common_assets |
| --- | --- | --- | --- | --- | --- | --- | --- |
| historical_mean | 0.000286255 | 0.01201028 | 0.0001560164 | -0.001116703 | 0.5059693 | 0.9579326 | 39.46341 |
| pooled_shrinkage | 0.0002853663 | 0.01199087 | 0.0001493238 | 0.005175583 | 0.5185619 | 0.9578632 | 39.46341 |
| robust_combination | 0.0002861833 | 0.01201002 | 0.0001640826 | -0.0003564405 | 0.5130084 | 0.9570904 | 38.39024 |
| signal_lowvol63 | 0.0002866346 | 0.01201843 | 0.0001483752 | 7.903287e-05 | 0.5060226 | 0.9572196 | 39.46341 |
| signal_residual_reversal3_NEGATIVE_CONTROL | 0.0002874461 | 0.01204425 | 0.000171327 | -0.00396314 | 0.5049515 | 0.9566155 | 38.39024 |
| signal_reversal3 | 0.0002874275 | 0.01204229 | 0.0001701604 | -0.000203378 | 0.5083052 | 0.9566459 | 38.39024 |
| signal_volmom126 | nan | nan | nan | nan | nan | nan | 0 |

Chronological fold results:

| model | fold | mse | mae | bias | rank_ic |
| --- | --- | --- | --- | --- | --- |
| historical_mean | 2021 | 0.0003494483 | 0.01340366 | 0.0007005701 | 0.01295617 |
| historical_mean | 2022 | 0.0003274107 | 0.01317525 | 0.0003049764 | -0.02150982 |
| historical_mean | 2023 | 0.000180623 | 0.009420495 | -0.000546024 | 0.005281243 |
| pooled_shrinkage | 2021 | 0.000348366 | 0.0133905 | 0.0006789539 | 0.005175583 |
| pooled_shrinkage | 2022 | 0.0003262835 | 0.01314396 | 0.0003048293 | nan |
| pooled_shrinkage | 2023 | 0.0001801719 | 0.009406753 | -0.0005442355 | nan |
| robust_combination | 2021 | 0.0003497362 | 0.0134172 | 0.0007157081 | 0.008048084 |
| robust_combination | 2022 | 0.0003276539 | 0.01316716 | 0.0003123149 | -0.02479917 |
| robust_combination | 2023 | 0.0001798685 | 0.00941416 | -0.0005443801 | 0.01587895 |
| signal_lowvol63 | 2021 | 0.000349987 | 0.01341122 | 0.0006539243 | 0.01236722 |
| signal_lowvol63 | 2022 | 0.0003277324 | 0.01318476 | 0.0002967777 | -0.02014526 |
| signal_lowvol63 | 2023 | 0.0001809001 | 0.00942783 | -0.0005136167 | 0.008112715 |
| signal_residual_reversal3_NEGATIVE_CONTROL | 2021 | 0.0003512614 | 0.01345597 | 0.0007395484 | 0.01350066 |
| signal_residual_reversal3_NEGATIVE_CONTROL | 2022 | 0.0003291263 | 0.01320593 | 0.0003289581 | -0.03529085 |
| signal_residual_reversal3_NEGATIVE_CONTROL | 2023 | 0.0001806534 | 0.009439231 | -0.0005634499 | 0.01007123 |
| signal_reversal3 | 2021 | 0.0003513501 | 0.01345466 | 0.0007510662 | 0.008505413 |
| signal_reversal3 | 2022 | 0.0003290833 | 0.01320468 | 0.0003131243 | -0.02479917 |
| signal_reversal3 | 2023 | 0.0001805509 | 0.009435881 | -0.0005626093 | 0.01587895 |
| signal_volmom126 | 2021 | nan | nan | nan | nan |
| signal_volmom126 | 2022 | nan | nan | nan | nan |
| signal_volmom126 | 2023 | nan | nan | nan | nan |

Scoring correction v2 uses each challenger and historical_mean on IDENTICAL paired asset/origin intersections, at least 15 common assets. It does NOT compare unmatched pooled metrics across models as a ranking. The initial all-seven-family intersection was empty because strict action screening makes volmom126 sparsely available; original empty-score files, original report snapshots and forecasts are preserved. v2 was frozen before any nonempty comparison score was inspected, uses only saved forecasts and adds no refits, imputation, threshold relaxation or dropped variant. Non-estimable volmom comparisons remain registered. Native predictions retained. Macro averaging gives each scored session equal weight, not more weight to sessions with more names. Native/pairwise common coverage:

| fold | model | native_predictions | common_scored_predictions |
| --- | --- | --- | --- |
| 2021 | historical_mean | 9880 | 9752 |
| 2021 | pooled_shrinkage | 9880 | 9752 |
| 2021 | signal_reversal3 | 9624 | 9496 |
| 2021 | signal_lowvol63 | 9880 | 9752 |
| 2021 | signal_volmom126 | 1131 | 0 |
| 2021 | signal_residual_reversal3_NEGATIVE_CONTROL | 9624 | 9496 |
| 2021 | robust_combination | 9624 | 9496 |
| 2022 | historical_mean | 9880 | 9750 |
| 2022 | pooled_shrinkage | 9880 | 9750 |
| 2022 | signal_reversal3 | 9620 | 9490 |
| 2022 | signal_lowvol63 | 9880 | 9750 |
| 2022 | signal_volmom126 | 180 | 0 |
| 2022 | signal_residual_reversal3_NEGATIVE_CONTROL | 9620 | 9490 |
| 2022 | robust_combination | 9620 | 9490 |
| 2023 | historical_mean | 9760 | 9622 |
| 2023 | pooled_shrinkage | 9760 | 9622 |
| 2023 | signal_reversal3 | 9484 | 9346 |
| 2023 | signal_lowvol63 | 9760 | 9622 |
| 2023 | signal_volmom126 | 5 | 0 |
| 2023 | signal_residual_reversal3_NEGATIVE_CONTROL | 9484 | 9346 |
| 2023 | robust_combination | 9484 | 9346 |

Outputs: PROVISIONAL_VENDOR_return_forecasts.parquet includes unchanged forecasts, targets, mean IID-SE/training residual sigma diagnostics, counts, information/decision/target dates, training boundaries and model/version/capability. Its original matched flag describes v1's empty all-family intersection. Corrected per-pair eligibility is in scoring_v2/pair_scoring_membership.parquet, with new daily/fold/pooled metrics and registry there. Rank IC is cross-sectional Spearman, not an expected money return or realized portfolio return. Constant/tied forecasts with zero rank variation have undefined IC, NOT a zero score; pooled IC and paired IC condition on defined sessions. This missingness limits direct IC comparisons even though each paired MSE uses common asset/origins. Defined-session counts:

| model | defined_rank_IC_sessions | forecast_sessions |
| --- | --- | --- |
| historical_mean | 738 | 738 |
| pooled_shrinkage | 133 | 738 |
| robust_combination | 738 | 738 |
| signal_lowvol63 | 738 | 738 |
| signal_residual_reversal3_NEGATIVE_CONTROL | 738 | 738 |
| signal_reversal3 | 738 | 738 |
| signal_volmom126 | 0 | 738 |

Directional accuracy is a sign diagnostic, not a calibrated success probability. Residual ±1.96σ target coverage is explicitly descriptive/uncalibrated; mean-SE is not used as a predictive return interval.

Completed 21 model/fold records and 12 registered paired comparisons. No model is promoted or selected. Favorable IC alone cannot establish usable alpha, nor compensate for worse forecast errors. All weak/negative results remain in outputs.
