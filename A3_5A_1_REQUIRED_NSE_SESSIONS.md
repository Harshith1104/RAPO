# A3.5A.1 — exact bounded adjacent-session acquisition plan

16 consecutive NSE sessions from 8–30 June 2023, giving 15 possible one-session intervals and 75 five-stock observations. Only 15-Jun's original ZIP exists; 15 additional archives are required. Original 16-Jan-2023 file remains preserved but does not substitute for any June endpoint.

| Trading session | Original archive | Current evidence | Candidate official URL |
| --- | --- | --- | --- |
| 2023-06-08 | cm08JUN2023bhav.csv.zip | MISSING_ORIGINAL_ARCHIVE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm08JUN2023bhav.csv.zip |
| 2023-06-09 | cm09JUN2023bhav.csv.zip | MISSING_ORIGINAL_ARCHIVE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm09JUN2023bhav.csv.zip |
| 2023-06-12 | cm12JUN2023bhav.csv.zip | MISSING_ORIGINAL_ARCHIVE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm12JUN2023bhav.csv.zip |
| 2023-06-13 | cm13JUN2023bhav.csv.zip | MISSING_ORIGINAL_ARCHIVE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm13JUN2023bhav.csv.zip |
| 2023-06-14 | cm14JUN2023bhav.csv.zip | MISSING_ORIGINAL_ARCHIVE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm14JUN2023bhav.csv.zip |
| 2023-06-15 | cm15JUN2023bhav.csv.zip | EXISTING_HASH_VERIFIED_REFERENCE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm15JUN2023bhav.csv.zip |
| 2023-06-16 | cm16JUN2023bhav.csv.zip | MISSING_ORIGINAL_ARCHIVE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm16JUN2023bhav.csv.zip |
| 2023-06-19 | cm19JUN2023bhav.csv.zip | MISSING_ORIGINAL_ARCHIVE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm19JUN2023bhav.csv.zip |
| 2023-06-20 | cm20JUN2023bhav.csv.zip | MISSING_ORIGINAL_ARCHIVE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm20JUN2023bhav.csv.zip |
| 2023-06-21 | cm21JUN2023bhav.csv.zip | MISSING_ORIGINAL_ARCHIVE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm21JUN2023bhav.csv.zip |
| 2023-06-22 | cm22JUN2023bhav.csv.zip | MISSING_ORIGINAL_ARCHIVE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm22JUN2023bhav.csv.zip |
| 2023-06-23 | cm23JUN2023bhav.csv.zip | MISSING_ORIGINAL_ARCHIVE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm23JUN2023bhav.csv.zip |
| 2023-06-26 | cm26JUN2023bhav.csv.zip | MISSING_ORIGINAL_ARCHIVE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm26JUN2023bhav.csv.zip |
| 2023-06-27 | cm27JUN2023bhav.csv.zip | MISSING_ORIGINAL_ARCHIVE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm27JUN2023bhav.csv.zip |
| 2023-06-28 | cm28JUN2023bhav.csv.zip | MISSING_ORIGINAL_ARCHIVE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm28JUN2023bhav.csv.zip |
| 2023-06-30 | cm30JUN2023bhav.csv.zip | MISSING_ORIGINAL_ARCHIVE | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm30JUN2023bhav.csv.zip |

Holiday validation: [NSE Clearing CMPT57296, 27-Jun-2023](https://nsearchives.nseindia.com/content/circulars/CMPT57296.pdf) explicitly cross-refers NSE CMTR57285 and revises Bakri Id holiday from 28-Jun to 29-Jun. The canonical NSE calendar agrees: 28-Jun included, 29-Jun excluded; weekend sessions excluded. Direct CMTR57285 PDF was not accessible through the browsing tool; no claim of having downloaded that document. These retrospectively verified calendar facts are not a claim they were known before the holiday change announcement.

Manual procedure: use https://www.nseindia.com/all-reports#cr_equity_archives or the official historical daily reports directory, select each exact missing date and legacy CM bhavcopy CSV ZIP (EQ cash, not derivatives/current UDiFF), retain original bytes, exact actual download URL/date/receipt and SHA256. Candidate archive URLs are NOT evidence of accessibility. If ordinary access is blocked, stop; no mirror, cookie/proxy bypass, paid purchase or repeated automatic download. This phase makes no quote requests. NSE attribution and existing educational/noncommercial usage restrictions remain.

Use existing `<filename>.provenance.json` contract for new files: exact source URL, truthful download_date, trading_session, original sha256, downloader identity and unmodified-official-source attestation. Do not infer download time from mtime. Supply complete official action history and symbol/series/ISIN masters for all five names over the interval, plus supporting issuer/exchange event notices (especially TCS dividend). Actual source files are needed, not just public links.

This pilot alone cannot unblock A3.5A historical evaluation: at most 15 returns per name is below 126 observed training returns, and signal models additionally need their warm-up history, completed calibration labels, decision/forecast session separation and matched eligible universe. Historical 2021–2023 comparison would need a much longer qualified development history (initial 2017–2020 and later folds), not a 16-session toy replacement. Future gate review must test each model's actual count, feature coverage and timing. No new seven-year acquisition is authorized here.
