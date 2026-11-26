# AX2 — Real historical recovery and exact pilot qualification

The predefined 16 pilot is unchanged: **INFY, HDFCBANK, ASIANPAINT, BAJAJ-AUTO, BRITANNIA, CIPLA, DIVISLAB, EICHERMOT, GRASIM, HINDALCO, ICICIBANK, INDUSINDBK, JSWSTEEL, LT, MARUTI, TATASTEEL**. It contains 27600 raw historical OHLCVrows and 27013 previously screened exploratory returns over 1733 canonical 2017–2023 sessions. No full-NSE/historical-investible membership claim is made. Current point-in-time qualified pilot symbols:0; qualified symbol/session rows:0. `pilot_qualification.csv`records all 16 names, sourceISINchains, 150 corporate-action records and 5 observed identity transitions. Data contents and availability are separate dimensions.

| Exact missing session | Full unfiltered annual source rows | Archived pilot content recovered | Remaining pilot payload gaps |
| --- | ---: | ---: | ---: |
| 2017-10-19 | 0 | 0 | 16 |
| 2018-11-07 | 0 | 0 | 16 |
| 2019-10-27 | 0 | 2 | 14 |
| 2020-02-01 | 0 | 2 | 14 |
| 2020-11-14 | 0 | 2 | 14 |
| 2021-11-04 | 0 | 2 | 14 |
| 2022-10-24 | 0 | 2 | 14 |
| 2023-11-12 | 0 | 2 | 14 |

All 8 dates are absent from the original annual Parquets across **every symbol and trading series**, not merely the normalized 40-stock/EQfilter. The gap therefore predates localAX1 ingestion and cannot be explained by these 16 names'ISINmapping. Annual source hashes/counts are in `annual_gap_search.csv`; the exact 128 pilot symbol/date rows, neighboring actual observedISINs and required fields are in `pilot_gap_manifest.csv`. A reported sourceISINon adjacent days is not invented as confirmed identity on the missing day.

The archived publisher calendar helper maps NSEtoXBOM. Reproducing that helper with the installed exchange_calendars 4.13.2 returns non-session for all 8 dates. This supports an upstream calendar-filter explanation, while original ETLjob logs/runtime version are unavailable:the precise upstream deletion stage remains unproven. `publisher_calendar_reproduction.json`states this limitation. The existing reviewedV2 clock retains these live/special sessions; they were not relabeled as holidays. OfficialNSE33746 explicitly states Muhurat trading on 2017-10-19 even though it also lists the normal-session holiday. The 2018 officialPDFroute was inaccessible once and not retried. No price data or download success follows from a circular/URL.

Most importantly, the root/annual ZIPsearch did not end the investigation. Existing hash-bound Upstoxdaily responses contain 18 actual missing-day records acrossICICIBANK, INFY, TCS. **12 belong to this pilot**:ICICIBANKandINFYon the six missing dates from 2019 onward. Their exactOHLCVvalues are exported in `recovered_content_ONLY.parquet`, with original response hash, URLand actual 2026 observation time. TCSis outside the 16 pilot and is not added. The 128 pilot payload gaps therefore have 12 local content recoveries and 116 remaining; all 320 original 40 source gaps remain unchanged in the preserved original dataset. Recovered content was not blindly spliced into a qualified return or volume series.
