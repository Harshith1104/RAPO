# AX2 official special-session recovery — isolated v2

**Decision: source-content recovery completed; historical B2/V1 experiment remains blocked.**

Eight staged ZIPs pass CRC, exact internal filename/header/trading-date checks and contain all 16 fixed EQ pilot names exactly once. All 128 pilot OHLC records are positive and internally consistent; quantities/trade counts are positive integers and ISIN checksums pass. ZIP/CSV/row SHA-256 values and exact decimal source strings are retained. The original gap manifest and all seven annual source files reconcile exactly.

The separate [27,728-row fact panel](../../../research_data/rama_x_ax2_official_recovery/v2/source_recovery_fact_panel_27728.csv) contains 27,600 unchanged original observations plus 128 recovered rows. It is explicitly inadmissible for analytical use. No original panel, return series, seal or report was replaced. Inspection occurred on 2026-10-28; original download dates and historical publication times are unknown. Expected URLs are listed individually in `archive_manifest.json`, but neither direct HTTPS nor the web tool could retrieve matching archive bytes. **Remote NSE origin and actual original retrieval dates remain unverified.** Today's inspection/copy, filesystem dates and ZIP dates are never used as publication evidence.

Of the previous 18 pilot provider positions, 12 INFY/ICICIBANK rows match exact OHLCV; six HDFCBANK rows conflict in price and volume, despite matching instrument identity. Provider quantity is exactly twice NSE quantity and prices approximately half. Both source versions remain recorded. The 2025 issuer bonus announcement makes a later adjustment plausible, not established. No rescaling was applied.

Across 129 existing daily panels, field-aware comparison produced 192 OHLCV observations: {"EXACT_OHLCV_MATCH": 4, "PRECISION_DIFFERENCE_ONLY": 106, "VALUE_OR_BASIS_CONFLICT": 82}. Existing vendor panels cover 96 distinct gap keys, and vendor/provider union covers 102. Thus **110** newly recovered positions is relative to the prior 18 provider positions; **26** had no prior payload in the inspected panel/provider union. All **128** newly recover the original annual-source gaps. Adjusted/reference values never substitute for as-traded source values. Exact differences and precision-only differences are separately retained in `panel_field_reconciliation.csv`.

| Security | Split ex-date | Record/observed identity date | Old → new ISIN | Shares per old |
|---|---|---|---|---:|
| BRITANNIA | 2018-11-29 | 2018-11-30 | INE216A01022 → INE216A01030 | 2 |
| HDFCBANK | 2019-09-19 | 2019-09-20 | INE040A01026 → INE040A01034 | 2 |
| EICHERMOT | 2020-08-24 | 2020-08-25 | INE066A01013 → INE066A01021 | 10 |
| TATASTEEL | 2022-07-28 | 2022-07-29 | INE081A01012 → INE081A01020 | 10 |

NSE Clearing confirms BRITANNIA's split and old code; the new code is observed in source rows, not named in that notice. [BRITANNIA notice](https://nsearchives.nseindia.com/content/circulars/CMPT39438.pdf). HDFCBANK's split is supported by [NSE Clearing](https://nsearchives.nseindia.com/content/circulars/CMPT42091.pdf), with both codes in the [dated MSE listing notice](https://www.msei.in/SX-Content/Circulars/2019/September/Circular-8106.pdf). EICHERMOT is supported by [NSE Clearing](https://archives.nseindia.com/content/circulars/CMPT45406.pdf) and a [dated MSE identity notice](https://www.msei.in/SX-Content/Circulars/2020/August/Circular-9380.pdf). [NSE's TATASTEEL listing notice](https://archives.nseindia.com/content/circulars/CML53019.pdf) names the new code and applies it to trades from ex-date. Source rows report the old ISIN on ex-date and the new ISIN on record date: ISIN equality alone is unsafe for units. JSWSTEEL's fifth observed transition is also retained. Unit segments break on both documented ex-dates and reported identity changes; no cross-unit returns or volume features are constructed.

The action table contains 150 positive facts, including 63 action-ISIN disagreements with dated quote identities. Those facts are retained; stale action identifiers are not promoted into security masters. Complete action coverage and verified absence remain unknown.

The unchanged frozen qualification functions were executed for every row: **0/27,728 qualified historical observations; 0/16 qualified pilot securities**. `frozen_gate_reassessment.csv` distinguishes content, transport provenance, publication/version, correction completeness, identity, share-unit continuity and completion. The general [NSE data dictionary](https://archives.nseindia.com/content/press/Data_details_CM.pdf) supports scalar share quantity and rupee turnover, not full historical panel compatibility.

**Smallest exact blocker:** no contemporaneous source version or independently supported conservative availability upper bound for an adequately long fixed16 chronological training/evaluation interval. Complete dated action/identity/unit and report-completion support must accompany that interval. The eight source-content recoveries do not supply this evidence. Full 2017–2023 repurchase or an original-download timestamp for every bar is not required. Existing 190-close warmup, 126 training dates, ≥15 matched labels/date, 21 compatible volume slots, 20 consecutive outcome intervals and frozen 2021–2023 folds remain unchanged.

**Scientific decision:** do not train. B2 fits 0; V1 fits 0; OOS predictions 0; incremental IC/uncertainty/net results unavailable. No AX2 alpha claim. Frozen Ridge unchanged; genuine ledger unchanged; recorder OFF; protocol unapproved; genuine signals/outcomes 0; no trading.

Artifacts are isolated in `/home/hxax/Downloads/rama-free-probe`; the original BTP project is read-only. `preservation_receipt.json` records final hashes and ledger/control verification; `completion_receipt.json` binds the finished artifacts. Verification details are in `validation_receipt.json`.
