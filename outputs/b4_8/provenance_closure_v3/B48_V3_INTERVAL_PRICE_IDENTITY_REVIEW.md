# B4.8 V3 — Interval price-basis and identity review

**The combined evidence supports current-window prospective research input compatibility for all sixteen priority stocks. This is neither a daily raw-price certificate nor independently certified adjusted/total returns.** Review interval:2026-01-16 through2026-10-23. There are190 close endpoints and189 within-window daily return intervals; the return crossing the January16 boundary is explicitly excluded.

| Stock | ISIN | Anchors | Events | Returns | Identity | Basis |
| --- | --- | --- | --- | --- | --- | --- |
| INFY | INE009A01021 | 3/3 | 1 | 187 | True | True |
| HDFCBANK | INE040A01034 | 3/3 | 1 | 187 | True | True |
| ASIANPAINT | INE021A01026 | 3/3 | 1 | 187 | True | True |
| BAJAJ-AUTO | INE917I01010 | 3/3 | 2 | 185 | True | True |
| BRITANNIA | INE216A01030 | 3/3 | 1 | 187 | True | True |
| CIPLA | INE059A01026 | 3/3 | 1 | 187 | True | True |
| DIVISLAB | INE361B01024 | 3/3 | 1 | 187 | True | True |
| EICHERMOT | INE066A01021 | 3/3 | 1 | 187 | True | True |
| GRASIM | INE047A01021 | 3/3 | 1 | 187 | True | True |
| HINDALCO | INE038A01020 | 3/3 | 1 | 187 | True | True |
| ICICIBANK | INE090A01021 | 3/3 | 1 | 187 | True | True |
| INDUSINDBK | INE095A01012 | 3/3 | 1 | 187 | True | True |
| JSWSTEEL | INE019A01038 | 3/3 | 1 | 187 | True | True |
| LT | INE018A01030 | 3/3 | 1 | 187 | True | True |
| MARUTI | INE585B01010 | 3/3 | 1 | 187 | True | True |
| TATASTEEL | INE081A01020 | 3/3 | 1 | 187 | True | True |


The documented composite conclusion uses ALL of the following, not three price points alone:

1. Independently authenticated dated NSE masters at January16, October19 and October23; exact EQ/ISIN continuity; stable exchange security ID, face-value encoding and lot size across those anchors; current equity-list binding; authenticated company/symbol-change lists reviewed for in-window changes. None requires a fictitious daily identity certificate. Issued capital is not assumed constant merely because identity is stable.
2. A newly scope-verified all-purpose action export across the actual window, reconciled against provider/issuer records, including the provider-omitted Bajaj buyback. No unsupported split, bonus, rights, demerger or other structural event is silently repaired. An unknown action or identity change fails the separate review.
3. Original hash-bound Upstox candle observations/receipts and instrument keys, plus all48 fixed-cohort OHLC/ISIN comparisons matching the three independent NSE sessions. Overall116/116 available stock-session OHLC tuples match exactly; four current provider observations are missing, not conflicting prices. Sample matches establish actual units at those dates, not every unsampled value.
4. The entire consumed history is checked using the original quality/action screening arithmetic: finite positive OHLC, ordering, integral positive volume, unchanged instrument keys, no unexplained extreme return, no five-day suspicious flat run or identity transition. No unexplained integrity trigger occurs in the fixed16; valid masked returns are185 or187 in the latest189, above126. No forward filling or price adjustment is fabricated.
5. Frozen training producer/code review establishes **unadjusted-close screened PRICE returns**, not dividend-inclusive total returns. Every known action effective date and following return remains excluded. Current close prices and action masks are compatible with that definition; dividends are not reinvested, buybacks do not inject cash, and neither the vendor adjusted reference panel nor an inverse adjustment factor is used.
6. Actual observation/verification/review availability precedes the new preview. October23 close was observed in two stable completed provider snapshots in the sealed B48 receipts. New source review completes on October24 before the proposed October26 signal session opens. No historical publication timestamp or old original download time is invented.

HDFCBANK and RELIANCE historical problems remain real. [Stage2.5C](../../../A3_4_STAGE2_5C_PRICE_RECONCILIATION.md) showed adjusted vendor raw aliases on isolated2023 dates; [B47 frozen-basis review](../../../B4_7_FROZEN_FEATURE_BASIS.md) separately found archived Upstox HDFCBANK2023 close near half scale while the actual training-source samples match NSE. Those different sources/periods are not conflated. For the2026 window, all three HDFCBANK and RELIANCE OHLC anchors match unadjusted NSE units, authenticated actions contain no unresolved in-window structural transition, and return-quality checks show no unexplained break. Older2024/2025 actions are not an automatic lifetime ban or proof of2026 mismatch. Constant positive scaling cancels in a price return; transitions do not. No claim is made that three anchors establish the provider's full historical dividend-adjustment methodology.

Provider previous-close values are unavailable in the normalized candles, so an independent daily previous-close reconciliation is **not** claimed; sampled official previous-close fields remain audit context only. No day-by-day official close panel or historic publication vintage was obtained. Undisclosed/misclassified events, unsampled price errors, survivorship/retrospective training bias and future data revisions remain limitations. The conclusion is an explicit, rebuttable composite agent review under the V3 instruction, not an external auditor/exchange attestation and not certainty that every price is exact.

The same evidence-only rule was applied to all40, not changed to achieve a stock count:40 supported identity intervals,36 price-basis-compatible complete current histories,40 scoped action reviews. The four missing current histories are unresolved for consumed-current-price support, not alleged adjustment conflicts. Full facts, references, masks, trigger counts and typed interval records are in [interval_price_identity_review.json](interval_price_identity_review.json). No original gate/source file or old review was modified.
