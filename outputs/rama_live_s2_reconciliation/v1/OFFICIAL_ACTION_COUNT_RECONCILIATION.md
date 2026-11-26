# Gate A: PASS — observed query reconciled at record level

The original4,277-versus4,276 discrepancy is **explained as an exact content difference between exports**, rather than inferred from count subtraction. The original CSV has4,276 distinct data rows, one header,4,277 physical lines and0blank/duplicate records. Its line count cannot be used as its action count. A single bounded repeat of the same normal official1May2024–15January2026 query returned4,277 distinct data rows/4,278 physical lines. Every original record matches exactly across all nine fields; no record was removed or altered. The new export adds this one record:

|Field|Added record|
|---|---|
|Symbol / series|COASTCORP / EQ|
|Issuer|Coastal Corporation Limited|
|Purpose|Annual General Meeting/Dividend - Rs1.2 Per Share|
|Face value|2|
|Ex-date|20September2024|
|Record date|-|
|Book closure|21–27September2024|

COASTCORP is outside the fixed15-stock cohort. This conclusion follows the identified symbol/series/effective record, not an assumption that a one-row difference is immaterial. Original SHA256 `a66f403b0b985a63334746867e48b8d3bf1be78b60cfeb017d1070aff87c1805`; new SHA256 `82617d56bfe6257bb6174c01b9a057829148ca3bf193bd7ed3325666c4e41ba5`. Both original exports remain unchanged. `ACTION_RECORD_MANIFEST.csv` binds every new record number and canonical record hash to its old/new membership; `action_record_reconciliation.json` retains the full delta and field-level first/last-page matches.

The normal official [NSE action interface](https://www.nseindia.com/companies-listing/corporate-filings-actions) showed the exact custom dates and blank company/purpose filters. First page:50observed rows; final page:27observed rows, **Displaying4251–4277 of4277**. All77visible first/last records match the new export; truncated visible purposes are checked by explicit prefix with all other eight fields exact. The last page contains an empty DOM row, which is not a data record. The export count equals the independently observed page count and page arithmetic. There was no full86-page crawl, forged API parameter, cookie/header/proxy manipulation or source-access bypass.

**Confidence:** high for completeness of this observed bounded query/export and identification of the earlier CSV omission relative to it. The underlying mechanism of the earlier omission remains unknown: no evidence distinguishes transient export behavior, version timing or a backend change. The page count alone did not prove exactly one missing corporate action; record comparison now demonstrates one added export record. No original transmission/publication time is reconstructed. As with the retained B48 policy, complete observed query does not guarantee that no issuer filing is absent, misclassified or subsequently revised.

New official observations/export were received31October2026; exact page times and controls are under `official_browser_final/`. The first datepicker attempt did not set its start field; the journal preserves the correction and the final verified scope before export. No Upstox candles/master/actions or credentials were requested in this mission.
