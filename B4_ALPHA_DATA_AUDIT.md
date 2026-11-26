# B4 — Data audit and bounded acquisition

23 October 2026 · **PARTIAL B4: predictive pilot executed; execution research blocked.** No existing certification gate is changed.

## Asset inventory and actual usable panel

Reused `FreeSourceStore` from `research/nse_direct_a35/data.py`, current ingress `outputs/nse_a3_5_direct/v2`. Its hash-bound screened panel has **1,733 sessions × 40 fixed research stocks, 67,336 admitted returns**, 2017-01-02 through 2023-12-29. Two earlier calendar corrections explain why the old v1 count 67,338 is not the current count. The B4 copy is [screened_returns.parquet](outputs/b4/v1/screened_returns.parquet); [binding](outputs/b4/v1/input_binding.json) preserves ingress/source hashes and the exact existing exploratory capability.

The panel comprises exchange-derived close-price ratios with action/identity/invalid-bar intervals and following sessions excluded. It is **not** a complete dividend-inclusive chain or executable price series. Missing observations remain missing. Research features are admitted-return sums/ranks and risk summaries, not reconstructed missing price histories. Momentum with incomplete windows is a screened-return proxy rather than an authentic compounded horizon return. Publication vintage is unverified; a one-session information delay is conservative convention, not proof of historical availability. Fixed survivor selection and retrospective quality screening can bias results.

Reused Gaussian HMM fit support/convergence checks in `nse_risk_stage2/hmm.py`, causal `forward_filter` in `nse_alpha_repair/filtering.py`, Ledoit-Wolf implementation in `nse_direct_a35/numerics.py`, and constrained MVO in `nse_mvo_stability/optimizer.py`. Existing Stage A, Stage 2 and A3.5C conclusions were read and preserved. Current B3.1 identity/status/virtual accounting remain separate; four current ISIN changes are not relinked to history.

## Official API pilot: empirically tested, not assumed

The [Analytics Token](https://upstox.com/developer/api-documentation/analytics-token/) permits defined read-only data APIs, not order placement. [V3 daily candle documentation](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/) describes daily availability from January 2000 and a decade per request; this is not a per-instrument guarantee. Existing backend-only settings were used without printing or altering the token. Exactly **10 GET requests**, paced by 0.5 seconds; no mirrors, bypass or retry loop.

Results: **4 daily files × 1,731 candles = 6,924 received candles; 5 action responses; 1 RELIANCE-history ReadError**. The failed request was not declared an acquisition. Nine originals, hashes, URLs, retrieval times and failures are in [acquisition.json](outputs/b4/v1/acquisition.json). Private originals have mode 0600; no public/raw-data endpoint was added. Personal research scope is not an assertion of redistribution, commercial rights or a complete retention licence.

Every received daily file lacks calendar sessions **2017-10-19 and 2018-11-07**; no artificial bars were inserted. Four 2023 sample dates per received stock yield 16 official-reference comparisons: **12 OHLC matches (ICICIBANK/INFY/TCS), 4 HDFCBANK mismatches**. HDFCBANK provider/NSE OHLC scale is approximately 0.5. This is direct evidence against authentic unadjusted units, not evidence that NSE prices should be rescaled. See [reconciliation](outputs/b4/v1/provider_nse_reconciliation.csv), preserving original NSE source hashes and origin acceptance flags. Only two of the four sample sessions had independently accepted origin; the others remain weaker reference evidence. Matches never certify the full series.

The [corporate-action endpoint](https://upstox.com/developer/api-documentation/get-corporate-actions/) describes per-ISIN events with effective and announcement details. Actual responses here contained **zero 2017–2023 events**: four symbols only 2026 dividends; INFY's returned events cover 2025–2026. This does not establish historical absence of splits, dividends, bonuses or reorganizations. [Qualification audit](outputs/b4/v1/provider_qualification.json).

## Exact additional evidence needed

For a bounded next execution pilot, obtain at least **126 training sessions plus a contiguous 20-session evaluation window** for at least ten uniquely identified EQ securities, with actual unadjusted open/high/low/close, session coverage and availability conventions. For the requested full study, the same chain must span the chosen 2017–2023 training/evaluation folds, not merely 20 dates. Supply historical action records (effective/announcement dates, split/bonus ratios, dividend entitlement/payment treatment, rights/demerger disposition) and ISIN continuity for every held interval. Resolve HDFCBANK's adjustment transformation, RELIANCE's missing history and reorganization chain, and the four B3.1 current-ISIN changes. Independently comparable adjusted analytical references can support prediction research but cannot silently supply historical share units.

A price-only model may explicitly exclude dividend cash **only with a coherent price/action holding model**; it must not be called total return. Do not forward-fill delisted/unknown units or infer no event from the latest-action endpoint. Further source access/permissions must be verified before another bounded acquisition. No paid data or credentials were requested.

