# RAMA-X — executed experiments and falsification

Preregistered primary H1, H2/H3 secondary. This is **development predictive research**, not financial-performance evidence. HMM fits end 2019/2020/2021 respectively; coefficient calibration 2020/2021/2022; outer development 2021/2022/2023. Conservative one-session feature delay; historical vintage not independently established.

720 common decision dates for thirteen main models. B0/B1 score a **zero residual-alpha forecast**; their equal-weight/minimum-variance distinction exists in allocation, not the same zero forecast. B4/B6/B7 use identical alpha forecasts to isolate allocation/penalty effects; X1 changes only numerical risk, not predicted alpha.

IDs follow the frozen matrix: B2 residual momentum, B3 reversal, B4 fixed experts/MVO, B5 conventional-risk shrinkage/MVO; X1 state-risk scaling, X2 hazard gate, X3 entropy gate, X4 full primary, X5 state-interaction experts; B6 same B4 forecast without MVO; B7 same MVO with no turnover penalty.

| ID | Dates | Residual MSE | Rank IC |
|---|---:|---:|---:|
| B0 | 720 | 0.000212521294 | Not estimable |
| B1 | 720 | 0.000212521294 | Not estimable |
| B2 | 720 | 0.000212530896 | -0.012674 |
| B3 | 720 | 0.000212519749 | 0.013647 |
| B4 | 720 | 0.000212511829 | 0.008785 |
| B5 | 720 | 0.000212512073 | 0.008785 |
| X1 | 720 | 0.000212511829 | 0.008785 |
| X2 | 720 | 0.000212512085 | 0.008785 |
| X3 | 720 | 0.000212511900 | 0.008785 |
| X4 | 720 | 0.000212512142 | 0.008785 |
| X5 | 720 | 0.000212503063 | 0.013459 |
| B6 | 720 | 0.000212511829 | 0.008785 |
| B7 | 720 | 0.000212511829 | 0.008785 |
| S_three_state | 720 | 0.000212512018 | 0.008785 |
| S_extra_session_delay | 717 | 0.000212990453 | 0.013495 |
| S_strict_windows | 124 | 0.000273739448 | 0.010366 |

State/entropy/hazard multiplication is a positive stock-uniform scalar; unchanged rank IC for X2/X3/X4 is a mathematical consequence, not an independently replicated ranking improvement. The main architecture did not lower MSE. H3 has a small negative MSE difference but does not clear corrected uncertainty.

## Numerical allocation controls

There are **292 emitted targets**, not 292 traded portfolios. All thirteen controls share **19 paired target dates**. Some simple controls have 34 total targets; compare only the common nineteen, not mismatched histories. Missing forecast/eligible-history cases can emit no target; no fallback fill is implied.

| ID | Paired dates | Median daily ex-ante risk | Median target turnover | Effective holdings | Cash |
|---|---:|---:|---:|---:|---:|
| B0 | 19 | 0.009834 | 0.000000 | 40.00 | 0.10 |
| B1 | 19 | 0.007536 | 0.055489 | 12.59 | 0.10 |
| B2 | 19 | 0.009712 | 0.200000 | 29.74 | 0.10 |
| B3 | 19 | 0.009840 | 0.200000 | 32.42 | 0.10 |
| B4 | 19 | 0.007536 | 0.064991 | 12.58 | 0.10 |
| B5 | 19 | 0.007536 | 0.064991 | 12.58 | 0.10 |
| B6 | 19 | 0.010438 | 0.200000 | 31.32 | 0.10 |
| B7 | 19 | 0.007536 | 0.070657 | 12.55 | 0.10 |
| X1 | 19 | 0.007547 | 0.064958 | 12.58 | 0.10 |
| X2 | 19 | 0.007536 | 0.064988 | 12.57 | 0.10 |
| X3 | 19 | 0.007536 | 0.064991 | 12.58 | 0.10 |
| X4 | 19 | 0.007555 | 0.062127 | 12.06 | 0.10 |
| X5 | 19 | 0.007536 | 0.065086 | 12.57 | 0.10 |

B4 versus B6: Markowitz lowers ex-ante risk but increases concentration; no realized benefit is established. B4 versus B7 target turnover .06499 versus .07066 illustrates a numerical regularization effect, **not realized cost savings**. X4 versus B4 turnover .06213 versus .06499, but risk slightly higher and concentration higher. Cash is matched at .1; this is not merely an extra-cash drawdown comparison. Ex-ante risks are not exactly equal, preventing a return-alpha attribution.

## Falsification ledger A–H

A conventional risk alternative: B5; B4/X2 differ by only ~1e−11 versus B5; no independent hazard signal established. B no HMM: B4 matched to X2/X3/X4, B5 to X5. C exposure: common .9 equity/.1 cash; realized-volatility normalization unavailable. D extra information-session delay: 717 paired forecasts, delta MSE +1.862e−7, CI crosses zero; **not executed-delay P&L**. E fees/slippage: NOT ESTIMABLE, no execution panel. F neighboring training starts (drop initial63 sessions): transition Frobenius changes **.00418/.00798/.00048**; descriptive post-result only. Stable transitions do not prove reliable conditional alpha. G strict complete momentum windows: only124 paired dates, +2.293e−6 MSE difference with wide zero-crossing interval; rejected for insufficient calibration in 2021/2023. This is missingness sensitivity, not complete corporate-action verification. H Holm correction: all three primary hypotheses fail.

Three-state full-gate sensitivity delta MSE −1.245e−10 on720 matched dates, interval includes zero; not selected. No cost-sensitive, profitable, or forward-validated classification is warranted.

