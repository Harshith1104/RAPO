# QUALIFIED — first current S2 shadow portfolio computed once

Actual computation: **2026-10-31T08:02:19.013760+00:00 UTC / 2026-10-31T13:32:19.013760+05:30 Asia/Kolkata**; finished `2026-10-31T08:02:19.038513+00:00`. Completed data cutoff **30October2026**; intended regular decision **2November2026 before09:15Asia/Kolkata**. Sources were available by `2026-10-31T07:56:51.694008+00:00` and all reviews completed before the solve. The saved original Rank inference timestamp remains31October06:20:01UTC. This computation was not backdated; it qualified within the intended decision window.

HDFCBANK direct raw history and frozen calibration application both pass. Covariance uses15qualified stocks/537complete rows. The existing constrained S2 allocator was called once, including its preserved internal minimum-variance reference construction. No extra target trial, retuning, new Ridge prediction or model retraining occurred.

|Stock|Current S2 shadow weight|Rank shadow comparator|
|---|---:|---:|
|ASIANPAINT|9.7493%|9.00%|
|BAJAJ-AUTO|2.6077%|9.00%|
|BRITANNIA|10.0000%|9.00%|
|CIPLA|10.0000%|9.00%|
|DIVISLAB|10.0000%|0.00%|
|EICHERMOT|0.0000%|0.00%|
|GRASIM|4.7986%|9.00%|
|HDFCBANK|10.0000%|9.00%|
|HINDALCO|3.2609%|9.00%|
|ICICIBANK|10.0000%|9.00%|
|INDUSINDBK|0.0000%|9.00%|
|INFY|10.0000%|0.00%|
|JSWSTEEL|0.0000%|0.00%|
|LT|0.0000%|0.00%|
|MARUTI|9.5834%|9.00%|
|CASH|10.0000%|10.00%|

Displayed weights are rounded only for reading; full precision, including numerical near-zero holdings, remains in `CURRENT_S2_PORTFOLIO.csv`. Long-only,90%equity,10%cash and10%per-stock bounds pass with constraint violation `0.0`. Frozen gamma10,L2penalty0.02,target-distance penalty0.0001 and primary0.9distance from an independent all-cash research reference remain unchanged. The covariance-derived reference is retained. Stocks with lower/negative calibrated means can receive weight because the objective also penalizes covariance risk and distance from that reference; this is not a pure score-ranked target.

Under the **same current matrix and mean vector**, S2daily estimated volatility is **0.708320%** versus Rank **0.803210%**. Daily expected active price-return estimate: S2 **0.022748bp** versus Rank **0.046163bp**. Stock HHI: `0.08273514395205686` versus `0.08099999999999997`. These are model estimates; the S2mean estimate is lower and concentration slightly higher, so no blanket superiority is inferred. Hypothetical target-to-target one-way reallocation is **25.332710%**; it is not a holdings rebalance, fee or execution claim.

**No orders generated or executed.** Operational20%target-distance and HHI<=0.09guards remain unchanged: both the90%all-cash deployment and25.33%Rank-to-S2distance exceed20%. This research target does not bypass that operational guard or supply account/quote prerequisites. Outputs are SHADOW_ONLY and uncommitted to the genuine prospective ledger. Genuine recorderOFF, candidate9inactive, approvals unchanged,47ledger events with0genuine predictions/outcomes. No current alpha, realized Sharpe/CAGR, realized risk reduction, fill or profit is claimed.

Original archived and earlier blocked reports remain sealed historical artifacts; this new verdict supersedes their current S2readiness only for the recorded cutoff/session. After2November09:15IST, this remains a dated shadow calculation and must not be rebranded as a later-current signal. S3was not computed and independent HMM benefit remains unestablished.
