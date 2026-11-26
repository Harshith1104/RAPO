# Five-stock historical price forensics

Audit date: 21 October 2026 (Asia/Calcutta). NSE is acknowledged as the origin of its policy, circular and archive content. Local supplier data retain their original non-commercial research licence. No historical quotes recovered by inference.

Outcome: official policy pages and an action circular were accessible to web inspection; direct historical archive requests timed out. This is an environment-specific access failure, not evidence that NSE has no historical records. Zero actual official cash OHLC/volume rows were recovered. Historical executable prices remain unverified for ALL pilot sessions.

| symbol | sessions | partially_verified | unverified | rejected | official_price_verified |
| --- | --- | --- | --- | --- | --- |
| RELIANCE | 1731 | 1724 | 5 | 2 | 0 |
| HDFCBANK | 1731 | 1726 | 3 | 2 | 0 |
| ICICIBANK | 1731 | 1726 | 3 | 2 | 0 |
| INFY | 1731 | 1726 | 3 | 2 | 0 |
| TCS | 1731 | 1725 | 4 | 2 | 0 |

Scope is 2017–2023, five pilots, 1,731 canonical sessions each (8,655 instrument/dates). No 2024–2025 performance rerun or pristine-holdout claim. Status PARTIALLY_VERIFIED means internal vendor arithmetic only, NOT independent analytical certification. Missing rows are REJECTED; valid bars lacking a valid adjacent/action-safe return are UNVERIFIED. No VERIFIED_ANALYTICAL_RETURN or VERIFIED_EXECUTABLE_PRICE status was issued.

Representative checks cover normal 2022-07-27, stress 2020-03-23, each stock's two largest vendor close changes (diagnostic selection, no strategy), first vendor dividend, missing sessions and split/bonus/rights/demerger candidates plus previous session. The 46 selected symbol/dates are in representative_pilot_records.json. Candidate action dates are vendor leads unless explicitly independently verified. Raw exchange OHLC and independently established vendor/exchange factors are NULL, not reconstructed. The whole grid includes candidate official URLs, licence/source hash, observation date, old source ingestion receipt, source-publication timestamp NULL, action candidates and confidence.

| date | status | reason | url |
| --- | --- | --- | --- |
| 2019-09-18 | NOT_VERIFIED | TimeoutError: The read operation timed out | https://nsearchives.nseindia.com/content/historical/EQUITIES/2019/SEP/cm18SEP2019bhav.csv.zip |
| 2019-09-19 | NOT_VERIFIED | TimeoutError: The read operation timed out | https://nsearchives.nseindia.com/content/historical/EQUITIES/2019/SEP/cm19SEP2019bhav.csv.zip |
| 2018-05-30 | NOT_VERIFIED | TimeoutError: The read operation timed out | https://nsearchives.nseindia.com/content/historical/EQUITIES/2018/MAY/cm30MAY2018bhav.csv.zip |
| 2018-05-31 | NOT_ATTEMPTED_CIRCUIT_BREAKER | three consecutive ordinary archive fetch failures; no mirrors/cookie/proxy bypass | https://nsearchives.nseindia.com/content/historical/EQUITIES/2018/MAY/cm31MAY2018bhav.csv.zip |
| 2018-09-03 | NOT_ATTEMPTED_CIRCUIT_BREAKER | three consecutive ordinary archive fetch failures; no mirrors/cookie/proxy bypass | https://nsearchives.nseindia.com/content/historical/EQUITIES/2018/SEP/cm03SEP2018bhav.csv.zip |
| 2018-09-04 | NOT_ATTEMPTED_CIRCUIT_BREAKER | three consecutive ordinary archive fetch failures; no mirrors/cookie/proxy bypass | https://nsearchives.nseindia.com/content/historical/EQUITIES/2018/SEP/cm04SEP2018bhav.csv.zip |
| 2017-06-19 | NOT_ATTEMPTED_CIRCUIT_BREAKER | three consecutive ordinary archive fetch failures; no mirrors/cookie/proxy bypass | https://nsearchives.nseindia.com/content/historical/EQUITIES/2017/JUN/cm19JUN2017bhav.csv.zip |
| 2017-06-20 | NOT_ATTEMPTED_CIRCUIT_BREAKER | three consecutive ordinary archive fetch failures; no mirrors/cookie/proxy bypass | https://nsearchives.nseindia.com/content/historical/EQUITIES/2017/JUN/cm20JUN2017bhav.csv.zip |
| 2017-09-06 | NOT_ATTEMPTED_CIRCUIT_BREAKER | three consecutive ordinary archive fetch failures; no mirrors/cookie/proxy bypass | https://nsearchives.nseindia.com/content/historical/EQUITIES/2017/SEP/cm06SEP2017bhav.csv.zip |
| 2017-09-07 | NOT_ATTEMPTED_CIRCUIT_BREAKER | three consecutive ordinary archive fetch failures; no mirrors/cookie/proxy bypass | https://nsearchives.nseindia.com/content/historical/EQUITIES/2017/SEP/cm07SEP2017bhav.csv.zip |
| 2020-03-23 | NOT_ATTEMPTED_CIRCUIT_BREAKER | three consecutive ordinary archive fetch failures; no mirrors/cookie/proxy bypass | https://nsearchives.nseindia.com/content/historical/EQUITIES/2020/MAR/cm23MAR2020bhav.csv.zip |
| 2022-07-27 | NOT_ATTEMPTED_CIRCUIT_BREAKER | three consecutive ordinary archive fetch failures; no mirrors/cookie/proxy bypass | https://nsearchives.nseindia.com/content/historical/EQUITIES/2022/JUL/cm27JUL2022bhav.csv.zip |

12 distinct archive files were scheduled, but only the first three were attempted (8-second timeout each); three consecutive timeouts triggered the circuit breaker. Remaining nine are explicitly NOT_ATTEMPTED, not failed downloads. Other candidate dates were not scheduled. No alternate-host/proxy/cookie/credential trick, restricted endpoint scraping, purchase or bulk acquisition. Planned maximum 24 MB; no official archive bytes were retained. Prior Stage 1's separate failed bounded fetch remains unchanged.

The existing names raw_open/raw_close do not establish raw exchange units. Unit comparator checks ALL OHLC against official records and volume independently; split-adjusted prices/volume cannot pass by column naming. The HDFC split circular proves an event factor of 2, NOT the full cumulative adjustment factor of vendor bars (later actions may exist). No vendor prices or quantities were inverted or rewritten.

Evidence and rights audit (public reachability is not unlimited usage permission):

- [NSE_COPYRIGHT](https://www.nseindia.com/static/nse-copyright): Permits accurate personal, non-commercial or educational downloads with NSE acknowledgement; no blanket redistribution/commercial permission. (web open).
- [NSE_POLICY](https://www.nseindia.com/static/market-data/nse-data-policy): Data usage/sharing policy and relevant subscription agreements govern intended use; public links do not confer unrestricted rights. (web open).
- [NSE_ARCHIVES](https://www.nseindia.com/static/resources/historical-reports-capital-market-daily-monthly-archives): Official directory links historical daily reports and India VIX; no individual historical price verified by this directory. (web search).
- [NSE_CA](https://www.nseindia.com/companies-listing/corporate-filings-actions): Official corporate-action interface is accessible; extracted page did not expose pilot historical action rows. (web open).
- [NSE_VIX](https://www.nseindia.com/static/products-services/indices-indiavix-index): VIX is annualized percent implied by NIFTY option bid/ask prices over the next 30 calendar days. No historical daily file publication clock verified. (web open).
- [NSE_HDFC_SPLIT](https://archives.nseindia.com/content/circulars/FAOP42168.pdf): NSE F&O adjustment circular independently confirms underlying equity split 2:1. Share multiplier 2, theoretical price divisor 2. Derivatives strikes are NOT cash OHLC evidence. (web open PDF).
- [NSE_HDFC_ISSUER_REPORT](https://nsearchives.nseindia.com/corporate/HDFCBANK_19072023144457_SEintimation_Reg34.pdf): Issuer states earlier price highlights were divided by two for the 2019 split. This proves the convention of that table, NOT vendor row values or the vendor full adjustment chain. (web search extracted issuer annual report).
- [INFY_ISSUER_FILING](https://www.sec.gov/Archives/edgar/data/1067491/000156459018016985/infy-20f_20180331.htm): Issuer filing confirms July 2018 recommendation of 1:1 bonus; does not independently certify pilot ex-date or cash OHLC. (web search).
- [ICICI_ISSUER](https://www.icici.bank.in/about-us/disclosures-to-stock-exchanges/2017): Issuer directory lists bonus disclosures; individual terms/ex-date not independently parsed. (web search).

The NSE copyright page permits accurate personal, non-commercial or educational downloads with full origin acknowledgement. Its broader data usage policy and any relevant agreements remain applicable; no redistribution, commercial or exchange-IP sublicensing right inferred from the vendor licence. This is an evidence record, not a legal opinion. Full copied exchange datasets are not embedded in reports.
