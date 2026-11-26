# B4.8 — official actions and identity review (v1)

**16 additional dividend ex-date/record-date/amount matches;1 missing-provider buyback date;1 additional partial dividend fact.** Together with the4 sealed B4.7 full dividend matches,20 dividend records now have corroborated terms. These are evidence-extraction facts, not proof of complete action coverage or total-return eligibility.

| Stock | Ex-date | Record date | INR/share | Inspected official source |
|---|---|---|---|---|
| HDFCBANK | 2026-06-19 | 2026-06-19 | 13.0 | [NSE](https://www.nseindia.com/get-quote/equity/HDFCBANK/HDFC-Bank-Limited) |
| ASIANPAINT | 2026-06-23 | 2026-06-23 | 23.0 | [NSE](https://www.nseindia.com/get-quote/equity/ASIANPAINT/Asian-Paints-Limited) |
| BAJAJ-AUTO | 2026-05-29 | 2026-05-29 | 150.0 | [NSE](https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol=BAJAJ-AUTO) |
| BRITANNIA | 2026-07-31 | 2026-07-31 | 90.5 | [NSE](https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol=BRITANNIA) |
| CIPLA | 2026-06-05 | 2026-06-05 | 13.0 | [NSE](https://www.nseindia.com/get-quote/equity/CIPLA/Cipla) |
| DIVISLAB | 2026-07-24 | 2026-07-24 | 30.0 | [NSE](https://www.nseindia.com/get-quote/equity/DIVISLAB/Divi-S-Laboratories) |
| EICHERMOT | 2026-07-31 | 2026-07-31 | 82.0 | [NSE](https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol=EICHERMOT) |
| GRASIM | 2026-08-07 | 2026-08-07 | 10.0 | [NSE](https://www.nseindia.com/get-quote/equity/GRASIM/Grasim-Industries) |
| HINDALCO | 2026-07-10 | 2026-07-10 | 5.0 | [NSE](https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol=HINDALCO) |
| ICICIBANK | 2026-08-03 | 2026-08-03 | 12.0 | [NSE](https://www.nseindia.com/get-quote/equity/ICICIBANK/ICICI-Bank-Limited) |
| INDUSINDBK | 2026-06-25 | 2026-06-26 | 1.5 | [NSE](https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol=INDUSINDBK) |
| JSWSTEEL | 2026-07-07 | 2026-07-07 | 7.1 | [NSE](https://www.nseindia.com/get-quote/equity/JSWSTEEL/JSW-Steel-Limited) |
| LT | 2026-05-22 | 2026-05-22 | 38.0 | [NSE](https://www.nseindia.com/get-quote/equity/LT/Larsen-%26-Toubro-Limited) |
| MARUTI | 2026-08-07 | 2026-08-07 | 140.0 | [NSE](https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol=MARUTI) |
| TATASTEEL | 2026-06-12 | 2026-06-12 | 4.0 | [NSE](https://www.nseindia.com/get-quote/equity/TATASTEEL/Tata-Steel-Limited) |
| TECHM | 2026-07-03 | 2026-07-03 | 36.0 | [NSE](https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol=TECHM) |


The [NSE BAJAJ-AUTO table](https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol=BAJAJ-AUTO) also lists BuyBack ex/record2026-06-24, absent from both original and fresh provider responses. The diagnostic adds the original ex/following-return exclusion. Buyback consideration/quantity was not verified; no rescaling, cash entitlement or total-return claim is made. This concrete omission defeats any assumption that this provider response is a complete non-dividend action list.

[BAJAJFINSV's April30 board filing](https://nsearchives.nseindia.com/corporate/walimbelk_30042026141823_BFSBMOUTCOMEFINAL30APRIL2026_1.pdf) supports INR1.50, including INR0.20 special centenary component, and June30 record date; ex-date remains independently unresolved. INDUSINDBK exJune25 and recordJune26 must not be conflated. Both dates were already in the archived provider payload, now officially corroborated: **not a provider correction**. TECHM INR15 exOctober23 was also already in B4.7; it becomes mask-relevant at the new cutoff, not newly reported.

There are68 canonical records overall:67 original plus the buyback;60 fall in the new190-close window (59 dividends plus buyback).20 records are fully corroborated dividends,1 supplemented official buyback date,3 partial records,44 provider-only across the full responses. Announcement dates remain provider-reported unless explicitly corroborated; unsupported official fields remain null. Current-key ISIN binding is not falsely attributed to a source table that lacks an ISIN.

## Remaining primary-cohort event notices

Values below are provider reports needing the indicated independent reconciliation, NOT newly verified entitlements.

| Stock | Exact unresolved notice |
|---|---|
| ADANIPORTS | Dividend 2026-06-12 INR7.5 (PROVIDER_ONLY) |
| AXISBANK | Dividend 2026-07-10 INR1.0 (PROVIDER_ONLY) |
| BAJAJFINSV | Dividend 2026-06-30 INR1.5 (PARTIAL_OFFICIAL_TERMS_EX_DATE_UNRESOLVED) |
| BHARTIARTL | Dividend 2026-07-24 INR24.0 (PROVIDER_ONLY) |
| HINDUNILVR | Dividend 2026-06-23 INR22.0 (PROVIDER_ONLY) |
| RELIANCE | Dividend 2026-06-05 INR6.0 (PROVIDER_ONLY) |
| SBIN | Dividend 2026-05-15 INR17.35 (PROVIDER_ONLY) |
| TECHM | Dividend 2026-10-23 INR15.0 (PROVIDER_ONLY) |


Missing cash amount alone does not block a raw-price exclusion when the effective date and source basis are supported. Here, current full date coverage remains unsupported, not a demand for dividend-inclusive returns. Cached event terms and dynamic pages saying no records do not establish a current scoped event list. Expansion events and every available source/hash are in [the full reconciliation](outputs/b4_8/v1/corporate_action_reconciliation.json) and [manual requirements](outputs/b4_8/v1/manual_evidence_requirements.json).

## Identity evidence

The fresh public Upstox master resolves40 current keys/ISINs exactly; the local October19 archive agrees on all40. Five documentary dated observations across4 stocks were reviewed: BHARTIARTL March31/August4, BAJAJFINSV July31, ADANIPORTS June30, HINDUNILVR April23. Links and exact scopes are retained in [official facts](outputs/b4_8/v1/official_facts.json). A fiscal reporting interval is not an independently effective identity interval. No complete January16..October23 chain is supported yet: **0**.

Acceptable future evidence can be a composite of dated identity anchors plus scoped listing/symbol/structural-action review; no certificate for every day or lifetime is required. BAJFINANCE, DRREDDY, KOTAKBANK and NESTLEIND remain outside the immutable36. Older discrepancies or KOTAK's January14 split are not used as lifetime bans: January14 is outside this current interval, but reintroducing excluded stocks would separately change the frozen universe.

Official web evidence is saved as labelled tool extraction with receipt hash/time; original NSE PDF/page-byte checksum is null. Never present the extraction hash as an original exchange-document hash. Three direct NSE file GETs timed out and one issuer PDF exceeded reader limits; these were not bypassed.
