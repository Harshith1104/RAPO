# B4.8 — price-basis compatibility (v1)

**0 supported full-window basis intervals; no guessed adjustments.** The original `rama_rank.data.prepare`→`FreeSourceStore` producer uses the screened v2 exchange-derived tejhq close panel, not the separate back-adjusted reference. Arithmetic is close/previous-close−1 with the original quality and ex/following-return masks. It is exploratory unadjusted-close price-return semantics, NOT dividend-inclusive total return.

B4.7's preserved exact reconstruction covers all40×1733 training-session grids and the saved36-column return input. Original model feature order, code, training-only imputation/indicators/scales and coefficient artifact are unchanged; [new hash check](outputs/b4_8/v1/model_hash_check.json) binds them again. No training-era close is assumed available in2026: exact new-window/training-source overlap is0 sessions.

The two original2023 NSE ZIPs retain hashes `0e6647522a43a0401bb9480e178b94e3d2bf24805011de2dd108e4a54fcabcf3` and `872d0bbc89f2575cbafd5f1fc082113228f5487ec4e0c3f8f613c34bb38479f4`. Existing exact sampled training-source closes match NSE; archived Upstox HDFCBANK/training ratios are0.4999684602 and0.4999841977. This establishes sampled half-scale mismatch, not the date/cause of every adjustment. Constant scale cancels in returns; a scale transition does not. No factor was guessed or applied.

The preserved training-era ICICIBANK/INFY/TCS overlap contains5,010 jointly screened daily returns, all within the existing5bps comparison tolerance. That supports arithmetic similarity in those observations, not independent current-window certification. See [sealed training basis](outputs/b4_7/v1/training_basis.json). RELIANCE's older rights/demerger/bonus problems remain disclosed, but are outside the2026 feature interval and do not justify a lifetime ban. Its June5 current-window dividend still needs official reconciliation.

## New local price/ISIN anchor

The original October19 UDiFF ZIP hash is `f0a2e9bf7cb185bb112704355772d2954d662abee3d7295414aabc26d6ecfbde`. ZIP integrity, actual2026-10-19 date, EQ rows and40 ISINs were checked. **40/40 OHLC comparisons match exactly; ratio1.0 and maximum absolute difference0.0**, including HDFCBANK. No synthetic data entered this comparison.

However, its prior Stage2.5B amendment explicitly leaves independent download provenance unresolved. User-attributed official All Reports origin and filesystem timestamps are not independently observed download evidence. That inherited restriction is retained. Even independently proven origin for this one date would not establish every price interval's adjustment convention. [Comparison receipt](outputs/b4_8/v1/price_anchor_comparison.json) keeps `certification_upgrade=false` per observation.

The bounded fresh overlapping October13..23 provider snapshots reproduce all existing overlapping bars exactly:0 revisions,36 additional October23 bars. All40 numerical histories have182–187 valid returns in189 slots under the original masks; this is not40 independently qualified returns series. No extreme jump or structural OHLC check is treated as proof of correct adjustment.

## Exact remaining evidence, not full execution certification

Obtain original official January16 and October23 bhavcopies with actual source receipts; then review scoped provider adjustment semantics, independent anchors, structural-action transitions and identity over January16..October23. Additional action-adjacent anchors may be needed if a discontinuity is suspected. Two anchors alone confer no automatic whole-window permission. A documented, composite analyst-reviewed interval conclusion is acceptable; a formal lifetime absence certificate and all190 independent daily files are not required. [Per-stock exact requirements](outputs/b4_8/v1/manual_evidence_requirements.json) identify event dates and identifiers. Do not overwrite old data, rescale by inferred factors, or retrain Ridge to hide incompatibility.
