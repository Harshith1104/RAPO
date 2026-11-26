# A3.5C — forecast uncertainty

The saved historical-mean SE median ranges0.00078519–0.00164905 per day (about7.85–16.49bp). A1bp mean perturbation is only6.1–12.7% of one such SE. Between24 and40 of40 means lie within1.96 SE of zero across the six cases. These are IID-style training diagnostics, NOT calibrated95% bounds or probabilities of investment success. Dependence, retrospective data revisions, screened events and survivorship can make them optimistic.

Expected-return shrinkage uses the fixed training-only cross-sectional expression pooled_mean+0.1*(individual_mean-pooled_mean). The uncertainty-aware objective additionally subtracts1.96*SE per unit stock weight, allowing extra cash; it is a conservative box-style penalty, not Bayesian posterior certification. A10% SE perturbation changes F's allocation economically; A-E do not use this uncertainty penalty and should not respond to SE alone.

Uncertainty MVO's minimum equity is15.47%, versus55.55% for shrinkage MVO and60.65% for regularized MVO. Lower exposure can be a legitimate response to weak inputs, but it must not be mislabeled superior full-risk-sleeve stability. Gate D explicitly withholds credit for low-noise, low-exposure cash outcomes when matching a risk-only90% sleeve. It also checks exposure-normalized risk and diversification. F therefore does not win simply because it suppresses exposure.

No new predictive forecast families or signal-calibration fits were performed. Primary means/SEs were saved forecasts; alternative-window and screening diagnostics necessarily recompute historical moments, which is not new alpha-model selection. Corporate-action-source completeness and exact publication time remain unresolved. The present findings support conservative input uncertainty, not an alpha or realized-profit claim.

All outputs: EXPLORATORY_ANALYTICAL_ALLOCATIONS_NOT_EXECUTED_TRADES. Current allocation results: `outputs/nse_a3_5c/v2/`; observation reconciliation: `outputs/nse_a3_5c/v1/reconciliation_v2/`. No executed trades, historical portfolio P&L, HMM activation or certification upgrades.
