# Chronological paired validation and limitations

PROVISIONAL_VENDOR_HISTORICAL_PREDICTIVE_RESEARCH_NOT_INDEPENDENTLY_VERIFIED. No independently certified returns, trading fills, allocations, portfolio performance or alpha claims.

Paired per-session common-universe losses; no strategy/portfolio returns. Primary test: challenger MSE minus historical_mean; negative favors challenger. Secondary: rank IC difference; positive favors challenger. Absolute and relative MSE changes, all fold signs, paired counts and uncertainty saved.

| model | metric | mean_difference_challenger_minus_baseline | relative_MSE_reduction | block_ci_low | block_ci_high | BH_q_12_tests | improved_fold_count |
| --- | --- | --- | --- | --- | --- | --- | --- |
| pooled_shrinkage | mse | nan | nan | nan | nan | 1 | 0 |
| pooled_shrinkage | rank_ic | nan | nan | nan | nan | 1 | 0 |
| signal_reversal3 | mse | nan | nan | nan | nan | 1 | 0 |
| signal_reversal3 | rank_ic | nan | nan | nan | nan | 1 | 0 |
| signal_lowvol63 | mse | nan | nan | nan | nan | 1 | 0 |
| signal_lowvol63 | rank_ic | nan | nan | nan | nan | 1 | 0 |
| signal_volmom126 | mse | nan | nan | nan | nan | 1 | 0 |
| signal_volmom126 | rank_ic | nan | nan | nan | nan | 1 | 0 |
| signal_residual_reversal3_NEGATIVE_CONTROL | mse | nan | nan | nan | nan | 1 | 0 |
| signal_residual_reversal3_NEGATIVE_CONTROL | rank_ic | nan | nan | nan | nan | 1 | 0 |
| robust_combination | mse | nan | nan | nan | nan | 1 | 0 |
| robust_combination | rank_ic | nan | nan | nan | nan | 1 | 0 |

Ten-session year-stratified circular bootstrap, 1,999 fixed-seed replicates; HAC(10) two-sided paired-loss/IC p-values, global BH correction across all 12 comparisons. Blocks and inference strata use DECISION fold-year, not information date, so first origins crossing year-end cannot be misassigned to prior-year blocks. Absolute QLIKE/HMM machinery is not used; only its existing generic paired block/HAC helper is reused, with generic challenger naming.

These are development-period, retrospective vendor-conditional inference approximations, not an independent confirmation dataset. Only three chronological folds, correlated assets, short horizon/serial dependence, fixed survivor universe and unverified historical revisions limit inference. Block/HAC intervals need not agree; no result is promoted by picking the favorable method. No extra threshold, hyperparameter, uncertainty-band or portfolio search.

Fairness/missingness controls are fixed before forecasting: same eligible 40-stock universe, same session clocks, same lag/target, same screened targets, same matched rows. Missing-data sensitivity is descriptive native/common coverage, not an optimized alternate imputation run. Source exclusions are not random; estimates apply only to the retained set. Known action/transition dates omitted from labels/features cannot support full-market forecasting claims.
