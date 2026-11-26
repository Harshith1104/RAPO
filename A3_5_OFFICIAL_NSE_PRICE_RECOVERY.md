# A3.5 — official daily-price recovery

## Security-wise archive

The current [NSE interface](https://www.nseindia.com/report-detail/eq_security) exposes Type, Symbol and Series, 1Y/5Y/Custom selectors and CSV download. This establishes a browser route, NOT successful annual export or a verified maximum range. No static export URL was exposed in the accessible rendered page, so no hidden API, session/cookie workaround or blind download request was attempted. Actual CSV headers, ISIN availability, units and annual row counts remain unverified; zero security-wise rows acquired.

Manual procedure: open that page in an ordinary browser; select equity/security, then RELIANCE and EQ; choose Custom 01-Jan-2023–31-Dec-2023 and Download CSV. If the UI rejects that range, retain the exact error and use only its allowed subranges; never assume a one-year limit. Initial NEW-source pilot is RELIANCE/HDFCBANK/TCS and 14–16 June only; a full-year five-symbol export is a later expansion, not authorized by the three-symbol/three-date pilot. Preserve original CSV and the actual download URL, date and hash. Do not edit headers or fill gaps. Inspect actual date/symbol/series/ISIN and INR/share conventions before adding a CSV adapter; do not feed it into the order-event parser. Broader annual exports need a separately recorded scope review.

For bhavcopies use [NSE All Reports](https://www.nseindia.com/all-reports#cr_equity_archives), select the exact date, Capital Market legacy bhavcopy for 2023, and retain the ZIP unchanged. The [official historical reports index](https://www.nseindia.com/static/resources/historical-reports-capital-market-daily-monthly-archives) links security-wise and daily archives. Known inaccessible legacy archive endpoints were not retried.

## Actual local evidence

| Session | ZIP | CSV rows / pilot rows | SHA-256 | Origin accepted by existing gate |
| --- | --- | --- | --- | --- |
| 2026-10-19 | BhavCopy_NSE_CM_0_0_0_20261019_F_0000.csv.zip | 3668 / 5 | f0a2e9bf7cb185bb112704355772d2954d662abee3d7295414aabc26d6ecfbde | False |
| 2023-06-14 | cm14JUN2023bhav.csv.zip | 2446 / 5 | 041cfdd8818863b7d5c75b2ebc5f90a385a73230dd21188f97a843694ad5d6bf | False |
| 2023-06-15 | cm15JUN2023bhav.csv.zip | 2436 / 5 | 872d0bbc89f2575cbafd5f1fc082113228f5487ec4e0c3f8f613c34bb38479f4 | True |
| 2023-01-16 | cm16JAN2023bhav.csv.zip | 2390 / 5 | 0e6647522a43a0401bb9480e178b94e3d2bf24805011de2dd108e4a54fcabcf3 | True |
| 2023-06-16 | cm16JUN2023bhav.csv.zip | 2440 / 5 | 707daca7d6594ae68c70de844397026d3f7e65293218b48218b0957671fd672b | False |

Internal filenames and complete actual headers are recorded in `file_manifest.json`. The legacy CSVs have SYMBOL/SERIES/ISIN, OHLC, TOTTRDQTY, TOTALTRADES and TIMESTAMP (including the permitted trailing empty column). Volume is traded shares; prices are exchange quote INR per share, not adjustment factors. UDiFF uses TradDt/BizDt, TckrSymb/SctySrs, ISIN, OpnPric/HghPric/LwPric/ClsPric, TtlTradgVol and instrument/session fields. Only the existing tested UDiFF subset is claimed, not a fresh full-workbook specification certification.

All 13,380 CSV rows received layout/date reading; detailed OHLC/quantity/identity validation covers only the 25 selected EQ rows. Calendar admission was checked for2023 using the existing NSE clock; the2026 UDiFF date matches its filename/records but receives no new calendar/vintage qualification. CRC/schema success does not authenticate download origin. January16/June15 retain their existing hash-bound, user-identified official-origin scope, not a newly authenticated retrieval. June14/16 have no sidecars. Download dates remain unknown. File birth/mtime are in `stat_timestamps.txt`, never substituted for independent download evidence. Original ZIP bytes were not copied or rewritten.

If security-wise exports become available, compare exact OHLC/volume against these files and resolve duplicates atomically. Both are exchange-origin representations, not independent price-generating sources. No whole-history or executable-fill certification follows.

Version: recovery-v1, reviewed 22 October 2026. Evidence and machine-readable outputs: `outputs/nse_a3_5_data_recovery/v1/`. Existing research/capabilities are unchanged; no market-data model training, allocations, strategy evaluation or P&L was run. Local derived evidence is not approved for public raw-data redistribution.
