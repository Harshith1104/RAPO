# B4.8 manual intake — evidence reconciliation (v2)

## Bhavcopies and price evidence

All3 requested sessions are PRESENT. ZIP members/dates: January16,October19,October23,2026; actual UDiFF headers,CM/NSE/STK/F1/EQ records and ISINs checked with the existing Stage2.5B parser plus all40 target validations. January16 has3,276 rows,October19has3,668,October23has3,730. Four ZIPs are intact; the newOctober19ZIP is byte-identical to the old hash `f0a2e9bf7cb185bb112704355772d2954d662abee3d7295414aabc26d6ecfbde`.

For unique sessions:40/40 January16,40/40 October19,36/36 available October23 provider OHLC values match exactly;116 matched observations,0 price/ISIN conflicts. Four immutable-universe exclusions lack a stored October23 provider bar; absence is not a price discrepancy. All16 priority stocks have3 exact OHLC/ISIN anchors (48 observations). [Full receipt](bhavcopy_validation_receipt.json). The archive origins are user-attributed, not independently byte-bound: normal NSE checks timed out twice; no source receipt was manufactured. No entire price series or return capability was upgraded.

## Identity and action files

Security master row counts33,799/38,121/38,181 for the three named snapshots. All40 target EQ keys/ISINs agree at all3 content anchors and with bhavcopies/current equity list. Related symbol/name changes for the16 are old1999–2011 events; none of these supplied change rows is inside January16..October23. This is a scoped content finding, not a lifetime identity certificate. Current equity list alone was not used to prove the interval. Source-asof provenance remains unbound for the NSE files.

The broad action export has1,856 rows,1,453 symbols and actual parsed boundsJanuary16..October23; it is not accepted merely because of its filename. Its61 expanded target-stock events contain all60 previously known in-window events, plus **WIPRO BuyBack June5** absent from the prior register. No SUNPHARMA ex-date conflict exists: the prior provider already has February5. No original action mask is removed; union masking is numerical diagnostic only. WIPRO valid returns drop185→183; all40 still exceed126 and current finite-vector count remains33.

All17 known priority-cohort events agree:

| Stock | Ex-date | Event | INR/share where applicable |
|---|---|---|---|
| LT | 2026-05-22 | Dividend | 38.0 |
| BAJAJ-AUTO | 2026-05-29 | Dividend | 150.0 |
| CIPLA | 2026-06-05 | Dividend | 13.0 |
| INFY | 2026-06-10 | Dividend | 25.0 |
| TATASTEEL | 2026-06-12 | Dividend | 4.0 |
| HDFCBANK | 2026-06-19 | Dividend | 13.0 |
| ASIANPAINT | 2026-06-23 | Dividend | 23.0 |
| BAJAJ-AUTO | 2026-06-24 | BuyBack | None |
| INDUSINDBK | 2026-06-25 | Dividend | 1.5 |
| JSWSTEEL | 2026-07-07 | Dividend | 7.1 |
| HINDALCO | 2026-07-10 | Dividend | 5.0 |
| DIVISLAB | 2026-07-24 | Dividend | 30.0 |
| BRITANNIA | 2026-07-31 | Dividend | 90.5 |
| EICHERMOT | 2026-07-31 | Dividend | 82.0 |
| ICICIBANK | 2026-08-03 | Dividend | 12.0 |
| GRASIM | 2026-08-07 | Dividend | 10.0 |
| MARUTI | 2026-08-07 | Dividend | 140.0 |


Source/export filter context is missing. Observed min/max dates, many rows and agreement of known events do not independently prove an unfiltered complete export or full coverage of every structural reorganization. CSV record dates are kept distinct from ex-dates; combined TCS entitlements are separate amounts on one mask date. Announcement dates absent from CSV remain null except separately labelled provider reports. No dividend cash, guessed share factor or total return is substituted.

## Bajaj Auto: independently authenticated improvement

All4 supplied PDFs match actual bytes retrieved from links on the [issuer's2026 buyback page](https://www.bajajauto.com/investors/share-buyback-2026). Original file hashes/URLs/GET times are in [source checks](source_verification_requests.json). Their contents establish recordJune24,maximum4,694,000 shares,INR12,000 offer,INR56,328,000,000 maximum excluding transaction costs,proportionate tender route; LoF June29,openingJuly1,closingJuly7,settlement reportedJuly14. LoF section6.3 states ISININE917I01010. Entitlement ratios17/61 reserved and17/525 general are subject to terms, not guaranteed fills or assumed shareholder participation.

The July16 post-buyback document reports4,694,000 shares bought back,423,045 valid bids and22,136,834 valid shares tendered; its English newspaper page5 was visually inspected because custom-font extraction is unreliable. July21/23 extinguishment dates are scheduled there, **not independently verified actual extinguishment**. No proceeds or P&L calculated. A standalone public-announcement PDF and later extinguishment PDF are not required downloads for this feature mask: equivalent relevant offer terms are already in the supplied documents.

The record-date letter alone does not establish an ex-date. The June24 ex-date remains supported by the sealed B4.8 official NSE action extraction and corroborated by both new local CSVs; original June24/25 exclusions are retained. [Buyback reconciliation](bajaj_buyback_reconciliation.json) separates every source and date. Bajaj Auto is not forced into inference; at most a new authenticated midwindow identity point is established.
