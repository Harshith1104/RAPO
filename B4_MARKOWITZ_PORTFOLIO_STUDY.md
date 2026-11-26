# B4 — Executed Markowitz numerical study

**140 theoretical target snapshots; zero executed/backtested trades.** B4's execution prerequisite failed, so this report cannot answer whether MVO produces net trading profits.

Existing `allocate()`, covariance validation/regularization and `Constraints` are reused without modification. Inputs: trailing screened returns through decision t−1, 504-session trailing slots, at least 400 asset observations and 126 synchronous rows; training-only Ledoit-Wolf covariance. Pooled shrinkage forecasts and IID mean-SE diagnostics have daily decimal-return units; covariance is daily squared-return units. These SEs are not calibrated investment confidence.

Frozen controls: 90% equity/10% cash, long-only, no leverage, 10% stock cap, daily-unit risk aversion 10, L2 anchor 0.02, target-distance penalty 0.00005, shrinkage 0.1; uncertainty model uses 1.96×SE. Diagnostic grid every 21 sessions, not an executed monthly trading schedule. The reused constructor checks PSD, finite inputs, unit/horizon consistency and optimizer constraints; no failed target fallback.

| Constructor | Snapshots | Median target turnover | Median effective holdings | Median equity / cash |
|---|---:|---:|---:|---|
| equal_weight | 35 | 0.00000 | 40.00 | 90.0% / 10.0% |
| minimum_variance | 35 | 0.04409 | 12.66 | 90.0% / 10.0% |
| shrinkage_mvo | 35 | 0.03988 | 12.68 | 90.0% / 10.0% |
| uncertainty_mvo | 35 | 0.04093 | 12.27 | 90.0% / 10.0% |

All 140 calls succeeded numerically. Maximum stock weight is 0.1 to numerical tolerance; allocations sum with explicit cash to one. Effective-holdings numbers expose substantially higher concentration than equal weight, even when the formal cap passes.

[Target weights](outputs/b4/v1/theoretical_weights.csv); [solver diagnostics](outputs/b4/v1/allocation_diagnostics.json). [Full-universe checks](outputs/b4/v1/full_universe_allocation_checks.csv) recompute turnover on all forty stocks **including cash and mandatory disappearance**, rather than relying only on a changing eligible subset. First entry is 0.9 from cash; medians are not actual traded turnover. Previous weights are previous hypothetical targets, not market-drifted holdings. They cannot provide fees, cash conservation, realized risk or holding durations of a backtest.

No HMM covariance-MVO portfolio was activated or evaluated as executable trading. HMM forecasting did not beat the simpler risk baseline; authentic historical units/action continuity also remain unresolved. No optimizer can repair those data deficits. A3.5C's earlier robust-MVO promotion failure and conditional minimum-variance finding remain unchanged. Gamma, covariance, turnover and concentration stress searches were **not performed** here; there is no claim of completed B4.5–B4.14 portfolio research.

