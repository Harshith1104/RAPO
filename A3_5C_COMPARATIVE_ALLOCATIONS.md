# A3.5C — comparative hypothetical allocations

| Method (20-Dec-2023) | Cash | Effective holdings | Ex-ante daily volatility |
| --- | --- | --- | --- |
| equal_weight | 10.00% | 40.00 | 0.4978% |
| inverse_volatility | 10.00% | 38.98 | 0.4736% |
| minimum_variance | 10.00% | 16.94 | 0.3926% |
| regularized_mvo | 10.00% | 18.10 | 0.4099% |
| shrinkage_mvo | 10.00% | 17.14 | 0.3929% |
| uncertainty_mvo | 48.05% | 11.64 | 0.2320% |

All dates and eligible universes match. `target_weights.csv`, `concentration_metrics.csv`, `solver_diagnostics.csv` and `selected_baseline_weights.csv` contain full targets/cash, exposure, HHI/effective holdings, expected return, variance and hypothetical stock-and-cash turnover. These are target diagnostics, not executed transactions; no price drift or live-account holdings were assumed.

Core tests: alternating±1bp means, a seeded centered1bp direction, SE+10%, and deterministic PSD covariance scaling. Separate assumption tests: sample/EWMA covariance,378 vs252 training slots, one excluded security, gamma5/20, stricter screening, solver tolerance and exact repeat. Matrices, means and constraints were not tuned against observed market outcomes.

Minimum variance is insensitive to mean/SE changes by design, not proof its mean forecast is good. Its5% covariance-scale perturbation can move stock weights by0.1913 L1 (largest single-stock change2.4768 percentage points). Switching to EWMA produces up to1.3463 L1 and changing the window up to0.6560. These are large assumption sensitivities, NOT floating-point randomness. The selected baseline is defensible only for the fixed declared shrinkage-covariance risk model; it is not universally stable across covariance assumptions.

An additional action-specific diagnostic extends the event blackout by one session. It produced18 constructor comparisons; the other18 were correctly ineligible below126 synchronized rows (e.g.121 in the first case). Minimum-variance stock L1 can change by0.2557 under this screening assumption. The predeclared1%-return screening leaves fewer than126 synchronized rows in all six cases and is reported as unestimable; the sample requirement was never relaxed. Neither diagnostic silently replaces the underlying panel.

Active bound changes and missing-security mandatory liquidation are exported with sensitivities. Rank/shrinkage alterations and different covariance windows change economic assumptions, so zero weight changes are not an appropriate universal goal. The three mean perturbations instead test overreaction to unreliable return forecasts under fixed assumptions.

Forecast-risk calibration uses only the existing matched fixed equal-weight basket innovations, shared across constructors (`fixed_basket_risk_calibration_reference.csv`), not returns from optimized target paths. Small conditional samples exclude missing/action dates and cannot establish unconditional coverage. Baseline selection did not use realized returns, CAGR, Sharpe, P&L or an exposed holdout.

All outputs: EXPLORATORY_ANALYTICAL_ALLOCATIONS_NOT_EXECUTED_TRADES. Current allocation results: `outputs/nse_a3_5c/v2/`; observation reconciliation: `outputs/nse_a3_5c/v1/reconciliation_v2/`. No executed trades, historical portfolio P&L, HMM activation or certification upgrades.
