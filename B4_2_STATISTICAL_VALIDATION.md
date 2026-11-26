# RAMA-X — paired statistical evidence

Positive loss difference means worse than the declared control. Daily date-level metrics, not tens of thousands of correlated stock records, are the uncertainty observations. Blocks10, bootstrap1000, seed42; HAC/Newey-West Bartlett lag10 with normal-approximation two-sided tests. Three primary hypotheses use Holm. Larger prior research exposure is not erased by this local correction.

| Hypothesis / pair | Mean MSE difference | 95% block interval | Holm p | Pass |
|---|---:|---|---:|---|
| H1: X2−B4 | 2.55612e-10 | [-6.9575e-11, 5.8128e-10] | 0.25973 | No |
| H2: X3−B4 | 7.11118e-11 | [7.9485e-12, 1.6022e-10] | 0.21487 | No |
| H3: X5−B5 | -9.01017e-9 | [-2.2322e-8, 4.0411e-9] | 0.25973 | No |

H1 worsens mean MSE in every development fold. H2 also worsens against B4 in every fold, although it beats B5 by a negligible mean amount. H3 improves mean MSE in all three folds versus B5 but the interval includes zero and Holm p=.25973. Thus **none passes** the frozen criterion. H3 rank IC .01346 versus fixed experts .00878 is exploratory descriptive evidence; it was not substituted post hoc as the selection target.

Squared residual-expert error QLIKE: conventional **−5.4861415**, HMM **−5.4862848**, mean difference **−0.00014335**; 95% block interval **[−0.0060767, +0.0060847]**, HAC p **.96460**. That is no reliable improvement. This target is **not** market volatility, latent variance, drawdown or return alpha. Market-volatility improvement itself is NOT ESTIMATED by this experiment; B4's earlier EWMA/HMM risk findings remain unchanged.

Interpretation limits: reliability uses fitted calibration errors and a penalized intercept, so absolute calibration may be poor. Small scalar gates preserve rankings. Signal horizons and forecasts use retrospective screened analytical returns, not certified total returns; missing-label selection and survivor universe remain. No fresh holdout exists here. Neighbor-window fits are post-result diagnostics, not extra confirmatory tests.

Net return, excess return, financial Sharpe, DSR, drawdown, market beta of a traded portfolio, statutory costs, spreads and slippage are **NOT ESTIMABLE** because no coherent execution-price/action chain was established. No zero-cost diagnostic equity curve is manufactured to fill those fields. [Machine-readable tests](outputs/b4_2/v2/hypothesis_tests.json), [paired sensitivity tests](outputs/b4_2/v2/sensitivity_comparisons.json), [date-level metrics](outputs/b4_2/v2/forecast_date_metrics.csv).

Classification: **Level0—no supported RAMA-X improvement under the frozen tests**. Engineering/data corroboration is useful, but does not confer Level1 model improvement. No financial Levels2–4 or prospective promotion.

