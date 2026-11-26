# A3.5 — actual coverage and missing evidence

Network-acquired market sessions/files:0/0. Previously unimported local2023 archives audited now:2 (June14/16), both structurally valid but provenance-pending. Existing archives rechecked:3 (January16, June15 and2026 UDiFF). Rejected local ZIP integrity/schema files:0. Newly certified reference or analytical-return observations:0. Prior accepted reference observations retained:10; structurally inspected five-stock rows:25.

Real local2023 coverage is four sessions, not a continuous2017–2023 dataset. Of the canonical1,731 sessions2017–2023,1,727 still lack local original bhavcopy archives in this intake. This does not count annual files advertised elsewhere as locally recovered. Three June sessions supply two adjacent endpoint pairs, still zero certified returns.

The16-session June8–30 verification pilot now has3 local archives (one accepted prior origin/two pending) and13 missing originals:

| Session | Archive | Status |
| --- | --- | --- |
| 2023-06-08 | cm08JUN2023bhav.csv.zip | MISSING |
| 2023-06-09 | cm09JUN2023bhav.csv.zip | MISSING |
| 2023-06-12 | cm12JUN2023bhav.csv.zip | MISSING |
| 2023-06-13 | cm13JUN2023bhav.csv.zip | MISSING |
| 2023-06-14 | cm14JUN2023bhav.csv.zip | LOCAL_PENDING_PROVENANCE |
| 2023-06-15 | cm15JUN2023bhav.csv.zip | LOCAL_ACCEPTED_REFERENCE |
| 2023-06-16 | cm16JUN2023bhav.csv.zip | LOCAL_PENDING_PROVENANCE |
| 2023-06-19 | cm19JUN2023bhav.csv.zip | MISSING |
| 2023-06-20 | cm20JUN2023bhav.csv.zip | MISSING |
| 2023-06-21 | cm21JUN2023bhav.csv.zip | MISSING |
| 2023-06-22 | cm22JUN2023bhav.csv.zip | MISSING |
| 2023-06-23 | cm23JUN2023bhav.csv.zip | MISSING |
| 2023-06-26 | cm26JUN2023bhav.csv.zip | MISSING |
| 2023-06-27 | cm27JUN2023bhav.csv.zip | MISSING |
| 2023-06-28 | cm28JUN2023bhav.csv.zip | MISSING |
| 2023-06-30 | cm30JUN2023bhav.csv.zip | MISSING |

Exact candidate official URLs appear in `required_sessions.csv`; accessibility is not asserted. June28 is trading, June29 the revised holiday, supported by the existing [CMPT57296 review](https://nsearchives.nseindia.com/content/circulars/CMPT57296.pdf). Weekday-only date generation is not used.

The separate Stage2.5D16-date acquisition plan remains immutable; June14/16 were not selected in that old plan, so they do not close its14 missing selected dates. Broader acquisition is not authorized by this pilot. All16 June archives could produce at most15 returns/name, below the unchanged126-observation minimum and model-specific warm-up/availability needs. No historical forecast evaluation is unlocked.

Other sources:TejHQ86 Parquet files are metadata-confirmed, daily row coverage unverified; Shabbir/TickBytes actual row counts/sessions unknown because acquisition stopped for rights; Upstox has no recorded observations. Existing40-stock exploratory vendor data and NIFTY/VIX remain separate, lower-trust products. No newly verified free MBP, trade-print or intraday dataset was admitted. C++ remains at zero qualified order-event sessions.

Version: recovery-v1, reviewed 22 October 2026. Evidence and machine-readable outputs: `outputs/nse_a3_5_data_recovery/v1/`. Existing research/capabilities are unchanged; no market-data model training, allocations, strategy evaluation or P&L was run. Local derived evidence is not approved for public raw-data redistribution.
