# Historical price-provenance remediation plan

Status: **historical execution remains blocked**. Predictive return analysis
does not satisfy this separate price/quantity qualification gate.

## Verified access routes and bounded check

NSE lists historical security-wise price/volume archives and daily reports.
Its reports page distinguishes corporate-action-adjusted 52-week values from
unadjusted bhavcopy prices. The exact field convention still needs verification
for any selected legacy or UDiFF file layout.
[Historical reports](https://www.nseindia.com/static/resources/historical-reports-capital-market-daily-monthly-archives),
[NSE reports](https://www.nseindia.com/all-reports).

NSE's policy covers historical/corporate data and documents research access
conditions. Public download availability does not establish unrestricted reuse
or redistribution. Academic access should follow the applicable data basket,
permission documentation and research agreement.
[NSE policy](https://www.nseindia.com/static/market-data/nse-data-policy),
[research data list](https://nsearchives.nseindia.com/web/sites/default/files/inline-files/Data%20list%20under%20NSE%20Data%20Sharing%20Policy%20for%20Research%20and%20Analysis_20250728.pdf).

Exactly two bounded requests were attempted for official TATASTEEL split
verification: the NSE bhavcopies of 2022-07-27 and 2022-07-28. Both timed out;
neither file nor quote was verified. There were no retries, access-control
workarounds, bulk downloads, credential requests or purchases. The attempt URLs,
errors and scope are preserved in
`outputs/nse_a3_4_stage1/provenance_bounded_check/receipt.json`.

## Proposed qualification process

1. Record permitted research usage, source URL, download time, exact bytes/hash,
   exchange segment, file version and security identifiers. Preserve originals.
2. Verify OHLC, traded volume, value/turnover and applicable units in the official
   layout. Match symbol, EQ series, ISIN and known historical symbol changes.
3. Reconcile ordinary adjacent dates first. Then test both sides of TATASTEEL's
   July 2022 split, one known HCLTECH dividend date, and the BHARTIARTL rights /
   RELIANCE demerger dates flagged by the return audit.
4. Obtain effective-date official action terms, ex-/record/payment dates,
   pre-/post-action share units, cash entitlements and fractional-share rules.
   Do not infer them merely from adjusted-close ratios or upstream text labels.
5. Compare each supplied OHLC/volume series with independent official records.
   Identify whether historical prices, share volumes or both were retrospectively
   scaled. Verify any transformation across multiple unrelated instruments and
   dates; a two-day match cannot qualify nine years and forty stocks.
6. For dividends, reconcile adjusted return arithmetic separately from actual
   cash payment/receivable accounting. For rights/demergers, establish entitlement
   values or keep affected intervals rejected.
7. Bind accepted price/quantity evidence to dataset hashes and dates through the
   A3.4.1 gate. Validate cash, shares, actions and marks before any realistic
   simulation. Do not reverse-adjust blindly or silently unblock legacy engines.

If official access needs institutional/faculty support, the user should arrange
the documented research access request and provide approved files/permissions.
The existing source's noncommercial research licence and attribution are retained;
it is not a substitute for independent exchange-price verification.
