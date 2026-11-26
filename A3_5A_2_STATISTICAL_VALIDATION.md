# Chronological paired validation and limitations

PROVISIONAL_VENDOR_HISTORICAL_PREDICTIVE_RESEARCH_NOT_INDEPENDENTLY_VERIFIED. No independently certified returns, trading fills, allocations, portfolio performance or alpha claims.

Paired per-session common-universe losses; no strategy/portfolio returns. Primary test: challenger MSE minus historical_mean; negative favors challenger. Secondary: rank IC difference; positive favors challenger. Absolute and relative MSE changes, all fold signs, paired counts and uncertainty saved.

| model | metric | mean_difference_challenger_minus_baseline | relative_MSE_reduction | block_ci_low | block_ci_high | BH_q_12_tests | paired_n | improved_fold_count |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pooled_shrinkage | mse | -8.886549e-07 | 0.003104417 | -1.368148e-06 | -3.533608e-07 | 0.002337721 | 738 | 3 |
| pooled_shrinkage | rank_ic | 0.0009476463 | nan | -0.003245374 | 0.005227509 | 0.9886054 | 133 | 1 |
| signal_reversal3 | mse | 8.95782e-07 | -0.003126293 | 5.6897e-07 | 1.214676e-06 | 1.817566e-06 | 738 | 0 |
| signal_reversal3 | rank_ic | 7.524689e-05 | nan | -0.007291567 | 0.007585468 | 1 | 738 | 1 |
| signal_lowvol63 | mse | 3.795771e-07 | -0.00132601 | 1.066359e-07 | 6.564325e-07 | 0.0198326 | 738 | 0 |
| signal_lowvol63 | rank_ic | 0.001195736 | nan | -0.004039438 | 0.006475322 | 0.9886054 | 738 | 2 |
| signal_volmom126 | mse | nan | nan | nan | nan | nan | 0 | 0 |
| signal_volmom126 | rank_ic | nan | nan | nan | nan | nan | 0 | 0 |
| signal_residual_reversal3_NEGATIVE_CONTROL | mse | 9.143785e-07 | -0.003191195 | 5.215224e-07 | 1.291338e-06 | 3.794996e-05 | 738 | 0 |
| signal_residual_reversal3_NEGATIVE_CONTROL | rank_ic | -0.003684515 | nan | -0.01139077 | 0.004332748 | 0.7171037 | 738 | 1 |
| robust_combination | mse | -3.483633e-07 | 0.001215793 | -6.031786e-07 | -6.551555e-08 | 0.02449516 | 738 | 3 |
| robust_combination | rank_ic | -7.781557e-05 | nan | -0.007531133 | 0.007354148 | 1 | 738 | 1 |

Ten-session year-stratified circular bootstrap, 1,999 fixed-seed replicates; HAC(10) two-sided paired-loss/IC p-values, global BH correction across all 12 comparisons. Blocks and inference strata use DECISION fold-year, not information date, so first origins crossing year-end cannot be misassigned to prior-year blocks. Absolute QLIKE/HMM machinery is not used; only its existing generic paired block/HAC helper is reused, with generic challenger naming.

These are development-period, retrospective vendor-conditional inference approximations, not an independent confirmation dataset. Only three chronological folds, correlated assets, short horizon/serial dependence, fixed survivor universe and unverified historical revisions limit inference. Block/HAC intervals need not agree; no result is promoted by picking the favorable method. No extra threshold, hyperparameter, uncertainty-band or portfolio search.

Fairness/missingness controls: same eligible 40-stock universe, clocks, lag/target and screened labels; v2 compares each model and its baseline only on identical paired rows. v1 all-family empty scores are retained, not presented as evidence. Comparisons with fewer than 30 matched sessions are NOT_ESTIMABLE, not null-effect evidence; no divide-by-zero inference is used in v2. Missing p-values reserve their family slot as 1 for conservative BH calculation, then remain unreported/NaN as scientific p/q evidence. No variant is dropped from the 12-test registry. Missing-data sensitivity is descriptive native/common coverage, not optimized imputation. Source exclusions are not random; results apply to each retained pair set and cannot be freely ranked across different paired coverage.
