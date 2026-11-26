# Stage 2.5C — two historical NSE file reconciliation v1

Audit: 22 October 2026 (Asia/Calcutta). Reused Stage 2.5B `parse` and `vendor_comparison` without modifying them. Both exact user-provided SHA256 hashes match and ZIP CRCs pass. No quote downloads or strategy runs. NSE acknowledged as the user-attributed origin; files are not cryptographically exchange-authenticated.

- `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/cm16JAN2023bhav.csv.zip`
  - SHA256 `0e6647522a43a0401bb9480e178b94e3d2bf24805011de2dd108e4a54fcabcf3`; CRC PASS, 88815 bytes.
  - Member `cm16JAN2023bhav.csv`; 2390 rows; session 2023-01-16; five unique EQ pilots with ISIN.
  - Filesystem birth: 2026-10-22 11:33:06.237430088 +0530; modification: 2026-10-22 11:33:06.389430786 +0530. These are not download evidence.
  - Columns: `SYMBOL, SERIES, OPEN, HIGH, LOW, CLOSE, LAST, PREVCLOSE, TOTTRDQTY, TOTTRDVAL, TIMESTAMP, TOTALTRADES, ISIN, ` (final empty CSV field).

- `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/cm15JUN2023bhav.csv.zip`
  - SHA256 `872d0bbc89f2575cbafd5f1fc082113228f5487ec4e0c3f8f613c34bb38479f4`; CRC PASS, 91812 bytes.
  - Member `cm15JUN2023bhav.csv`; 2436 rows; session 2023-06-15; five unique EQ pilots with ISIN.
  - Filesystem birth: 2026-10-22 11:33:46.450677167 +0530; modification: 2026-10-22 11:33:46.496677515 +0530. These are not download evidence.
  - Columns: `SYMBOL, SERIES, OPEN, HIGH, LOW, CLOSE, LAST, PREVCLOSE, TOTTRDQTY, TOTTRDVAL, TIMESTAMP, TOTALTRADES, ISIN, ` (final empty CSV field).

All rows' TIMESTAMP matches the filename session, on the existing NSE calendar. Pilots are selected only by exact SYMBOL and SERIES=EQ; duplicate/missing pilot records fail. OPEN/HIGH/LOW/CLOSE are read directly, not LAST, PREVCLOSE or adjusted values. Field mappings are the prior legacy parser contract; no new UDiFF conformance claim. `all_40_OHLC_comparisons.csv` exports every O/H/L/C value, raw alias, difference and ratio.

| Symbol | Date | NSE close | Vendor close | Vendor/NSE close | Vendor/NSE volume | OHLC match |
| --- | --- | --- | --- | --- | --- | --- |
| HDFCBANK | 2023-01-16 | 1585.30 | 792.65002441 | 0.500000015 | 2.000000000 | False |
| ICICIBANK | 2023-01-16 | 865.25 | 865.25000000 | 1.000000000 | 1.000000000 | True |
| INFY | 2023-01-16 | 1525.50 | 1525.50000000 | 1.000000000 | 1.000000000 | True |
| RELIANCE | 2023-01-16 | 2444.10 | 1127.95178223 | 0.461499850 | 2.166847955 | False |
| TCS | 2023-01-16 | 3334.05 | 3334.05004883 | 1.000000015 | 1.000000000 | True |
| HDFCBANK | 2023-06-15 | 1582.05 | 791.02502441 | 0.500000015 | 2.000000000 | False |
| ICICIBANK | 2023-06-15 | 926.60 | 926.59997559 | 0.999999974 | 1.000000000 | True |
| INFY | 2023-06-15 | 1286.80 | 1286.80004883 | 1.000000038 | 1.000000000 | True |
| RELIANCE | 2023-06-15 | 2552.55 | 1178.00146484 | 0.461499859 | 2.166847826 | False |
| TCS | 2023-06-15 | 3216.30 | 3216.30004883 | 1.000000015 | 1.000000000 | True |

Result: 6 of 10 vendor records match all four fields within INR .011 (floating-point storage tolerance), and volume exactly. All raw_* aliases equal the vendor base OHLC. HDFCBANK and RELIANCE fail unadjusted-unit comparison on BOTH dates. Therefore raw_* is a vendor naming convention, not a uniform guarantee of session-price units. ICICIBANK, INFY and TCS are locally consistent with exchange quotes only on these dates; this is not proof their whole histories are unadjusted. Vendor adjusted_close is below base close for all ten records and is kept analytically separate.

## Action evidence and limits

HDFCBANK OHLC is 0.5× reference, volume exactly 2×. [NSE FAOP69840](https://nsearchives.nseindia.com/content/circulars/FAOP69840.pdf), dated 25-Aug-2025, specifies 1:1 bonus/factor 2 with F&O ex/effective date 26-Aug-2025; [issuer allotment disclosure](https://www.hdfc.bank.in/content/dam/hdfcbankpws/in/en/personal-banking/about-us/stakeholders-information/disclosures/other-stock-exchange-disclosure/18/28aug2025-se-disclosure-allotment.pdf) confirms 1:1 actual allotment 28-Aug-2025 for record date 27-Aug-2025. These are different event-date semantics; do not silently convert the F&O effective date into a cash-market record date. The observed backward scaling is consistent with that later bonus, not the 2019 split (already effective before both samples). Boundary cash bhavcopies and the vendor's action-chain methodology are still required for full numerical causal attribution.

RELIANCE OHLC is about 0.461499× reference and volume about 2.166848×. [NSE FAOP64621](https://nsearchives.nseindia.com/content/circulars/FAOP64621.pdf) verifies 1:1 bonus, factor 2, ex/effective 28-Oct-2024. This explains only a 0.5 factor: multiplying the observed ratio by two still leaves about 0.923. [NSE demerger communication](https://www.nseindia.com/static/resources/nse-corporate-adjustment-for-reliance-Industries-Ltd-in-nifty-indices) identifies special pre-open session 20-Jul-2023. Demerger-related scaling is a plausible additional component; exact vendor factor, allocation mechanics and return chain remain unverified. No 261.85 value or full demerger conversion is asserted from an unaudited secondary clipping. No inverse factor is applied to fabricate executable prices.

TCS raw OHLC/volume matches despite dividend events. [Issuer 9-Jan-2023 disclosure](https://www.tcs.com/content/dam/tcs/pdf/discover-tcs/investor-relations/corporate-actions/2022-23/financial-results-for-quarter-ended-dec-31-2022-recommendation-interim-dividend.pdf) declares 8+67=75 INR, record 17-Jan and scheduled payment 3-Feb. The normalized vendor dividend is 75 on 16-Jan; the older action-master numeric field 8 omitted its description's extra 67. No prior master is changed. [Issuer stock-information table](https://www.tcs.com/investor-relations/stock-information) records final dividend 24 INR with record 15-Jun-2023 and actual payment 3-Jul-2023; vendor dividend is 24 on 15-Jun. Record dates alone do not establish every ex-date or every adjusted-close factor. The sampled adjusted/base close differences reflect broader vendor adjustment chains; do not add dividends to already adjusted returns or certify total returns from these two samples.

Evidence review is stored in research/nse_price_stage25c/evidence.json. Later 2024/2025 action documents are used solely for provenance forensics, not as historically available strategy features or evaluation data. All original prices, volumes and returns remain unchanged.

## Attribution, certification and next exact observations

Source attribution is the user's identification of the two files as NSE historical CM bhavcopies, bound to the supplied hashes. Official All Reports landing page and expected archive URLs are recorded, but expected URL is NOT verified download history. Actual download date, exchange publication timestamp and independent origin-chain evidence remain unknown; filesystem birth/mtime and ZIP member clocks cannot fill them. Existing rights/attribution constraints remain; no redistribution permission inferred.

Manifest grants only `hash_bound_user_supplied_NSE_reference_OHLC` to ten exact rows; the six matching rows also have explicit sampled-match capabilities. These describe evidence comparison, not simulation eligibility. Status stays PARTIALLY_VERIFIED because original download authentication and complete action/publication chains are incomplete. No generic execution_price, analytical_return, total_return or whole-period capability. The new reference-only loader reparses ZIP bytes and rechecks pinned hashes; old strict loaders and all prior manifests remain untouched.

Additional original cash bhavcopies needed (not fetched):

- 2023-01-13 and 2023-01-17: bracket TCS January dividend around supplied 16-Jan; reconcile cum/ex and PREVCLOSE without converting a price drop into a cash entitlement.
- 2023-06-14 and 2023-06-16: bracket TCS June event around supplied 15-Jun.
- 2023-07-19 and 2023-07-20: RELIANCE demerger boundary and special-session prices; require associated security/action masters and entitlement evidence.
- 2024-10-25 and 2024-10-28: RELIANCE last trading session before and effective session of verified 1:1 bonus.
- 2025-08-25, 2025-08-26 and 2025-08-27: distinguish HDFCBANK cash boundary, NSE F&O effective date and issuer record date; obtain relevant cash circular too.

These boundary checks would improve attribution only; certifying 2017–2023 would still require every needed session, action, identity, unit, availability and fill-model gate. Two sampled dates never certify the entire dataset.
