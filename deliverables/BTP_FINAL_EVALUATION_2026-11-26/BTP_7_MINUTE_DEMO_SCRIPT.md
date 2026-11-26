# 7–8 minute live demonstration

Before speaking, start the server with the runbook and open the dashboard at http://127.0.0.1:8000/. Keep the PDF open as fallback.

| Time | Navigation and expected screen | What to say |
| --- | --- | --- |
| 0:00–0:45 | **Overview**. Header shows Historical research. | “This is DRISHTIQ. It shows the date and status of market evidence and keeps strategy research separate from an operational portfolio preview.” |
| 0:45–1:35 | **Strategy Lab**. Scroll through research allocation and RAMA-Rank. | “The pipeline checks calendar, identity, basis and cutoffs before features. Historical Ridge scored +0.049566 mean rank IC on 544 dates. Its 95% block interval includes zero.” |
| 1:35–2:35 | **Live Strategies → Portfolio overview**. Inspect intended decision date, cash and holdings. | “These are frozen targets with the 30 October cutoff and the 2 November intended session. The dates are expired. The virtual snapshot has ₹613,889.27 cash and 50 APOLLOHOSP shares. An eligible mark is absent, so NAV is withheld.” |
| 2:35–3:40 | Choose **S1**, then **S2 → Strategy allocations**. Read shared covariance panel. | “S1 allocates equally to the top ten. S2 optimizes the 15-stock, 537-date common risk basis. Its model-estimated daily risk is 0.708320% against 0.803210% for S1, with 90% equity, 10% cash and a 10% name cap.” |
| 3:40–4:40 | **Rebalance preview → Validate & preview**. Scroll to admission gates and proposed instructions. | “The actual local request returns no qualified trade quantities. Quotes, NAV and the legacy holding policy are unresolved. The strategy session is expired and execution is disabled.” |
| 4:40–5:35 | **HMM research**. Toggle an archived state and inspect a date. | “The plot shows filtered 2023 state probabilities. At the dated target only 15 of 30 required names qualified and 374 of 537 risk rows lacked basis, so current probabilities and allocations are unavailable.” |
| 5:35–6:35 | **RAMA-X research**. Show archived comparison and recorder state. | “Archived X4 forecasts were reproduced to better than 10⁻¹⁹. The separate exploratory volume increment was −0.000420 over 723 days, p about 0.769. Eight recent archive recoveries filled 128 content gaps. The strict AX2 gate still blocked fitting.” |
| 6:35–7:30 | Return to **Portfolio overview**, then use slide 13. | “We can demonstrate evidence serving, uncertainty, risk constraints and safe abstention. Created during this rehearsal: zero orders and zero predictions or outcomes. The research does not establish a prospective investment edge.” |

If the provider is unavailable, continue the same sequence. Offline operation is the primary rehearsal, using archived research and a local account snapshot. If the app cannot start, present slides 8–11 and the corresponding images under `figures/`. Identify the screenshots as an earlier evaluation run and cite the observed blockers. Do not quote an archive as current or imply the S2 comparison measures realized risk or profit.
