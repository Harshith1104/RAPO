# Downside calibration and imbalance

Stage 2 / stage2-risk-v1. Predictive research only; no trades, investment P&L, portfolio, or alpha claim.

| model | target | n | events | prevalence | predicted_events | true_positive | false_positive | false_negative | precision | recall | log_score |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| historical | event_1 | 738 | 80 | 0.108401 | 0 | 0 | 0 | 80 | undefined | 0 | 0.345445 |
| rolling21 | event_1 | 738 | 80 | 0.108401 | 0 | 0 | 0 | 80 | undefined | 0 | 0.334757 |
| ewma94 | event_1 | 738 | 80 | 0.108401 | 0 | 0 | 0 | 80 | undefined | 0 | 0.3353 |
| vix_calibrated | event_1 | 738 | 80 | 0.108401 | 0 | 0 | 0 | 80 | undefined | 0 | 0.33391 |
| event_logistic | event_1 | 738 | 80 | 0.108401 | 0 | 0 | 0 | 80 | undefined | 0 | 0.329927 |
| H1 | event_1 | 738 | 80 | 0.108401 | 0 | 0 | 0 | 80 | undefined | 0 | 0.326295 |
| H2 | event_1 | 738 | 80 | 0.108401 | 0 | 0 | 0 | 80 | undefined | 0 | 0.331371 |
| historical | event_5 | 726 | 87 | 0.119835 | 0 | 0 | 0 | 87 | undefined | 0 | 0.368166 |
| rolling21 | event_5 | 726 | 87 | 0.119835 | 0 | 0 | 0 | 87 | undefined | 0 | 0.361343 |
| ewma94 | event_5 | 726 | 87 | 0.119835 | 0 | 0 | 0 | 87 | undefined | 0 | 0.362843 |
| vix_calibrated | event_5 | 726 | 87 | 0.119835 | 0 | 0 | 0 | 87 | undefined | 0 | 0.364318 |
| event_logistic | event_5 | 726 | 87 | 0.119835 | 0 | 0 | 0 | 87 | undefined | 0 | 0.360929 |
| H1 | event_5 | 726 | 87 | 0.119835 | 0 | 0 | 0 | 87 | undefined | 0 | 0.362095 |
| H2 | event_5 | 726 | 87 | 0.119835 | 0 | 0 | 0 | 87 | undefined | 0 | 0.358324 |

Decision threshold .5 was fixed; undefined precision means zero predicted positives, not successful detection. Counts/prevalence must accompany accuracy claims. Five-session event counts overlap and are not independent crises.

| model | target | mean_probability | prevalence | prevalence_block_ci_low | prevalence_block_ci_high | ECE_fixed_10_bins_DESCRIPTIVE |
| --- | --- | --- | --- | --- | --- | --- |
| historical | event_1 | 0.0998729 | 0.108401 | 0.0839431 | 0.134146 | 0.0414197 |
| rolling21 | event_1 | 0.0931291 | 0.108401 | 0.0839431 | 0.134146 | 0.015272 |
| ewma94 | event_1 | 0.0915853 | 0.108401 | 0.0839431 | 0.134146 | 0.0168158 |
| vix_calibrated | event_1 | 0.0887309 | 0.108401 | 0.0839431 | 0.134146 | 0.0202402 |
| event_logistic | event_1 | 0.0913994 | 0.108401 | 0.0839431 | 0.134146 | 0.0253336 |
| H1 | event_1 | 0.100621 | 0.108401 | 0.0839431 | 0.134146 | 0.00958701 |
| H2 | event_1 | 0.0920527 | 0.108401 | 0.0839431 | 0.134146 | 0.0180181 |
| historical | event_5 | 0.122069 | 0.119835 | 0.0798898 | 0.162534 | 0.00223416 |
| rolling21 | event_5 | 0.118031 | 0.119835 | 0.0798898 | 0.162534 | 0.0129193 |
| ewma94 | event_5 | 0.117405 | 0.119835 | 0.0798898 | 0.162534 | 0.00243011 |
| vix_calibrated | event_5 | 0.117183 | 0.119835 | 0.0798898 | 0.162534 | 0.00921245 |
| event_logistic | event_5 | 0.116022 | 0.119835 | 0.0798898 | 0.162534 | 0.0275414 |
| H1 | event_5 | 0.120439 | 0.119835 | 0.0798898 | 0.162534 | 0.00736119 |
| H2 | event_5 | 0.117899 | 0.119835 | 0.0798898 | 0.162534 | 0.013934 |

![Fixed-bin reliability curves](outputs/nse_a3_4_stage2/v1/event_reliability_curves.png)

Fixed decile reliability curves aggregate only matched OOS origins. Empty bins are omitted; bin n/events are in pooled and fold CSVs. Wilson bin intervals are explicitly DESCRIPTIVE IID and unsuitable as dependence-robust significance claims; pooled prevalence intervals instead use session blocks. ECE is bin-dependent descriptive diagnostics, not a selection metric. Inspect entropy/refit/stress partitions alongside Brier; apparent low-entropy confidence is not evidence of calibrated probabilities. No post-test recalibration is applied.
