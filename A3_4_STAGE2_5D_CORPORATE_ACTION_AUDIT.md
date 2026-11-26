# Stage 2.5D corporate-action audit

Reuses Stage 2.5C evidence without new factor inference: research/nse_price_stage25c/evidence.json and A3_4_STAGE2_5C_PRICE_RECONCILIATION.md. Original reference OHLC and volume remain independent of vendor transformations. All four OHLC fields and volume are compared row-by-row; no constant factor is assumed outside a checked row.

ICICIBANK, INFY, TCS match base/raw prices within INR .011 and exact volume on both dates: six samples only. Their lower adjusted_close values remain analytical vendor references, not interchangeable execution prices. TCS dividend metadata 75 (8+67) on 16-Jan and 24 on 15-Jun requires complete ex-date/payment/reinvestment handling before any total-return certification. No returns are computed here.

HDFCBANK vendor OHLC is about 0.5×, volume 2× on each sample. NSE FAOP69840 verifies a later 1:1 bonus mechanism/F&O effective 26-Aug-2025, issuer records bonus record 27-Aug and allotment 28-Aug. Date semantics are not silently conflated. The older 2019 split cannot alone justify adjusting a 2023 session's traded units. Exact full vendor action chain remains pending.

RELIANCE vendor OHLC is about .46149985×, volume about 2.166848× on each sample. NSE FAOP64621 confirms 1:1 bonus effective 28-Oct-2024; only .5 of the cumulative price ratio is explained. NSE communication confirms demerger special session 20-Jul-2023; remaining ratio is NOT independently numerically reconciled. No inferred factor inversion or volume scaling creates fake raw quotes.

Action documents: [HDFC NSE circular](https://nsearchives.nseindia.com/content/circulars/FAOP69840.pdf), [RIL NSE circular](https://nsearchives.nseindia.com/content/circulars/FAOP64621.pdf), [RIL demerger](https://www.nseindia.com/static/resources/nse-corporate-adjustment-for-reliance-Industries-Ltd-in-nifty-indices). These support action facts, not intraday executable fills or an all-date normalization recipe. Vendor raw_* is demonstrably not a uniform session-price guarantee; two dates cannot establish any entire series' price basis.
