# A3.5C — robust optimizer results

Six cases were fixed as indices0,7,14,21,28,35 of the existing36-date development grid, with all40 securities and common date/covariance/mean inputs. Methods retain their own previous hypothetical targets across cases, starting from the same90%-equity equal weight. All within-method perturbations use the SAME prior as the unperturbed case, so their distances isolate the changed input rather than trading history. Baseline constructor comparisons are package comparisons, not a claim every component is isolated.

| Constructor | Median mean-shock L1 | Largest core stock change | Lowest equity | D |
| --- | --- | --- | --- | --- |
| equal_weight | 0.000000 | 0.0000% | 90.00% | unit_exposure_risk |
| inverse_volatility | 0.000000 | 0.0865% | 90.00% | unit_exposure_risk |
| minimum_variance | 0.000000 | 2.4768% | 90.00% | PASS |
| regularized_mvo | 0.049046 | 2.4441% | 60.65% | mean_shock_reduction;comparable_exposure |
| shrinkage_mvo | 0.003490 | 2.4319% | 55.55% | comparable_exposure |
| uncertainty_mvo | 0.002270 | 2.0932% | 15.47% | diversification;comparable_exposure |

L2 coefficient0.02, turnover coefficient0.00005, fixed mean shrinkage alpha0.10, uncertainty multiplier1.96 and gamma10 were frozen before the main study; there was no hyperparameter search. Median mean-shock L1 reductions versus the historical-mean legacy control are43.8% for regularized MVO,96.0% for shrinkage MVO and97.4% for uncertainty MVO. This control is not the old final-date pooled-mean0.835756 example; do not conflate those comparisons or attribute the entire package improvement to L2 alone.

## Reusable interface

```python
from research.nse_mvo_stability.optimizer import allocate, Constraints
w, diagnostics = allocate(mu_daily, covariance_daily, mean_se_daily,
    prior_stock_targets, eligible_boolean_mask,
    Constraints(max_exposure=0.9, max_weight=0.1, max_turnover=0.25),
    method="shrinkage_mvo", horizon=1,
    provenance={"dataset": "direct-v2", "information_through": "YYYY-MM-DD"})
```

Pure numerical outputs do not certify the data. Research orchestration continues through the unchanged capability-gated loader. Invalid units, horizons, PSD, values, eligibility shapes or impossible constraints raise; solver failures emit no targets. Ineligible stocks receive zero, without forward-filling their forecasts; their prior positions still count toward mandatory hypothetical liquidation/turnover.

Objective: maximize mu'w - gamma*w'Cov*w - kappa*SE'w - lambda*||w-risk_reference||² - tau*T. T=0.5*(stock L1 change+cash absolute change), represented by an exact linear epigraph. Gamma has inverse-decimal-return units, lambda/tau daily-return utility units; kappa/weights/shrinkage are dimensionless. Tau is regularization, NOT an asserted transaction fee. The L2 reference is same-input capped minimum variance, not fictitious actual holdings. Minimal PSD ridge is explicit in diagnostics.

A-C have explicitly configured90% equity risk-only mandates with10% cash; D-F have only0–90% exposure bounds and can hold more cash. There is no silent full investment or fallback. Position caps, optional hard turnover and optional convex absolute stock HHI bound (sum stock weights squared) are supported. Normalized stock HHI/effective holdings are reported separately; an all-cash portfolio is not counted as infinitely diversified.

[SLSQP documentation](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-slsqp.html) explains that ftol controls several stopping conditions. Exact repeats were identical here; relaxed-ftol stock L1 differences stayed below0.001584. Success flags are supplemented by explicit primal checks, not treated as a formal proof of exact global optimality. Current maximum experiment constraint violation is4.52e-14.

All outputs: EXPLORATORY_ANALYTICAL_ALLOCATIONS_NOT_EXECUTED_TRADES. Current allocation results: `outputs/nse_a3_5c/v2/`; observation reconciliation: `outputs/nse_a3_5c/v1/reconciliation_v2/`. No executed trades, historical portfolio P&L, HMM activation or certification upgrades.
