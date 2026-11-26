# Reproducible precision and runway scenarios

`planning.py`, `runway_and_precision.json` and CSV contain equations and explicit assumptions, not empirical future variance or simulated alpha. Use250 actual sessions/year; source rights/revision delays are excluded and can prevent a start.

For usable=504(1−missing), n_eff=usable/D, normal 95% half-width=1.95996 SD/sqrt(n_eff). To meet both the.03 target and ESS40, required scheduled dates=ceil(max(40,(1.95996 SD/.03)^2)D/(1−missing)). The actual design still reserves504 slots; the shorter arithmetic253/475 cases do not authorize optional stopping. The 60-session interval sensitivity may be wider than this planning approximation.

| Scenario | SD / D / missing | Effective dates | Normal95% half-width | Dates for .03 precision +ESS40 | Fixed-stage years |
|---|---|---:|---:|---:|---:|
| optimistic | 0.06 / 6 / 5% | 79.80 | 0.0132 | 253 | 2.296 |
| base | 0.1 / 10 / 10% | 45.36 | 0.0291 | 475 | 2.380 |
| conservative | 0.15 / 20 / 20% | 20.16 | 0.0655 | 2,401 | 2.548 |

Optimistic/base assumptions could achieve coarse precision; base is marginal and outage clustering may fail coverage, halves, stride or ESS gates. Conservative assumptions fail missingness/ESS/precision; the 2.548-year terminal decision would be BLOCKED or insufficient evidence, not a useful completed estimate. Achieving.03/ESS40 there would require about 2401 scheduled dates even if its missingness gate were separately redesigned—roughly a decade from warmup, not an authorized extension or a credible stationarity promise.

Quality milestone:30–90 calendar days,≥20 cycles and specified operational gates. At 20 zero-failure independent cycles, the one-sided95% lower reliability bound is only.05^(1/20)≈.861; correlated object/cycle receipts weaken simple interpretations. This is a qualification milestone, not scientific evidence. No failures/source tests have actually been observed prospectively.

First scoring requires about 62 session positions for 60 fresh bars through d−2, plus0–21 monthly alignment, and quality acceptance. Listing age requires authoritative252-session history; without it the short runway is blocked. Quality can overlap warmup; do not add the full 90-day quality period twice. The earliest descriptive126-date estimate is(62+125+9)/250=.784 years; with 21 alignment=.868 years, about 9–11 months. Require at least 110 usable dates and 20 fixed stride5 dates; no tuning, efficacy stop or sample adaptation.

A potentially useful estimation assessment is at504 scheduled dates plus maturity:(62+503+9)/250=2.296 years; adding 21 alignment yields2.380, adding 63 scenario delay yields2.548. These are conditional earliest decision ranges and may conclude inconclusive/blocked. Outages remain missing scheduled slots; no backfill, compressing calendar gaps or restarting the clock until success. No post-result extension.

Changing evaluation frequency to every fifth session gives roughly 100.8(1−missing) observations with assumed D/5=1.2/2/4; it reproduces approximately79.8/45.36/20.16 effective dates. It reduces overlap and recorder events, not the elapsed information horizon or daily source obligation. Forecast dates, matched securities, matured stock labels and effective time observations must be reported separately.

At assumed effects .005/.01/.02, old fixed-window nominal powers remain11.6/31.9/84.6%,6.3/10.3/27.0% and 5.3/6.0/9.2% across scenarios. They are sensitivities to assumed effects, not selected effect targets or power guarantees for the 20/60 interval union. A.03 interval cannot generally settle .005. No significance does not prove no value; an upper bound below an economically justified threshold could be informative only after that threshold is justified.

Potential confirmation has no approved horizon. Approximate80%-power sample needs at .005 remain7139/34884/176600 scheduled dates under these stationary assumptions. Stage 3 would need a justified useful effect, source/variance/dependence feasibility and an independent future reservation under a new decision. Stage 2 cannot convert itself into confirmation. Original long-momentum planning remains 7.208–8.292 years.
