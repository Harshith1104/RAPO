# B4.7 — corporate-action reconciliation

**67 provider records reviewed:66 dividends and1 split.** The historical190-close diagnostic window2026-01-14..2026-10-22 contains58 dividend records and the KOTAKBANK split.64 of the66 full-response dividends are ordinary Interim/Final;2 are explicitly Special (NESTLEIND and TCS). Current190-slot window is2026-01-16..2026-10-23. The original minimal127-close view contained46 action records; these counts concern different scopes, not missing events.

Every event's observed ISIN/key, ex-date, provider announcement date, record date, amount, currency/units as parsed from its literal terms, source URL, response SHA-256, retrieval timestamp, independent verification status and feature treatment are in [the full event audit](outputs/b4_7/v1/corporate_actions.json). No missing amount/ex-date explains the blanket rejection. Provider announcement dates remain **unverified publication evidence**, even where a nearby issuer board date exists. Returned events are not proof of complete event absence elsewhere.

## Focused independent primary-source review

TCS ex-dates2026-05-25,07-15,10-14 and amounts INR31,12,12 per share agree between the [official NSE action table](https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol=TCS) and [issuer dividend table](https://www.tcs.com/investor-relations/dividend-payment-details). The issuer also identifies separate INR11 interim and INR46 special entitlements with record date2026-01-17. That page establishes amount/record, **not** the January16 ex-date; it does not independently validate provider announcement dates. Payment dates are not ex-dates and a scheduled October30 payment was not treated as already received.

INFY INR25 and2026-06-10 ex/record dates agree between [NSE's CM action table](https://www.nseindia.com/companies-listing/corporate-filings-actions?symbol=INFY&tabIndex=equity) and the [issuer's tax/dividend communication](https://www.infosys.com/investors/shareholder-services/dividend-tax.html). The issuer distinguishes April23 board recommendation from June10 record date and shareholder approval; no historical publication clock was invented.

HDFCBANK's [April18 issuer filing hosted by NSE](https://nsearchives.nseindia.com/corporate/HDFCBANK_18042026150823_SEResultOutcome18042026.pdf) corroborates INR13 per share and June19 record date. It also describes an earlier bonus-adjusted special cash payment, illustrating why share units matter. The filing alone is not an ex-date source; provider June19 ex-date remains uncorroborated in this bounded audit.

Thus **4 dividend records independently corroborated for ex-date/amount/record;3 partially corroborated for amount/record;59 remaining provider-only dividends**. This is not66 reconciled dividends, complete coverage, or verified total-return inputs. No new bulk provider requests.

The [Upstox action documentation](https://upstox.com/developer/api-documentation/get-corporate-actions/) describes amounts, ex-dates and other event fields, but no complete-absence guarantee was found. The [daily candle documentation](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/) specifies OHLCV/timestamps; a universal dividend-adjustment promise was not found. This is a scoped documentation finding, not proof of raw basis.

Official pages were inspected through web extraction. [Reviewed facts](outputs/b4_7/v1/official_review.json) have their own fact hash and review timestamp; original-source-byte SHA-256 is null. Do not relabel that fact hash as an NSE PDF checksum or historical publication time.

## Window events and decisions

| Stock | Provider ex-date | Type | INR/share or split ratio | Independent status |
|---|---|---|---|---|
| ICICIBANK | 2026-08-03 | Final | 12.0 | PROVIDER_REPORTED_ONLY |
| INFY | 2026-06-10 | Final | 25.0 | EX_AMOUNT_RECORD_CORROBORATED |
| ADANIPORTS | 2026-06-12 | Final | 7.5 | PROVIDER_REPORTED_ONLY |
| APOLLOHOSP | 2026-08-14 | Final | 10.0 | PROVIDER_REPORTED_ONLY |
| APOLLOHOSP | 2026-02-16 | Interim | 10.0 | PROVIDER_REPORTED_ONLY |
| ASIANPAINT | 2026-06-23 | Final | 23.0 | PROVIDER_REPORTED_ONLY |
| AXISBANK | 2026-07-10 | Final | 1.0 | PROVIDER_REPORTED_ONLY |
| BAJAJ-AUTO | 2026-05-29 | Final | 150.0 | PROVIDER_REPORTED_ONLY |
| BAJAJFINSV | 2026-06-30 | Final | 1.5 | PROVIDER_REPORTED_ONLY |
| BAJFINANCE | 2026-06-30 | Final | 6.0 | PROVIDER_REPORTED_ONLY |
| BHARTIARTL | 2026-07-24 | Final | 24.0 | PROVIDER_REPORTED_ONLY |
| BRITANNIA | 2026-07-31 | Final | 90.5 | PROVIDER_REPORTED_ONLY |
| CIPLA | 2026-06-05 | Final | 13.0 | PROVIDER_REPORTED_ONLY |
| COALINDIA | 2026-09-04 | Final | 5.25 | PROVIDER_REPORTED_ONLY |
| COALINDIA | 2026-07-31 | Interim | 5.5 | PROVIDER_REPORTED_ONLY |
| COALINDIA | 2026-02-18 | Interim | 5.5 | PROVIDER_REPORTED_ONLY |
| DIVISLAB | 2026-07-24 | Final | 30.0 | PROVIDER_REPORTED_ONLY |
| DRREDDY | 2026-07-10 | Final | 8.0 | PROVIDER_REPORTED_ONLY |
| EICHERMOT | 2026-07-31 | Final | 82.0 | PROVIDER_REPORTED_ONLY |
| GRASIM | 2026-08-07 | Final | 10.0 | PROVIDER_REPORTED_ONLY |
| HCLTECH | 2026-10-16 | Interim | 12.0 | PROVIDER_REPORTED_ONLY |
| HCLTECH | 2026-07-17 | Interim | 12.0 | PROVIDER_REPORTED_ONLY |
| HCLTECH | 2026-04-24 | Interim | 24.0 | PROVIDER_REPORTED_ONLY |
| HCLTECH | 2026-01-16 | Interim | 12.0 | PROVIDER_REPORTED_ONLY |
| HDFCBANK | 2026-06-19 | Final | 13.0 | AMOUNT_RECORD_ONLY_EX_DATE_NOT_INDEPENDENTLY_ESTABLISHED |
| HINDALCO | 2026-07-10 | Final | 5.0 | PROVIDER_REPORTED_ONLY |
| HINDUNILVR | 2026-06-23 | Final | 22.0 | PROVIDER_REPORTED_ONLY |
| INDUSINDBK | 2026-06-25 | Final | 1.5 | PROVIDER_REPORTED_ONLY |
| ITC | 2026-05-27 | Final | 8.0 | PROVIDER_REPORTED_ONLY |
| ITC | 2026-02-04 | Interim | 6.5 | PROVIDER_REPORTED_ONLY |
| JSWSTEEL | 2026-07-07 | Final | 7.1 | PROVIDER_REPORTED_ONLY |
| KOTAKBANK | 2026-07-17 | Final | 0.65 | PROVIDER_REPORTED_ONLY |
| KOTAKBANK | 2026-01-14 | Split | 1:5 | PROVIDER_REPORTED_ONLY |
| LT | 2026-05-22 | Final | 38.0 | PROVIDER_REPORTED_ONLY |
| MARUTI | 2026-08-07 | Final | 140.0 | PROVIDER_REPORTED_ONLY |
| NESTLEIND | 2026-07-10 | Final | 5.0 | PROVIDER_REPORTED_ONLY |
| NESTLEIND | 2026-07-10 | Special | 2.0 | PROVIDER_REPORTED_ONLY |
| NESTLEIND | 2026-02-06 | Interim | 7.0 | PROVIDER_REPORTED_ONLY |
| NTPC | 2026-09-02 | Final | 3.5 | PROVIDER_REPORTED_ONLY |
| NTPC | 2026-02-06 | Interim | 2.75 | PROVIDER_REPORTED_ONLY |
| ONGC | 2026-09-04 | Final | 1.0 | PROVIDER_REPORTED_ONLY |
| ONGC | 2026-02-18 | Interim | 6.25 | PROVIDER_REPORTED_ONLY |
| POWERGRID | 2026-08-13 | Final | 1.25 | PROVIDER_REPORTED_ONLY |
| POWERGRID | 2026-02-09 | Interim | 3.25 | PROVIDER_REPORTED_ONLY |
| RELIANCE | 2026-06-05 | Final | 6.0 | PROVIDER_REPORTED_ONLY |
| SBIN | 2026-05-15 | Final | 17.35 | PROVIDER_REPORTED_ONLY |
| SUNPHARMA | 2026-07-07 | Final | 5.0 | PROVIDER_REPORTED_ONLY |
| SUNPHARMA | 2026-02-05 | Interim | 11.0 | PROVIDER_REPORTED_ONLY |
| TATASTEEL | 2026-06-12 | Final | 4.0 | PROVIDER_REPORTED_ONLY |
| TCS | 2026-10-14 | Interim | 12.0 | EX_AMOUNT_RECORD_CORROBORATED |
| TCS | 2026-07-15 | Interim | 12.0 | EX_AMOUNT_RECORD_CORROBORATED |
| TCS | 2026-05-25 | Final | 31.0 | EX_AMOUNT_RECORD_CORROBORATED |
| TCS | 2026-01-16 | Interim | 11.0 | AMOUNT_RECORD_ONLY_EX_DATE_NOT_INDEPENDENTLY_ESTABLISHED |
| TCS | 2026-01-16 | Special | 46.0 | AMOUNT_RECORD_ONLY_EX_DATE_NOT_INDEPENDENTLY_ESTABLISHED |
| TECHM | 2026-07-03 | Final | 36.0 | PROVIDER_REPORTED_ONLY |
| TITAN | 2026-07-09 | Final | 15.0 | PROVIDER_REPORTED_ONLY |
| ULTRACEMCO | 2026-07-30 | Final | 240.0 | PROVIDER_REPORTED_ONLY |
| WIPRO | 2026-07-27 | Interim | 2.0 | PROVIDER_REPORTED_ONLY |
| WIPRO | 2026-01-27 | Interim | 6.0 | PROVIDER_REPORTED_ONLY |


No cash was added to any actual feature. Every observed event retains the original ex-date/following-return mask. Special cash entitlements, the KOTAK1:5 split, four unresolved ISIN chains, rights/demerger uncertainties and unknown provider basis are not resolved by deleting dividend records. Classification is reconciliation-required for complex/special windows and price-basis-unknown otherwise. Verified raw/adjusted/total-return classifications exist in the mathematical interface, but are not granted to these real histories.
