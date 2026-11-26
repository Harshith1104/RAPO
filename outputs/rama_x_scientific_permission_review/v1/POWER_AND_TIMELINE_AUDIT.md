# Independent power and timeline audit

**The fixed window is unlikely to answer the intended 0.005 IC-increment question.** It can produce imprecise estimates, identify sufficiently large effects, document feasibility or rule out some larger effects. It is not a well-powered small-effect efficacy study. No new market backtest or empirical variance fit was performed.

`review_checks.py` independently computes n_usable=504(1−missing), n_eff=n_usable/D, SE=SD/sqrt(n_eff), normal 95% half-width=1.95996 SE and MDE80=(1.95996+0.84162) SE. Nominal two-sided power at δ is Φ(−1.95996−δ/SE)+1−Φ(1.95996−δ/SE). Inputs are the proposal's explicitly assumed date-level paired-IC SD/design-effect scenarios, not future variance estimates. This calculation reconstructs its MDEs and adds precision/power at three effects.

| Scenario | SD; design effect; missing | Usable; effective dates | 95% half-width | 80% MDE | Power at .005 / .01 / .02 | Scheduled dates for 80% at .005 |
|---|---|---|---:|---:|---|---:|
| optimistic | 0.06; 6; 5% | 478.8; 79.80 | 0.0132 | 0.0188 | 11.6% / 31.9% / 84.6% | 7,139 |
| base | 0.10; 10; 10% | 453.6; 45.36 | 0.0291 | 0.0416 | 6.3% / 10.3% / 27.0% | 34,884 |
| conservative | 0.15; 20; 20% | 403.2; 20.16 | 0.0655 | 0.0936 | 5.3% / 6.0% / 9.2% | 176,600 |

Normal test power is approximate, not exact power for the sealed 20-session circular bootstrap. The compound positive rule additionally requires mean≥.005 and positive halves, so these numbers are optimistic ceilings within this approximation. The conservative scenario also fails coverage and cannot yield a qualified efficacy decision even if its nominal test rejects. Base 10% missingness lies on the unscorable-date boundary; random/clustered losses, stride and per-half requirements can make it fail. Actual integer ≥90% usable coverage means at least 454 of504 dates; the separate 450 floor alone is insufficient.

100 securities affect cross-sectional breadth and the noise of a single date's paired IC.504 scheduled forecast dates yield at most 504 paired ICs, with about 80–100 matched names/date; up to50,400 stock labels are not 50,400 independent experimental observations. Expected effective time observations are 79.8/45.36/20.16 under D=6/10/20. Five-session labels overlap, sector/market shocks link securities, adjacent portfolios recur, and regimes can persist beyond 20 sessions. Stride5 offset 0 reduces overlap but neither eliminates dependence nor supplies five independent sleeve trials. Missing gaps must remain in resampling.20-session blocks and stationarity are unvalidated assumptions; nonstationarity makes extrapolated decades/centuries to achieve power scientifically implausible.

The non-overlapping 20/5 feature windows do not eliminate target overlap. Cross-sectional rank IC is a date-level statistic; stock count, label count and n_eff must always be reported separately. No significance does not establish no value. A negative point estimate with a wide interval is not evidence of absence. The sealed `NULL_OR_NEGATIVE` branch can be triggered by mean≤0 alone; a revision should distinguish negative estimates, an upper confidence limit below the practical threshold, and intervals too wide to decide.

Milestones reconstructed from documented assumptions (250 sessions/year; not fixed calendar dates):

| Milestone | Independent reconstruction | Meaning and conditions |
|---|---|---|
| Quality |30–90 calendar days;≥20 scheduled cycles;99% expected object receipts;95% complete cycles;0 unresolved critical defects | Outcome-blind delivery/clock/restart readiness only; no alpha.20 independent zero-failure cycles give only about 86.1% one-sided 95% lower reliability, not proof of99% future reliability; object/cycle failures may be correlated. |
| First forecast |≈62 session positions for 60 liquidity observations through d−2, then 0–21 monthly alignment | Quality may overlap warmup;26 feature levels do not dominate. Requires authoritative 252-session listing age and complete source scope. |
| Preliminary |(62+125+9)/250=.784 years; +21 alignment=.868 years |≈9.4–10.4 months, appropriately rounded 9–11;126 scheduled dates,≥110 usable and≥20 fixed stride 5; descriptive only, no tuning/efficacy stop. |
| Formal |(62+503+9)/250=2.296 years; +21=2.380; +63 scenario delay=2.548 |504 scheduled dates plus final maturity/grace.2.55-year conservative outcome may be BLOCKED. No post-result extension. |
| Original long design |528/250+2+3+24/250=7.208;549/250+1+2+3+24/250=8.292 years |255 warmup positions +249 training spacings +19 initial label offset +5 initial grace=528; monthly alignment 21, annual alignment 0–1, validation/calibration 2 years, evaluation 3 years, final labels/grace 24. Initial/final label terms concern different cohorts, not material double counting. |

Quality and warmup may run together after a future authorized start; do not automatically add the full 90 quality days again. If quality/rights are delayed, take the later valid start plus the actual monthly alignment. Permissions, protocol revisions, absent listing history, late actions and source gaps can delay or prevent every milestone indefinitely. These are conditional earliest planning ranges, not approval or promised completion dates.

For future human consideration: decide whether the objective is a fixed-budget estimation/feasibility study with an explicitly accepted precision target, or a confirmatory test of an economically justified small increment. For the latter, justify the effect size economically, then establish a defensible variance/dependence basis and feasible sample reservation before approval. An authorized, outcome-blinded variance/coverage pilot with a predeclared cap and non-efficacy adaptation could inform a separate version; using it to choose the winning signal or counting exposed pilot results as untouched confirmation would invalidate that separation. Do not merely raise the target effect to manufacture a short study. No revision, pilot or new collection is executed here.

Machine-readable calculations: `independent_power_and_timeline.json` and `independent_power_scenarios.csv`. The sealed prior protocol/runway remains unchanged.
