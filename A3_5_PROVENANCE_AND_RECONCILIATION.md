# A3.5 — provenance and reconciliation

`file_manifest.json` binds original archive/member SHA256, actual header/session, price schema, IDs, origin proof, filesystem timestamps, unknown retrieval dates and downstream permissions. `price_reconciliation.csv` has exact OHLC/volume comparison and vendor-file hashes; `price_identity_action_review.csv` adds trade counts where available, raw-alias/adjusted-reference diagnostics, action metadata hashes and availability limitations. No price normalization or inverse corporate-action reconstruction was performed.

Four 2023 sessions × five EQ stocks =20 comparisons:12 match all OHLC within existing INR0.011 tolerance and volume exactly to <0.5 share;8 differ (HDFCBANK/RELIANCE). Original source numbers are retained; float32 vendor representation is not rounded into source prices. The2026 sample has five NO_QUALIFIED_VENDOR_ROW records, not failed price matches.

| Session | Symbol | NSE close | Vendor close | Vendor / NSE OHLC scale | Vendor / NSE volume |
| --- | --- | --- | --- | --- | --- |
| 2023-06-14 | HDFCBANK | 1601.75 | 800.875000 | 0.49999999 | 2.00000000 |
| 2023-06-14 | ICICIBANK | 939.80 | 939.799988 | 0.99999999 | 1.00000000 |
| 2023-06-14 | INFY | 1300.40 | 1300.400024 | 0.99999997 | 1.00000000 |
| 2023-06-14 | RELIANCE | 2551.85 | 1177.678345 | 0.46149983 | 2.16684790 |
| 2023-06-14 | TCS | 3251.05 | 3251.050049 | 1.00000002 | 1.00000000 |
| 2023-06-15 | HDFCBANK | 1582.05 | 791.025024 | 0.50000000 | 2.00000000 |
| 2023-06-15 | ICICIBANK | 926.60 | 926.599976 | 0.99999999 | 1.00000000 |
| 2023-06-15 | INFY | 1286.80 | 1286.800049 | 0.99999999 | 1.00000000 |
| 2023-06-15 | RELIANCE | 2552.55 | 1178.001465 | 0.46149984 | 2.16684783 |
| 2023-06-15 | TCS | 3216.30 | 3216.300049 | 1.00000001 | 1.00000000 |
| 2023-06-16 | HDFCBANK | 1602.75 | 801.375000 | 0.50000000 | 2.00000000 |
| 2023-06-16 | ICICIBANK | 934.20 | 934.200012 | 1.00000000 | 1.00000000 |
| 2023-06-16 | INFY | 1291.65 | 1291.650024 | 1.00000001 | 1.00000000 |
| 2023-06-16 | RELIANCE | 2577.40 | 1189.469727 | 0.46149984 | 2.16684796 |
| 2023-06-16 | TCS | 3174.90 | 3174.899902 | 0.99999998 | 1.00000000 |

For all20 comparable observations, vendor raw_OHLC aliases equal base OHLC. Thus HDFCBANK and RELIANCE 'raw' labels cannot mean authentic exchange-traded historical units at these dates. HDFCBANK price≈0.5 and volume≈2; RELIANCE price≈0.4615 and volume≈2.16685. This corroborates prior samples, not all years or return correctness.

Existing official evidence includes [HDFCBANK bonus circular](https://nsearchives.nseindia.com/content/circulars/FAOP69840.pdf), [RELIANCE bonus circular](https://nsearchives.nseindia.com/content/circulars/FAOP64621.pdf) and [20-Jul-2023 demerger communication](https://www.nseindia.com/static/resources/nse-corporate-adjustment-for-reliance-Industries-Ltd-in-nifty-indices). These support mechanisms, not the complete vendor numerical transformation chain. F&O effective dates must not be substituted for cash record/allotment dates. RELIANCE's residual factor is unresolved. Prior evidence references/hashes are retained in `action_evidence_pointer.json`.

Two adjacent June intervals provide ten potential stock return observations, but none is certified: new endpoints lack source-bound sidecars and all intervals lack complete independent action/identity review. The vendor master flags TCS INR24 dividend on15-Jun; [issuer dividend table](https://www.tcs.com/investor-relations/stock-information) supports the declared amount/record/payment facts but does not alone establish a complete ex-date chain. Never assume absence of an event from a vendor list proves no action.

Exchange unadjusted prices, split/bonus-adjusted price returns, dividend entitlement total returns and vendor-adjusted references remain separate. Certified bridge formula is (m×P1)/P0−1 for price returns, (m×P1+d)/P0−1 for entitlement returns; neither assumes reinvestment or paid cash. No unsupported numeric return was exported. Historical publication times are unknown; next-session-close delay is a conservative convention, not independently proven vintage availability. Retrospectively read2024/25 action facts are audit evidence, not2023 features.

Reuse `RecoveryStore` on this version: old accepted exact rows load, new unproven rows reject, every non-reference capability rejects. The new panel logically quarantines unaccepted rows using a false reference-verification flag. No old gate, manifest or dataset was edited.

Version: recovery-v1, reviewed 22 October 2026. Evidence and machine-readable outputs: `outputs/nse_a3_5_data_recovery/v1/`. Existing research/capabilities are unchanged; no market-data model training, allocations, strategy evaluation or P&L was run. Local derived evidence is not approved for public raw-data redistribution.
