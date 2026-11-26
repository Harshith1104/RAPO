# A3.4 alpha hypotheses — planned, not evaluated

Stage 0 blocked Stage 1. No A3.4 signal performance or profitability claim is
available. The registry contains six planned candidates across four families.

| Hypothesis | Economic mechanism | Prespecified construction | Control |
|---|---|---|---|
| H1 residual reversion | Temporary stock-specific selling may reverse | 3- or 5-session cumulative residuals from trailing 126-session market OLS; divide by trailing 63-session residual volatility; rank negative standardized residuals | Raw-return reversion at identical horizon |
| H2 liquidity-conditioned reversion | Extreme moves may have different persistence under liquidity/volume shocks | One 3-session H1 variant; require trailing 20-session ADV and cap extreme trailing volume shock with thresholds estimated in historical training | Plain 3-session H1 |
| H3 volatility-adjusted momentum | Intermediate trend strength may be more useful per unit of risk | 126- or 252-session past return divided by trailing 252-session realized volatility; ranks computed at close | Ordinary momentum at the same horizon |
| H4 defensive multi-factor | Diversify rebound, defensive risk, and trend mechanisms | Equal ranks of H1, low volatility, and H3; component horizons selected using earlier training folds only | Static equal factor and equal stock weight |

H1 stock residualization does not make a long-only portfolio market neutral.
Cross-sectional ranks use only the contemporaneously available fixed panel.
No sector adjustment is allowed without reliable historical sector data. No
fundamental factors are admitted. Parameter rules remain proposals until the
correctness gate is cleared and the Stage 1 specification is frozen.

Planned chronology: train 2017–2019, evaluate 2020; expand through 2020,
evaluate 2021; continue through 2023. Freeze all choice rules before running.
Training target horizons must finish before each evaluation boundary; purge
overlapping labels and use block inference. No 2024–2025 candidate selection.

Use the same 10% bounds, monthly dates, participation constraints, turnover
budget, zero cash yield, and cost sensitivities for matched portfolios. A later
execution correction must apply identically to every A3.4 control and candidate.
