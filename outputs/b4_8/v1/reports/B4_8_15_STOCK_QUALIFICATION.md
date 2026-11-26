# B4.8 — coherent fifteen-stock qualification (v1)

**No: maximum fully supported cohort0; minimum15 unchanged.** Independent stage counts below are not a cumulative funnel and distinguish numerical sufficiency from source semantics.

| Independent stage | B4.7 | B4.8 |
|---|---|---|
| Observed candles | 7920 | 7956 |
| Raw history | 40 | 40 |
| Calendar-aligned history | 40 | 40 |
| Numerical 126 valid returns in 189 slots | 40 | 40 |
| Current master identity | 40 | 40 |
| Supported full feature-window identity | 0 | 0 |
| Supported raw/adjustment basis interval | 0 | 0 |
| Complete scoped action evidence | 0 | 0 |
| Fully corroborated dividend ex/record/amount | 4 | 20 |
| Finite numeric frozen vectors at respective observed cutoff | 34 | 33 |
| Stable required October23 cutoff | 0 | 36 |
| Simultaneously fully qualified | 0 | 0 |


Current expected and provider-observed completed session is2026-10-23, not Saturday October24. The [official CM holiday circular](https://nsearchives.nseindia.com/content/circulars/CMTR71775.pdf) excludes October20, not October23; prior verified exceptional-session corrections are reused.36 candidates have two identical daily snapshots after16:00IST, separated by at least2 seconds. Four frozen-excluded stocks were deliberately not refreshed. No fully semantically qualified latest session exists yet. Earliest valid inference timestamp is therefore null for every stock. A future eligible preview would have to occur after all retrieval/review and before October26 09:15IST, with that still-current cutoff.

The closest16 by the prerecorded evidence order, with finite current numerical vectors and all currently known in-window events corroborated, are: INFY, HDFCBANK, ASIANPAINT, BAJAJ-AUTO, BRITANNIA, CIPLA, DIVISLAB, EICHERMOT, GRASIM, HINDALCO, ICICIBANK, INDUSINDBK, JSWSTEEL, LT, MARUTI, TATASTEEL. They are **not** qualified: full-window identity/basis and current scoped action completeness still need support. Do not confuse corroborating every currently known event with proving the current event list is complete. These16 offer a concrete manual-resolution cohort, not a performance selection.

HCLTECH, TCS and TECHM are nonfinite under unchanged recent masks; TECHM's existing October23 event now masks the latest return. Do not unmask it for a larger cohort. Others'33 finite vectors are diagnostic using the36-stock provisional basket; qualification of any subset would require recomputing the exact same feature formulas on that eligible cross-section. No provisional vector was passed to Ridge.

## All40 observations

| Stock | Raw closes | Valid /189 | Known events reconciled | Finite numeric features | Latest | First blocker |
|---|---|---|---|---|---|---|
| ICICIBANK | 199 | 187 | 1 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| INFY | 199 | 187 | 1 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| ADANIPORTS | 199 | 187 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| APOLLOHOSP | 199 | 185 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| ASIANPAINT | 199 | 187 | 1 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| AXISBANK | 199 | 187 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| BAJAJ-AUTO | 199 | 185 | 2 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| BAJAJFINSV | 199 | 187 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| BAJFINANCE | 198 | 186 | 0 | no | Oct22 only | OUTSIDE_UNCHANGED_FROZEN36_UNIVERSE |
| BHARTIARTL | 199 | 187 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| BRITANNIA | 199 | 187 | 1 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| CIPLA | 199 | 187 | 1 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| COALINDIA | 199 | 183 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| DIVISLAB | 199 | 187 | 1 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| DRREDDY | 198 | 186 | 0 | no | Oct22 only | OUTSIDE_UNCHANGED_FROZEN36_UNIVERSE |
| EICHERMOT | 199 | 187 | 1 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| GRASIM | 199 | 187 | 1 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| HCLTECH | 199 | 182 | 0 | no | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| HDFCBANK | 199 | 187 | 1 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| HINDALCO | 199 | 187 | 1 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| HINDUNILVR | 199 | 187 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| INDUSINDBK | 199 | 187 | 1 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| ITC | 199 | 185 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| JSWSTEEL | 199 | 187 | 1 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| KOTAKBANK | 198 | 186 | 0 | no | Oct22 only | OUTSIDE_UNCHANGED_FROZEN36_UNIVERSE |
| LT | 199 | 187 | 1 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| MARUTI | 199 | 187 | 1 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| NESTLEIND | 198 | 184 | 0 | no | Oct22 only | OUTSIDE_UNCHANGED_FROZEN36_UNIVERSE |
| NTPC | 199 | 185 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| ONGC | 199 | 185 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| POWERGRID | 199 | 185 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| RELIANCE | 199 | 187 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| SBIN | 199 | 187 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| SUNPHARMA | 199 | 185 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| TATASTEEL | 199 | 187 | 1 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| TCS | 199 | 182 | 3 | no | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| TECHM | 199 | 186 | 1 | no | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| TITAN | 199 | 187 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| ULTRACEMCO | 199 | 187 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |
| WIPRO | 199 | 185 | 0 | yes | Oct23 stable | NO_SUPPORTED_IDENTITY_INTERVAL_2026-01-16_TO_2026-10-23 |


Every row also lacks supported interval identity, adjustment basis and current action-list coverage; the first blocker does not hide the others. The [JSON matrix](outputs/b4_8/v1/qualification_matrix.json) includes all blockers, exact window, source links, unit comparisons, event gaps and null earliest valid inference time; [CSV](outputs/b4_8/v1/qualification_matrix.csv) is the compact export. Required identity/raw-basis interval is2026-01-16..October23, not the entire historical archive. [Manual checklist](outputs/b4_8/v1/manual_evidence_requirements.json) specifies exact archives, notices and acquisition procedure.
