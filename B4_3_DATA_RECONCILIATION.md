# B4.3 — bounded historical evidence reconciliation

The existing qualified exploratory ingress remains unchanged. Its1,733 sessions/40stocks/67,336 returns were verified through the source receipt. The new version excludes **BAJFINANCE, DRREDDY, KOTAKBANK and NESTLEIND** because current/historical identity chains remain unresolved:36stocks,60,584 screened daily returns,43,605 eligible feature rows and30,682 strict20-session labels across development history. This is a fixed-survivor experiment, not a point-in-time NSE-wide universe.

[Observed identities](outputs/b4_3/v2/observed_identity_mapping.json) preserve every original historical ISIN; [prior/current references](outputs/b4_3/v2/identity_mapping.json) are not used as symbol-only joins. For example, historical BAJFINANCE rows also contain an older ISIN than the prior/current reference pair; the entire security stays excluded. No continuity is inferred from current-key historical API responses.

Concrete additions: [price reference panel](outputs/b4_3/v2/price_reference_panel.parquet), [feature/label panel](outputs/b4_3/v2/feature_label_panel.parquet), source hashes, separate feature/label/risk/execution masks, and **3,644 complete20-session provider-corroborated chains** for ICICIBANK/INFY/TCS. This strengthens horizon-specific exploratory evidence, not independent certification. No new candle download, inverse adjustment, gap fill or old certification upgrade occurred. Known provider missing special sessions2017-10-19/2018-11-07 cannot be silently bridged. Other existing action, invalid-bar and next-interval exclusions remain missing.

| Class | Permitted evidence | B4.3 treatment |
|---|---|---|
| A | Exact source-supported sampled prices for a specified purpose | Prior official bhavcopy observations preserved; not extended to return chains |
| B | Screened analytical price intervals/features/strict labels | Exploratory forecasting and risk/target diagnostics only |
| C | Unsupported identity/action/gap/units or intended execution | Excluded labels/inputs as applicable; **all portfolio execution blocked** |

## Corporate-action investigation

[Local action references](outputs/b4_3/v2/corporate_action_review.json) identify RELIANCE2017-09-07 bonus,2020-05-13 rights and2023-07-20 demerger; HDFCBANK2019-09-19 split. They remain retrospective, potentially incomplete metadata, not a verified entitlement ledger. [NSE's July2023 announcement](https://nsearchives.nseindia.com/web/sites/default/files/2023-07/ind_prs17072023.pdf) specifically confirms the July20 demerger special session. Another exchange's historical table differs on July19; it is not substituted for the NSE effective session.

The [2019 official MSE circular](https://www.msei.in/SX-Content/Circulars/2019/August/Circular-8016.pdf) confirms HDFCBANK's two-for-one split/ex-date September19, record September20. This does **not** explain an extra half-scale in2023 by itself. Rechecking both official2023 samples gives provider/NSE close ratios.49996846 and.49998420; ICICIBANK/INFY/TCS match those exact sampled prices. [Sample hashes](outputs/b4_3/v2/price_unit_samples.json) retain both original bhavcopy SHA-256s. RELIANCE has no successful B4 provider original, so no provider sample was fabricated.

The [2025 official bonus circular](https://www.msei.in/SX-Content/Circulars/2025/August/Circular-17589.pdf) records a later HDFCBANK1:1 bonus. Back-adjustment for that event is **consistent with**, but does not prove, the provider's historical half-scale convention. This post-development document is audit context only, never a feature or extra historical validation. No double adjustment or dividend reinvestment was applied. [Bounded documentary receipts](outputs/b4_3/v2/action_source_receipts.json) distinguish captured originals from unavailable captures.

Remaining requirements for execution: contiguous authentic raw historical share units, exchange-specific dated ISIN continuity, complete action entitlements/dividends and delisted/reorganized holdings, actual subsequent-session opportunity, consistent benchmark basis, historical fees and defensible liquidity/slippage assumptions. A one-session completed-bar delay is conservative, but cannot prove historical publication vintage. Unknown actions and source revisions remain residual exploratory limitations; valid OHLC is insufficient proof of adjustment correctness.
