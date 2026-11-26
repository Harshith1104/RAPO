# Paired risk forecast inference

Stage 2 / stage2-risk-v1. Predictive research only; no trades, investment P&L, portfolio, or alpha claim.

Negative difference favors HMM. Full paired rows, fold differences, absolute/relative reductions, paired sample counts and all adjusted p-values are retained, including failed hypotheses.

| hmm | baseline | target | mean_difference_HMM_minus_baseline | relative_loss_reduction | block_ci_low | block_ci_high | bh_q_36_tests | improved_fold_count | passes_pair |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| H1 | historical | variance_1 | -0.146458 | 0.0914012 | -0.228912 | -0.0651731 | 0.0438829 | 2 | True |
| H1 | rolling21 | variance_1 | 0.0639643 | -0.0459532 | -0.0186468 | 0.134943 | 0.305378 | 1 | False |
| H1 | ewma94 | variance_1 | 0.0809259 | -0.058856 | 0.0124797 | 0.14352 | 0.10695 | 0 | False |
| H1 | vix_calibrated | variance_1 | -0.0346797 | 0.0232658 | -0.0886863 | 0.0165798 | 0.44337 | 2 | False |
| H1 | historical | variance_5 | -0.13884 | 0.256054 | -0.215651 | -0.0627355 | 0.0438829 | 2 | True |
| H1 | rolling21 | variance_5 | 0.0600174 | -0.174788 | -0.0328101 | 0.136945 | 0.396434 | 0 | False |
| H1 | ewma94 | variance_5 | 0.0750212 | -0.228466 | 0.00488742 | 0.139226 | 0.143608 | 0 | False |
| H1 | vix_calibrated | variance_5 | 0.0117966 | -0.0301245 | -0.0335479 | 0.0577754 | 0.772136 | 1 | False |
| H1 | historical | event_1 | -0.00358915 | 0.0369758 | -0.00617944 | -0.000966567 | 0.0485349 | 3 | True |
| H1 | rolling21 | event_1 | -0.00173092 | 0.0181801 | -0.00360379 | 2.03688e-05 | 0.228199 | 3 | False |
| H1 | ewma94 | event_1 | -0.00182848 | 0.0191852 | -0.00366407 | -8.3564e-05 | 0.188494 | 2 | False |
| H1 | vix_calibrated | event_1 | -0.00155462 | 0.0163587 | -0.00349818 | 0.000217632 | 0.295688 | 3 | False |
| H1 | event_logistic | event_1 | -0.000895193 | 0.00948564 | -0.00267773 | 0.000785252 | 0.461513 | 3 | False |
| H1 | historical | event_5 | -0.00125499 | 0.011861 | -0.00318499 | 0.000733287 | 0.426974 | 2 | False |
| H1 | rolling21 | event_5 | 0.000149433 | -0.0014313 | -0.000790329 | 0.00110211 | 0.827606 | 1 | False |
| H1 | ewma94 | event_5 | -0.000152144 | 0.00145306 | -0.00107982 | 0.000791102 | 0.827606 | 2 | False |
| H1 | vix_calibrated | event_5 | -0.000475133 | 0.00452384 | -0.00152326 | 0.000590179 | 0.550808 | 2 | False |
| H1 | event_logistic | event_5 | 0.00019616 | -0.00187969 | -0.00156873 | 0.00192136 | 0.827606 | 1 | False |
| H2 | historical | variance_1 | -0.201317 | 0.125638 | -0.274927 | -0.126304 | 0.000182042 | 3 | True |
| H2 | rolling21 | variance_1 | 0.00910511 | -0.00654129 | -0.0399226 | 0.0609253 | 0.827606 | 1 | False |
| H2 | ewma94 | variance_1 | 0.0260667 | -0.0189579 | -0.0182102 | 0.0707343 | 0.44337 | 1 | False |
| H2 | vix_calibrated | variance_1 | -0.0895388 | 0.0600695 | -0.1667 | -0.000785438 | 0.143608 | 3 | False |
| H2 | historical | variance_5 | -0.191324 | 0.352846 | -0.257311 | -0.123227 | 0.000182042 | 3 | True |
| H2 | rolling21 | variance_5 | 0.00753393 | -0.021941 | -0.0477517 | 0.0594789 | 0.827606 | 1 | False |
| H2 | ewma94 | variance_5 | 0.0225377 | -0.0686354 | -0.0201952 | 0.0643069 | 0.461513 | 0 | False |
| H2 | vix_calibrated | variance_5 | -0.0406869 | 0.103901 | -0.0948438 | 0.0207737 | 0.41297 | 2 | False |
| H2 | historical | event_1 | -0.00252374 | 0.0259998 | -0.00470007 | -0.000352589 | 0.10695 | 3 | False |
| H2 | rolling21 | event_1 | -0.000665511 | 0.00698999 | -0.00192497 | 0.000594467 | 0.461513 | 2 | False |
| H2 | ewma94 | event_1 | -0.000763076 | 0.00800652 | -0.00201864 | 0.000518171 | 0.44337 | 2 | False |
| H2 | vix_calibrated | event_1 | -0.000489212 | 0.00514781 | -0.00171133 | 0.00074595 | 0.578153 | 1 | False |
| H2 | event_logistic | event_1 | 0.000170214 | -0.00180362 | -0.00121978 | 0.00150029 | 0.827606 | 2 | False |
| H2 | historical | event_5 | -0.00200919 | 0.0189889 | -0.00477272 | 0.000811377 | 0.396434 | 3 | False |
| H2 | rolling21 | event_5 | -0.000604761 | 0.0057925 | -0.00225283 | 0.00105368 | 0.61604 | 2 | False |
| H2 | ewma94 | event_5 | -0.000906338 | 0.00865605 | -0.00271843 | 0.000832239 | 0.461513 | 3 | False |
| H2 | vix_calibrated | event_5 | -0.00122933 | 0.0117047 | -0.00306345 | 0.000614671 | 0.41297 | 3 | False |
| H2 | event_logistic | event_5 | -0.000558035 | 0.00534734 | -0.00269834 | 0.00157814 | 0.763998 | 2 | False |

Intervals: year-stratified circular ten-session blocks, preserving missing-date eligibility; 1,999 fixed-seed replicates. HAC(10) paired-loss standard errors provide two-sided p-values, BH-adjusted jointly across exactly 36 tests. Fold/year boundaries are not bridged. Block length is not tuned; only three development years, rare events and 2020's absence from evaluation limit power and stress generalization. The bootstrap and HAC approximations need not agree in small samples; gate requires both.

QLIKE constants can be negative, so relative variance improvements use baseline nonnegative QLIKE deviance on strictly positive targets, whereas absolute differences use zero-target-safe primary QLIKE on all matched targets. Paired sample membership and native prediction coverage are in matched_forecast_eligibility.json. No cherry-picked threshold, fold, seed, or metric is promoted.
