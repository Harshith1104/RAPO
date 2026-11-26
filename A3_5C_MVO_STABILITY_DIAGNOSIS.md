# A3.5C — stability diagnosis and input audit

The original final-date pooled-mean perturbation is reproduced:1bp alternating mean changes produce0.835756 stock-weight L1 movement, while exact repeats produce0. No annual/daily or forecast-horizon mismatch was found. Most original shrinkage means were equal, making the mean term constant at fixed90% exposure; a perturbation introduces new cross-sectional economic preferences, and the unregularized inverse-curvature response pushes weights to different active caps. This is input sensitivity, not proof the old solver randomly fails.

Across the six fixed cases, Ledoit-Wolf condition numbers range35.52–103.64, with minimum eigenvalues0.00004410–0.00012490 daily-return-squared. They are not singular. The absolute scale of2*gamma*Sigma matters, not condition number alone. Mean SEs and weakly differentiated expected returns are major drivers. Hard caps limit positions but do not prevent large reallocations between capped/zero positions. Fixed90% equity in the old interface is an explicit old demonstration control, not a general cash policy.

New extension: retain the existing covariance checks/estimators and minimum-variance constructor; add one constrained convex path for L2 anchoring, exact L1 stock-and-cash turnover and uncertainty penalties. Existing modules/results were not edited. The first SQP pass, using arbitrary1e4 scaling, had17 line-search failures, including5 base cases; no target was emitted for them. Preserved v1 records include these failures. V2 normalizes the mathematically identical objective by inverse maximum Hessian eigenvalue. No model coefficient, minimum sample, perturbation or gate threshold was changed. All504 primary allocations (36 base+468 sensitivity) then completed with zero failures. This addresses a NEW wrapper's conditioning issue separately from the original economic instability.

## Data reconciliation

Actual current input:40 securities,1,733 calendar slots,67,336 admitted observations,2-Jan-2017–29-Dec-2023. Prior adjusted-vendor panel:68,099 observations. Shared admitted slots67,175; vendor-only924; new-source-only161; neither1,060. Thus924-161=763 fewer observations, not763 demonstrated vendor price errors. The sources use different analytical price/adjustment conventions and masks.

| Membership | Other source's exclusion flags | Count |
| --- | --- | --- |
| OLD_ONLY | following_rejected_interval | 364 |
| OLD_ONLY | extreme_or_nonfinite_return;following_rejected_interval | 320 |
| OLD_ONLY | missing_source;invalid_bar;invalid_volume;invalid_identity;extreme_or_nonfinite_return | 240 |
| NEW_ONLY | missing_observation;invalid_return | 80 |
| NEW_ONLY | invalid_return | 79 |
| NEW_ONLY | corporate_action;unverified_factor_transition | 1 |
| NEW_ONLY | event_or_transition_following_session | 1 |

Per-date/security/source-hash values and both exclusion reasons are in the reconciliation Parquet, membership CSV and date/security summaries. All69,320 stock-date slots are retained; no missing return is filled. The initial reason-string audit had a nullable-boolean detection bug; corrected additive `reconciliation_v2` retains the actual old flags, with unchanged counts. The preliminary audit is explicitly superseded.

EQ/ISIN transition and action/gap screens remain those of the immutable direct-v2 input. Security eligibility uses available training history, not future target availability. Saved means and covariances share the prior-session information cutoff, one-session horizon and daily decimal/daily-squared units. Every current data/source hash was checked. Source permission is the existing publisher-based private educational exploratory scope; redistribution/commercial or independent exchange authority is not upgraded.

Gate A is CONDITIONAL for the existing lagged exploratory convention. Actual historical publication and revision vintages remain unverified; retrospective action metadata and fixed-survivor selection remain limitations. Therefore a strict independently point-in-time-certified Gate A does NOT pass. No2024–2025 data, new market acquisition or holdout validation was used.

All outputs: EXPLORATORY_ANALYTICAL_ALLOCATIONS_NOT_EXECUTED_TRADES. Current allocation results: `outputs/nse_a3_5c/v2/`; observation reconciliation: `outputs/nse_a3_5c/v1/reconciliation_v2/`. No executed trades, historical portfolio P&L, HMM activation or certification upgrades.
