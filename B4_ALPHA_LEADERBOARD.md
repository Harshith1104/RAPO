# B4 — Predictive leaderboard, NOT a net-performance leaderboard

**No net CAGR, Sharpe, drawdown or profitable-strategy ranking is available.** Those requested columns are not estimated because historical execution failed qualification. It would be misleading to rank target-weight charts as trading strategies.

All twelve candidates were actually evaluated, rather than rejected without modeling. They share the same scoring observations. HMM flags below describe the new B4 fits, not a revision of older results.

| Model | Daily MSE | Daily MAE | Mean rank IC | Holm p (12) |
|---|---:|---:|---:|---:|
| ensemble | 0.000288366 | 0.0120784 | 0.00403 | 1.0000 |
| historical_mean | 0.000289195 | 0.0120960 | -0.00157 | 1.0000 |
| hmm2_momentum | 0.000288550 | 0.0120629 | -0.01443 | 1.0000 |
| hmm2_reversal | 0.000288539 | 0.0120630 | -0.00312 | 1.0000 |
| hmm2_shrinkage | 0.000288527 | 0.0120629 | -0.01387 | 1.0000 |
| hmm3_shrinkage | 0.000288617 | 0.0120652 | -0.01437 | 1.0000 |
| low_volatility | 0.000288322 | 0.0120773 | -0.00203 | 1.0000 |
| momentum126 | 0.000288372 | 0.0120781 | -0.00710 | 1.0000 |
| momentum63 | 0.000288372 | 0.0120784 | -0.00794 | 1.0000 |
| pooled_shrinkage | 0.000288325 | 0.0120775 | -0.00157 | 1.0000 |
| reversal3 | 0.000288338 | 0.0120774 | 0.01735 | 0.2594 |
| volatility_momentum | 0.000288352 | 0.0120779 | -0.00328 | 1.0000 |

Classification:

- **reversal3: EXPLORATORY SIGNAL**, strongest positive rank IC among these specifications, not multiplicity-significant (Holm p 0.2594), cost viability untested. It is not a FORWARD CANDIDATE.
- **ensemble: EXPLORATORY SIGNAL**, small positive IC, uncertain and fold-unstable; not alpha evidence.
- **HMM2/HMM3 conditional-return and HMM2 signal additions: REJECTED for promotion in this pilot**, no clear matched forecast gain; HMM risk tests also lose to EWMA. This is not proof every possible HMM hypothesis must fail.
- **Other mean/momentum/low-volatility estimators: REJECTED for predictive promotion here**, insufficient evidence under the registered tests. Simpler controls remain comparisons, not certified trading recommendations.
- **Capped minimum variance / MVO: numerical research controls only**, not financial-performance candidates. Earlier A3.5C conditional conclusions stand; 140 valid targets do not establish profitability.

Cost-sensitive/risk-improvement/forward-validated classifications require executed corresponding evidence and are not assigned speculatively. No strongest **cost-aware trading strategy** can be identified from forecast IC alone. Full uncertainty, matched HMM differences and caveats: [statistical validation](B4_ALPHA_STATISTICAL_VALIDATION.md).

