# Exact frozen Ridge daily-history requirements

Frozen model file: `outputs/b4_3/v2/models/ridge_2023.json`, SHA256 `e4e785284479ef8774b148ab28450286f63fe098a9bbc35e3af38fddb2b8adc1`. Canonical prospective artifact including the empty indicator-index list: `60575d38a59b9146f96250800518c58138e07c2ab3c904a11396a8c7f976ece4`. Authoritative scope: the final-v1 freeze snapshot used by the B48 V3 review. No coefficient, scaler, imputation rule, feature order, universe, horizon or training data was changed.

The model has 15 features in this exact order. Let r be an admitted daily raw-close price return, l=log(1+r), and m the cross-sectional arithmetic mean return requiring at least 15 observations on that date. Every feature is shifted one admitted session into the decision slot.

| Feature | Existing exact calculation |
|---|---|
| ret1 | Previous completed admitted return |
| ret5 | exp(sum of five log returns) − 1; five required |
| momentum20 | exp(sum of 20 log returns) − 1; all 20 required |
| logsum60 | Sum of logs over 60 slots; at least 50 |
| vol20 | Sample return SD over 20 slots; at least 15 |
| vol60 | Sample return SD over 60 slots; at least 50 |
| downside20 | Square root of mean squared min(r,0), 20 slots/minimum 15 |
| beta60 | Rolling stock/market sample covariance divided by market variance, 60 slots/minimum 50 |
| relative20 | Stock 20-session compounded price return minus compounded market proxy return |
| momentum_rank | Cross-sectional percentile of stock momentum20 |
| volatility_rank | Cross-sectional percentile of vol20 |
| market20 | exp(sum of 20 market log returns) − 1 |
| market_vol20 | Market sample SD over 20 slots; all 20 |
| breadth | Positive-return count divided by nonmissing stock-return count |
| dispersion | Cross-sectional sample return SD |

Minimum eligibility is **126 valid stock returns in the prior 189 slots**, plus a current finite return, finite momentum20/vol60 and ultimately every finite required feature. This is not a requirement for 126 consecutive returns. An ideal gap-free minimum is 127 closes, but the existing prospective context requires at least a 128-session calendar prefix and inspects up to 190 closes. Event masks and missing observations may require more physical source history. Current evaluation uses the last **190 close sessions, 23 January–30 October 2026**, yielding at most 189 within-window returns.

At least 15 names must qualify coherently from the unchanged 36-name frozen universe. Data-only eligibility and finite-feature exclusions determine the cross-section; no model score, future label or realized performance selects names. The market basket and cross-sectional ranks are recomputed on the final eligible set, with fixed-point finite-feature checks. The current row is appended empty, so completed features are shifted once without consuming decision-session prices.

Inference is the existing saved standardization followed by the saved Ridge dot product and intercept. Current nonfinite features cause abstention; no new median/scale fitting or imputation fallback is introduced. Outputs are 20-session ranking scores and ranks, not calibrated monetary returns. Markowitz's 600-in-756 risk history and expected-return calibration are separate requirements and are not imposed on this Rank-only attempt.

History must have a qualified calendar, instrument/effective identity, unadjusted-consistent share units/basis, scoped corporate-action coverage, retained event masks, raw source bindings and availability before the actual decision. The latest cutoff must be the preceding admitted session and stable under two post-close observations at least two seconds apart. The decision must occur after close plus 30 minutes and before the next scheduled open, with no backdating. Original training survivorship and retrospective source limitations remain disclosed, not newly certified or repaired.

LTPC ticks alone cannot supply these windows. The existing historical endpoint returns OHLC candles and requires authenticated requests; API format reference: [Upstox historical candles V3](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/). Actual permissions/access here are evidenced by the recorded successful requests, not inferred solely from that documentation.
