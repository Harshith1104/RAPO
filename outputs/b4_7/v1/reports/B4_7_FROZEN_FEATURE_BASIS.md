# B4.7 — independently inspected frozen feature basis

**Arithmetic established; whole-history economic provenance not independently certified.** Actual training uses `rama_rank.data.prepare`→`FreeSourceStore`→the v2 screened exchange-derived tejhq close-price-return panel. The separately downloaded back-adjusted reference panel is not used. These are exploratory unadjusted-close price returns with quality/action masks, not dividend-adjusted or dividend-inclusive total returns. Merely naming a column Close is not the evidence: original values, saved screened returns, producer arithmetic and official sample closes were checked.

All40×1733 session grids were reconstructed from original normalized OHLC/ISIN/previous-close data and archived actions using the unchanged screen. All masks match; maximum admitted-return error is0.0 for every stock. Saved36-column Ridge input returns match exactly. This is source/processing reproduction, not a new historical forecasting experiment. Source snapshot/action completeness, historical publication vintage and entire unit continuity remain unverified independently; no global VERIFIED_RAW_PRICE_RETURN capability was issued.

## Actual training-source / official NSE / archived Upstox values

| Stock | Session | Training close | NSE close | Upstox close | Upstox/training |
|---|---|---|---|---|---|
| HDFCBANK | 2023-06-15 | 1582.05 | 1582.05 | 791.0 | 0.4999841977 |
| HDFCBANK | 2023-01-16 | 1585.3 | 1585.3 | 792.6 | 0.4999684602 |
| ICICIBANK | 2023-06-15 | 926.6 | 926.6 | 926.6 | 1.0000000000 |
| ICICIBANK | 2023-01-16 | 865.25 | 865.25 | 865.25 | 1.0000000000 |
| INFY | 2023-06-15 | 1286.8 | 1286.8 | 1286.8 | 1.0000000000 |
| INFY | 2023-01-16 | 1525.5 | 1525.5 | 1525.5 | 1.0000000000 |
| TCS | 2023-06-15 | 3216.3 | 3216.3 | 3216.3 | 1.0000000000 |
| TCS | 2023-01-16 | 3334.05 | 3334.05 | 3334.05 | 1.0000000000 |


Eight archived provider comparisons across four securities and two isolated2023 dates do not certify complete return intervals. Training-source values match NSE in these samples, including HDFCBANK; archived Upstox HDFCBANK is near half-scale. Separately, this phase re-opened both original NSE ZIPs, reverified their SHA-256 and ZIP integrity, and freshly compared all five requested EQ securities: **10/10 training-source closes match NSE exactly**, including RELIANCE2444.10 on January16 and2552.55 on June15. See [fresh original-ZIP recheck](outputs/b4_7/v1/nse_sample_recheck.json). Constant positive scaling cancels in a price return; scale transitions do not. Do not infer a complete dividend-adjustment convention from agreement or constant scaling.

The two original ZIP hashes remain `0e6647522a43a0401bb9480e178b94e3d2bf24805011de2dd108e4a54fcabcf3` and `872d0bbc89f2575cbafd5f1fc082113228f5487ec4e0c3f8f613c34bb38479f4`.

## Actual archived provider overlap with training-era returns

| Stock | Joint screened returns | Maximum absolute difference | Mean absolute difference |
|---|---|---|---|
| ICICIBANK | 1695 | 3.60962051846e-05 | 8.77931442566e-07 |
| INFY | 1676 | 1.14260414132e-05 | 1.14666974051e-06 |
| TCS | 1639 | 4.61275889108e-06 | 3.77815083519e-07 |


All5010 matched returns are within the existing5bps exploratory comparison tolerance, not an independence certificate. These are genuine archived2017–2023 provider observations, distinct from the new2026 panel. The exact training/new2026 overlap is0 sessions. Auxiliary2026 comparisons remain in the unchanged [B4.6 reconciliation](outputs/b4_6/v2/overlap_reconciliation.json).

## Frozen features and transformations

| Ordered feature | Definition |
|---|---|
| ret1 | last screened decimal return |
| ret5 | compound5; all5 required |
| momentum20 | compound20; all20 required |
| logsum60 | log1p sum60 slots, minimum50 |
| vol20 | sample return SD20, minimum15 |
| vol60 | sample return SD60, minimum50 |
| downside20 | RMS negative returns20, minimum15 |
| beta60 | cov(stock,basket)60 minimum50 / basket variance60 |
| relative20 | stock20 return minus basket20 return |
| momentum_rank | cross-sectional percentile of momentum20 |
| volatility_rank | cross-sectional percentile of vol20 |
| market20 | compound20 equal-weight basket; >=15 stock returns per session |
| market_vol20 | basket SD20, full20 |
| breadth | positive stock returns / observed stock returns |
| dispersion | cross-sectional sample return SD |


All features shift once. Decimal daily-derived returns and dimensionless rank/beta/proportion units are preserved; vol means return volatility, not trading volume. The original cross-section remains36, never40 by convenience. Frozen training2017-07-21..2020-11-13; Ridge alpha100. Training-only medians, missing-indicator positions, standardization means/scales, coefficients and intercept are stored unchanged in [the machine audit](outputs/b4_7/v1/training_basis.json). No new preprocessing fit.

Current2026 diagnostics reuse all original screening tests; current ISIN is only an observation key and provider previous-close is unavailable, so those diagnostics cannot establish independent identity/previous-close semantics. TCS/HCLTECH fail recent rolling masks; other numerical vectors are not semantically certified. Model artifact hash `60575d38a59b9146f96250800518c58138e07c2ab3c904a11396a8c7f976ece4`; original model file SHA-256 `e4e785284479ef8774b148ab28450286f63fe098a9bbc35e3af38fddb2b8adc1`. No current Ridge inference ran.
