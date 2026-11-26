# Stage 2.5E — source-bound sampled reconciliation

| Symbol | Session | Reference close | Vendor close | Vendor/reference OHLC factor | Price match | Volume match |
| --- | --- | --- | --- | --- | --- | --- |
| HDFCBANK | 2023-01-16 | 1585.3 | 792.6500244140625 | 0.5000000152293022 | False | False |
| ICICIBANK | 2023-01-16 | 865.25 | 865.25 | 1.0 | True | True |
| INFY | 2023-01-16 | 1525.5 | 1525.5 | 1.0 | True | True |
| RELIANCE | 2023-01-16 | 2444.1 | 1127.9517822265625 | 0.46149982675480233 | False | False |
| TCS | 2023-01-16 | 3334.05 | 3334.050048828125 | 1.0000000073226443 | True | True |
| HDFCBANK | 2023-06-15 | 1582.05 | 791.0250244140625 | 0.5 | False | False |
| ICICIBANK | 2023-06-15 | 926.6 | 926.5999755859375 | 0.9999999932987851 | True | True |
| INFY | 2023-06-15 | 1286.8 | 1286.800048828125 | 0.9999999906491837 | True | True |
| RELIANCE | 2023-06-15 | 2552.55 | 1178.00146484375 | 0.4614998442408225 | False | False |
| TCS | 2023-06-15 | 3216.3 | 3216.300048828125 | 1.0000000075228985 | True | True |

All O/H/L/C and quantities are exported in price_reconciliation.json with archive and vendor dataset hashes. Only same-date qualified observations are compared; missing vendor data cannot be substituted. Distinct ISIN/series are not silently renamed. Vendor adjusted_close and base/raw units remain separate; no inferred ratio is applied across dates and no corrected prices/volumes are manufactured.

Existing 2023 samples: ICICIBANK/INFY/TCS match all OHLC within INR .011 and exact volume. HDFCBANK's base/raw is approximately half, volume twice reference; RELIANCE's base/raw is about .46149985× with volume about 2.166848×. These remain four action-reconciliation-pending rows, not false execution-price matches.

Prior inspected action evidence is reused, not reclassified as new evidence: NSE HDFCBANK [FAOP69840](https://nsearchives.nseindia.com/content/circulars/FAOP69840.pdf) describes 2025 1:1 bonus and F&O effective date; issuer record/allotment dates differ. RELIANCE [FAOP64621](https://nsearchives.nseindia.com/content/circulars/FAOP64621.pdf) confirms 1:1 bonus effective 28-Oct-2024, explaining only .5 of the cumulative scaling; [NSE demerger communication](https://www.nseindia.com/static/resources/nse-corporate-adjustment-for-reliance-Industries-Ltd-in-nifty-indices) identifies 20-Jul-2023 special session, but residual vendor factor is not independently reconciled. TCS dividend descriptions and normalized 75/24 cash fields are recorded in prior Stage 2.5C; no full adjusted/total-return chain certified.

For missing 2017–2020 boundaries, absence of downloaded rows means no new split/bonus/dividend reconciliation success can be claimed. Candidate dates are not sufficient action evidence. No new evidenced symbol mapping or suspension status is inferred. See research/nse_price_stage25c/evidence.json for specific document dates, effective/record-date distinctions and limits.

The new panel preserves old reference values via duplicate-safe merge. Source origin remains limited user-attribution for old files; downloaded original-source evidence, if any, is separately labelled. No independent authentication, adjusted-return, fill, whole-history or profitability capability is inferred from a sampled daily OHLC row.
