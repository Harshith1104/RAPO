# Stage 2.5E — bounded official acquisition v1

Date: 22 October 2026, Asia/Calcutta. Exact 16 dates inherited unchanged from Stage 2.5D's frozen plan; no new result-selected dates. Local checks cover root/intake original archives and verify actual bytes, not filename existence as proof. Two previously supplied files retain their Stage 2.5C pinned hashes and user-attributed origin; no independent download-authentication upgrade. The unrelated 2026 UDiFF file is outside this pilot.

New sessions acquired: **0**. Existing local sessions: 2. Verified selected reference sessions (including existing): 2. Present input sessions rejected: 0. Ordinary request failures: 2; request attempts: 2. Missing selected sessions: 14. A timeout is a request failure, NOT a corrupted or rejected archive that was never received.

| Session | Actual result | Error | Official archive URL |
| --- | --- | --- | --- |
| 2017-06-19 | ATTEMPT_FAILED_NO_VERIFIED_ARCHIVE | TimeoutError: The read operation timed out | https://nsearchives.nseindia.com/content/historical/EQUITIES/2017/JUN/cm19JUN2017bhav.csv.zip |
| 2017-06-20 | ATTEMPT_FAILED_NO_VERIFIED_ARCHIVE | TimeoutError: The read operation timed out | https://nsearchives.nseindia.com/content/historical/EQUITIES/2017/JUN/cm20JUN2017bhav.csv.zip |
| 2017-09-06 | NOT_ATTEMPTED_BOUNDED_LIMIT_OR_STOP |  | https://nsearchives.nseindia.com/content/historical/EQUITIES/2017/SEP/cm06SEP2017bhav.csv.zip |
| 2017-09-07 | NOT_ATTEMPTED_BOUNDED_LIMIT_OR_STOP |  | https://nsearchives.nseindia.com/content/historical/EQUITIES/2017/SEP/cm07SEP2017bhav.csv.zip |
| 2018-05-30 | NOT_ATTEMPTED_BOUNDED_LIMIT_OR_STOP |  | https://nsearchives.nseindia.com/content/historical/EQUITIES/2018/MAY/cm30MAY2018bhav.csv.zip |
| 2018-05-31 | NOT_ATTEMPTED_BOUNDED_LIMIT_OR_STOP |  | https://nsearchives.nseindia.com/content/historical/EQUITIES/2018/MAY/cm31MAY2018bhav.csv.zip |
| 2018-09-03 | NOT_ATTEMPTED_BOUNDED_LIMIT_OR_STOP |  | https://nsearchives.nseindia.com/content/historical/EQUITIES/2018/SEP/cm03SEP2018bhav.csv.zip |
| 2018-09-04 | NOT_ATTEMPTED_BOUNDED_LIMIT_OR_STOP |  | https://nsearchives.nseindia.com/content/historical/EQUITIES/2018/SEP/cm04SEP2018bhav.csv.zip |
| 2019-09-18 | NOT_ATTEMPTED_BOUNDED_LIMIT_OR_STOP |  | https://nsearchives.nseindia.com/content/historical/EQUITIES/2019/SEP/cm18SEP2019bhav.csv.zip |
| 2019-09-19 | NOT_ATTEMPTED_BOUNDED_LIMIT_OR_STOP |  | https://nsearchives.nseindia.com/content/historical/EQUITIES/2019/SEP/cm19SEP2019bhav.csv.zip |
| 2020-03-23 | NOT_ATTEMPTED_BOUNDED_LIMIT_OR_STOP |  | https://nsearchives.nseindia.com/content/historical/EQUITIES/2020/MAR/cm23MAR2020bhav.csv.zip |
| 2022-07-27 | NOT_ATTEMPTED_BOUNDED_LIMIT_OR_STOP |  | https://nsearchives.nseindia.com/content/historical/EQUITIES/2022/JUL/cm27JUL2022bhav.csv.zip |
| 2023-01-16 | EXISTING_LOCAL_NOT_NEW_ACQUISITION |  | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JAN/cm16JAN2023bhav.csv.zip |
| 2023-06-15 | EXISTING_LOCAL_NOT_NEW_ACQUISITION |  | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUN/cm15JUN2023bhav.csv.zip |
| 2023-07-19 | NOT_ATTEMPTED_BOUNDED_LIMIT_OR_STOP |  | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUL/cm19JUL2023bhav.csv.zip |
| 2023-07-20 | NOT_ATTEMPTED_BOUNDED_LIMIT_OR_STOP |  | https://nsearchives.nseindia.com/content/historical/EQUITIES/2023/JUL/cm20JUL2023bhav.csv.zip |

Bounded acquisition policy: at most TWO sequential ordinary official HTTPS requests, timeout 8 seconds, at least 2-second pacing between starts, no same-date retry. Stop on 401/403/429 or two consecutive failures. No cookie/agent impersonation, proxy, mirror, alternate-host fallback or access-control workaround. Original ZIPs are saved only after successful final-source/status, bounded size, ZIP CRC/parser, exact session and five-EQ checks, then in-memory and on-disk SHA256 are compared. A locally computed hash demonstrates byte integrity, not an independently published exchange signature. No claimed success based only on candidate URL. Receipts capture actual UTC start/end, final URL/status where available and errors. Receipt `status` is inherited Stage 2.5D planning metadata; `acquisition_status` records the actual outcome in this phase.

[NSE copyright](https://www.nseindia.com/static/nse-copyright), reviewed this phase, permits accurate personal/noncommercial/educational downloading with attribution; broader data policy, relevant agreements and third-party rights still apply. NSE is acknowledged as origin of its content. This does not establish bulk/commercial/redistribution rights or a legal opinion. [Official historical reports directory](https://www.nseindia.com/static/resources/historical-reports-capital-market-daily-monthly-archives) points to daily equity archives. No subscription/purchase/credentials or bulk job.

## Exact manual browser procedure

1. Open https://www.nseindia.com/all-reports#cr_equity_archives in a normal browser, or follow Archives of Daily / Monthly Reports (EQ) from the official directory.
2. Select one exact missing session from the table, choose the historical legacy Capital Market bhavcopy CSV ZIP for pre-8-Jul-2024 (not today's UDiFF or derivatives), then use the normal Download action. UI labels may change. The table supplies exact expected official archive URLs for reference; their construction is not evidence they are accessible.
3. If access denied/rate-limited/unavailable, stop. Do not change identities, scrape hidden endpoints or use mirrors. Seek official/institutional approved access if needed.
4. Keep the original downloaded ZIP unchanged, record the exact actual source/file URL and truthful download date/receipt/browser history, compute SHA256, and supply the Stage 2.5B `.provenance.json` contract with session/hash/source URL/attestation. Local mtime is not download evidence.
5. Place originals in research_data/manual_nse_bhavcopy. A future explicitly versioned import must check CRC, full headers/trading dates, exact pilot EQ+ISIN/units, duplicates and conflicts before adding rows. Completed Stage 2.5D/E outputs must not be overwritten. No execution/return capability follows from supplying a ZIP.

This run uses the unchanged Stage 2.5D read_source, provenance and atomic merge utilities plus Stage 2.5B parser/vendor comparison. Existing outputs remain hash-protected. Interrupted acquisition receipts fail closed rather than repeating requests on restart. Re-running a completed Stage 2.5E only reads its receipt; no further requests.
