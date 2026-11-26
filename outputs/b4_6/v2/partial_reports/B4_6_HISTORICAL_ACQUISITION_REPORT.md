# B4.6 — partial implementation handoff

Historical coverage expanded; qualification and UI integration are **not complete**. Recorder OFF; zero genuine predictions/outcomes; no model fit or trading.

Executed: 80 successful daily responses, 7920 distinct instrument/date records, 40 stocks inspected; 40 have at least127 structurally valid raw closes. Zero qualified returns/feature histories are asserted. These are broker observations, not independent exchange certification.

Machine evidence: [plan](outputs/b4_6/v1/plan.json), content-addressed `coverage.*.json`, per-request receipts and private0600 originals in `outputs/b4_6/v1`. All B4.5 sealed files and pre-acquisition runtime files preserved; see [receipt](outputs/b4_6/v1/preservation.json).

The old10-calendar-day pilot limit was intentional. This run requested2026-01-02..2026-10-23, serially: pilots first, then alphabetical candidates. Budget80 daily and38 additional action GETs, max236 transport attempts. Existing secure provider client reused unchanged (its stricter365-day limit remains; ten-year support was NOT implemented). `python -m research.coverage_b46 plan|acquire|report` supports hash-verified successful-response reuse. Failed requests require an explicit operator rerun; no scheduler exists. Newly fetched records are staged, not ingested into the sealed B4.5 ledger. Official endpoint semantics verified at https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/ .
