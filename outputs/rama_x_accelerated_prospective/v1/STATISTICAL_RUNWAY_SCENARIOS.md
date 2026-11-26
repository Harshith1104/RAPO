# Conditional runway and statistical feasibility

`runway.py`, `runway_scenarios.csv` and `horizon_design_comparison.csv` contain reproducible assumptions, equations and outputs. They use no new market performance and estimate no empirical future variance. Assume 250 actual sessions/year; calendar dates depend on separate authorization, permissions and complete evidence.

1. **Quality:** 30–90 calendar days, at least 20 outcome-blind capture cycles, 99% expected objects, 95% complete-scope cycles and no unresolved critical defects. This is not an alpha milestone.
2. **Initial signal assessment:** 60 liquidity sessions dominate 26 feature levels. First scoring needs about 62 session positions plus 0–21 monthly alignment. After another 125 forecast spacings and nine final label/grace spacings, `(62+125+9)/250=0.784` years, roughly 9–11 months, could support one descriptive assessment. Require 110 usable dates and 20 fixed stride-5 observations; no efficacy decision or tuning.
3. **Formal fixed window:** 504 scheduled dates plus maturity, about 2.30–2.55 years including scenario delays. Require all predeclared gates. Conservative missingness fails, so 2.55 years there is only a possible insufficient-evidence decision. Do not extend after seeing results.

| Scenario | Assumed datewise ΔIC SD | Design effect | Missing dates | Effective dates | Approx. 80% power MDE | Fixed-window years |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| optimistic | 0.06 | 6 | 5% | 79.8 | 0.0188 | 2.30 |
| base | 0.10 | 10 | 10% | 45.4 | 0.0416 | 2.38 |
| conservative | 0.15 | 20 | 20% | 20.2 | 0.0936 | 2.55 |

Use `n_eff=usable_dates/design_effect` and approximate MDE `(1.96+0.842)*SD/sqrt(n_eff)`. The SDs and design effects are sensitivity assumptions, not measured precision. Design effects 6/10/20 allow five-session overlap and additional dependence. Actual block intervals can differ or be unstable, especially if dependence exceeds the fixed block.

Illustrative breadth/correlation proxies for 100/100/80 names and within-date correlations .02/.05/.10 are 33.6/16.8/9.0 via `N/(1+(N-1)*rho)`. They are neither measured effective stocks nor multiplied into independent time N. Their effects are already represented in assumed datewise SD/dependence; double counting would invent precision. Sector concentration and common market exposure can materially worsen these assumptions.

At ΔIC=0.005, normal-approximation 80% power requires about 7,139 / 34,884 / 176,600 scheduled dates. Decades or centuries extrapolated from these numbers are not credible plans under a changing market. The conclusion is that this small increment is not well powered in the near term. Fixed .01/.02 effect sensitivities are also reported; neither was selected to force a short answer. Even the optimistic MDE is about .019, far above .005; the base MDE is about .042.

A roughly two-year window can yield interpretable estimates, detect sufficiently large effects or rule out some large effects. It cannot promise significance or precise assessment of .005. Minimum sample gates are not a power proof. A negative or inconclusive answer remains useful; the conservative case fails sample coverage.

Five-session labels are more aligned with weekly reversal than ten or twenty, but daily forecasts still overlap. Five portfolio sleeves are not five independent time series. At 10/25/50 bps one way, a fully replaced sleeve incurs illustrative 20/50/100 bps round trip before additional fees/impact. Measured turnover, participation, dated costs and risk exposures are needed for economic claims. IC precision does not establish net-return precision.

The original long study stays at 7.208–8.292 years. The acceleration comes mainly from a different fixed-score question without training or long feature reservations; no prior result is laundered into forward evidence.
