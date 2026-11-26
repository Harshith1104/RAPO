# B4.8 V3 — NSE source authentication

**10/10 previously unauthenticated NSE payloads are independently authenticated at the NEW verification time. Original download provenance has not been recovered.**

Independent verification receipt: 2026-10-24T11:11:50.128540+00:00 UTC. Three current list downloads were first compared at10:57:42–10:57:43 UTC; the recorded action query/export and six dated report downloads completed during11:01–11:08 UTC on2026-10-24. The final receipt time is a new verification/rehash time, not an invented original download time. Full source → file → hash → context bindings are in [source_authentication_table.json](source_authentication_table.json).

| File | Report | Date | SHA256 | Match |
| --- | --- | --- | --- | --- |
| BhavCopy_NSE_CM_0_0_0_20260116_F_0000.csv.zip | CM-UDiFF Common Bhavcopy Final (zip) | 2026-01-16 | 0e3cdf3275a5bd9d4303257f79ae5942996636b52709b3618b70cf6f1d7ce8c7 | Exact |
| BhavCopy_NSE_CM_0_0_0_20261019_F_0000.csv (1).zip | CM-UDiFF Common Bhavcopy Final (zip) | 2026-10-19 | f0a2e9bf7cb185bb112704355772d2954d662abee3d7295414aabc26d6ecfbde | Exact |
| BhavCopy_NSE_CM_0_0_0_20261023_F_0000.csv.zip | CM-UDiFF Common Bhavcopy Final (zip) | 2026-10-23 | 009b57f15cb36e14fa956b2e585b69b23f279eb8532c2c63c0adf0aa2ed77689 | Exact |
| NSE_CM_security_16012026.csv.gz | CM - MII - Security File (.gz) (NSE Listed securities) | 2026-01-16 | ef95d927023081172231bc5ad2225fbdedfa11ba891eefe9eb372789c59b84df | Exact |
| NSE_CM_security_19102026.csv.gz | CM - MII - Security File (.gz) (NSE Listed securities) | 2026-10-19 | 708b64ef1d85cfdc38c8303cd6a526f2dfcfa137d552104d52cc1164957a8346 | Exact |
| NSE_CM_security_23102026.csv.gz | CM - MII - Security File (.gz) (NSE Listed securities) | 2026-10-23 | 0fe698b7513e86d257fc96c476a6f3c520f2494155684c24d781a82e27fd69d3 | Exact |
| EQUITY_L.csv | Securities available for Equity segment (.csv) | None | 6d8b5e219f2877136346831610975a1286f6aac3591d7566d78a22556adbab6a | Exact |
| namechange.csv | Changes in Company Names (.csv) | None | e793ea1fe0c815d5dad1efd95c6ccd6aa1d54a9923cd15b1d2918b3435a100b0 | Exact |
| symbolchange.csv | Changes in Symbols (.csv) | None | b080e538a5c3c8b5cc1fd048768b2b660c880cc38b3c2bafc7c0f1b2f983566e | Exact |
| CF-CA-equities-16-01-2026-to-23-10-2026.csv | Corporate Actions: Equities, all company/purpose filters, custom range | 2026-01-16; 2026-10-23 | 6882f9824d555cc76fb4c1ed8e506361b6819cb9f511716e12ccf9e381a85e63 | Exact |


Normal official pages used:

- [NSE All Reports, Equity Archives](https://www.nseindia.com/all-reports#cr_equity_archives): selected16-Jan-2026,19-Oct-2026 and23-Oct-2026, then CM-UDiFF Common Bhavcopy Final and CM-MII Security File **NSE Listed securities**, not the combined NSE/BSE category. Actual selected-date controls, report links and screenshots are retained in `verified_selection_browser_v3/reports_*`. Dynamic report download selections are the verified sources; candidate URL templates are not promoted to observed static URLs.
- [NSE securities available for trading](https://www.nseindia.com/static/market-data/securities-available-for-trading): actual official anchors for EQUITY_L.csv, namechange.csv and symbolchange.csv. Exact nsearchives HTTPS URLs are in the table receipt.
- [NSE corporate actions](https://www.nseindia.com/companies-listing/corporate-filings-actions): a new export with recorded filters exactly matches the old1856-row file.

Method: actual normal headless Firefox with an isolated temporary profile, standard pointer/date-picker/download actions and only download-location preferences. No user cookies/profile, credentials, stealth headers, proxy, access-control bypass or forged API parameters. Two ordinary direct HTTP archive probes timed out and were stopped; failures remain in `independent_verification_receipt.json`. Reader/initial browser-loading/viewport failures are retained, not misreported as successful checks. Subsequent ordinary browser interaction recovered the accessible official selections. Only the existing requested payloads and one action export were checked; no new large history acquisition or Upstox request occurred.

New independent copies are isolated under `independent_copies/`; originals are untouched and unrenamed. The October19 `(1)` ZIP is identical to the older root ZIP; this is one authenticated payload with two preserved local paths, not an eleventh NSE file. Four Bajaj issuer PDFs were already independently authenticated in v2 and remain sealed; they are not counted as newly authenticated files here.

ZIP/GZ integrity and parsers reuse the hash-bound v2 review and existing Stage2.5B parser. The three UDiFF dates/schema/target EQ rows and dated master layouts remain coherent; authentic source bytes now bind those prior parsing results. GZ embedded integer date fields are not guessed to use Unix epoch; report dates are supported by actual selected report dates and companion dated content. Original filesystem mtime/ctime are recorded separately and are **not** original download receipts. Source access is not a redistribution/commercial-use licence.
