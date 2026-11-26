# B4.8 V3 — Corporate-action export scope

**Supported: the new official Equity-tab query covers January16–October23,2026 inclusive, with blank company and purpose filters; its full1856-row CSV is byte-identical to the supplied export.** Original export settings were not recovered; a newly recorded identical export establishes current scope.

Observed at 2026-10-24T11:01:55.756330+00:00; final reviewed receipt at 2026-10-24T11:11:50.128540+00:00. Source: [official NSE corporate-actions interface](https://www.nseindia.com/companies-listing/corporate-filings-actions).

Recorded state: Equity tab; company blank; purpose blank; Custom selected; from16-01-2026; to23-10-2026; GO clicked. The meeting dropdown still visually says “All Forthcoming”; this UI residual label did **not** replace the custom query—the resulting historical grid/CSV contain1856 records across the requested interval, not the six-row forthcoming default.

Page1 displays1–50 of1856; page38 displays1851–1856 of1856. Downloaded CSV has1856 rows, schema `['SYMBOL', 'COMPANY NAME', 'SERIES', 'PURPOSE', 'FACE VALUE', 'EX-DATE', 'RECORD DATE', 'BOOK CLOSURE START DATE', 'BOOK CLOSURE END DATE']`, and hash `6882f9824d555cc76fb4c1ed8e506361b6819cb9f511716e12ccf9e381a85e63`. It is not truncated to the visible50 rows. Exact export bytes match the old file; all purpose strings are retained, not only dividends. Equity-tab export contains series EQ, GS, IV, RR; the research cohort is filtered by exact symbol and **EQ**, not a claim that every1856 row is an EQ common share. Screenshots were actually inspected as well as DOM controls.

Evidence: [range screenshot](verified_selection_browser_v3/actions_range_verified.png), [last-page screenshot](verified_selection_browser_v3/actions_last_page.png), [scope receipt](action_export_coverage_receipt.json), original CSV and new copy hash table. The separate root `CF-CA-equities-24-Oct-2026.csv` has only six forthcoming records and is not used to prove historical coverage; it remains preserved.

All17 fixed16 events match the scoped export. BAJAJ-AUTO dividend May29 and buyback ex-date June24 are retained; issuer PDFs corroborate buyback identity/terms, while ex-date comes from NSE rather than inferring it from a record date. June24 **and June25** returns remain masked. No tender participation, cash entitlement, share rescaling or P&L is assumed.

WIPRO buyback June5 is a separate wider-universe correction: June5 and the following return are masked in the versioned wider-universe preview, without changing or contaminating the fixed16 cohort. Prior masks are unioned, never silently removed. The full40 export expands to61 event records (combined dividends retain separate amounts); the fixed16 contains17. No unexplained structural-action entry was found for these40 EQ securities in this query. This is a reviewed scoped exchange query, not a claim that17 known matches alone prove complete absence of all possible corporate events or issuer filing errors.
