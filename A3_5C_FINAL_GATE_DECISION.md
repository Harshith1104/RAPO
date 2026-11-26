# A3.5C — final decision: retain minimum variance; STOP

| Gate | Outcome |
| --- | --- |
| A | CONDITIONAL exploratory lag consistency only; independently verified historical publication/vintage unavailable |
| B | PASS: all emitted current targets respect configured constraints; invalid/infeasible/failing cases emit no targets |
| C | PASS for six fixed matched baseline cases; exact repeatability established, not universal assumption stability |
| D | NOT PASSED for robust-MVO promotion under the frozen full criteria |
| E | Capped Ledoit-Wolf minimum variance retained as the conditional non-HMM analytical baseline |

Shrinkage MVO materially reduces mean-noise movement (medianL1=0.003490; about96% below the historical-mean legacy control), while preserving near-minimum-variance exposure-normalized risk. It nevertheless misses the predeclared80% minimum-equity comparability requirement in some cases. Regularized MVO also misses the50% noise-reduction criterion; uncertainty MVO misses exposure/diversification criteria. These thresholds were not relaxed after results. Extra cash can be sensible, but does not establish a stable comparable risk sleeve.

Use the minimum-variance constructor with explicitly configured90% equity/10% cash for this study; the API separately supports capped exposure, uncertainty-driven extra cash and restrictions. This is NOT production activation, a recommended investment, independent price/return certification or permission for realistic historical fills. Covariance/window/screen assumption sensitivity remains substantial and must be reported alongside the selection.

Current validation:467 Python tests,5 C++ targets passed;1181 protected files unchanged. No new market data, HMM fit,2024–2025 holdout reevaluation, portfolio P&L, website or broker execution was produced. All previous models, negative findings, certification manifests and simulation gates remain intact.

A later HMM covariance challenger is NOT currently justified for activation. First resolve data/vintage limitations, freeze a broader non-HMM risk-calibration/stability protocol and obtain genuinely prospective independent evaluation. Only then could a research-only, filtered-state, matched-input challenger test incremental value; a working optimizer is not evidence for HMM superiority.

Stop after this A3.5C package. Current result pointer: `outputs/nse_a3_5c/current.json`. Six-date evidence is descriptive development research, not a new independent holdout or whole-history robustness guarantee.

All outputs: EXPLORATORY_ANALYTICAL_ALLOCATIONS_NOT_EXECUTED_TRADES. Current allocation results: `outputs/nse_a3_5c/v2/`; observation reconciliation: `outputs/nse_a3_5c/v1/reconciliation_v2/`. No executed trades, historical portfolio P&L, HMM activation or certification upgrades.
