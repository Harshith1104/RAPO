# B4.9 frozen Ridge and separate processing registry

| Layer | Version / binding |
| --- | --- |
| Original model | `B45_RIDGE_2023_FROZEN_V1`, alpha100, trained2017-07-21–2020-11-13 |
| Original model file SHA256 | `e4e785284479ef8774b148ab28450286f63fe098a9bbc35e3af38fddb2b8adc1` |
| Canonical artifact hash including saved preprocessing | `60575d38a59b9146f96250800518c58138e07c2ab3c904a11396a8c7f976ece4` |
| B48 source projection | `B48_EVENT_SCREENED_PROSPECTIVE_V1`; hash `4e3f22d48a64230c940e79ee8f5df71052a028372dde3a510bdd41dc3e14c01b` |
| New prospective adapter | `B49_MONTHLY_EVENT_SCREENED_DYNAMIC40_V1` |
| Active processing registry canonical hash | `80db51e2eff5b980b0d616f5e06b4877daec615bfc8fe52f6a9e1fc0c012f4e1` |
| Active protocol | revision2, `689b7c92e3c2b3d4cd29626cf6fa7bb8bb8d7608f944e22dada67e9eb6ba1045` |

Full source paths/hashes: [model_processing_registry_v2.json](model_processing_registry_v2.json). All old model/source hashes rechecked; no refit. B49 code is additive under `research/protocol_b49/`; no old service, data gate, model, API or frontend source was edited.

Frozen feature order/formulas (original `inputs()` implementation, one shift after completed cutoff):

1. `ret1` — r[t-1]
2. `ret5` — compound5 complete returns
3. `momentum20` — compound20 complete returns
4. `logsum60` — log1p sum60 slots,min50
5. `vol20` — sample SD20,min15
6. `vol60` — sample SD60,min50
7. `downside20` — RMS negative return20,min15
8. `beta60` — stock/cross-sectional basket covariance60,min50 divided by basket variance
9. `relative20` — stock20 return minus basket20 return
10. `momentum_rank` — cross-sectional percentile rank20 return
11. `volatility_rank` — cross-sectional percentile volatility rank
12. `market20` — compound20 equal-weight basket returns; >=15 observations
13. `market_vol20` — sample SD20 basket returns
14. `breadth` — positive/count current return cross-section
15. `dispersion` — sample cross-sectional SD

Units are decimal price-return-derived values, with dimensionless ranks/beta/breadth; these are not expected monetary returns. `momentum20` requires20 complete screened returns. Volatility/logsum/beta60 require the original50-of60 support; eligibility126-of189 and current moment/return requirements remain. Preserve original cross-sectional arithmetic, medians, missing indicators and standardization. No alternate imputation fit, lookback selection or coefficient calibration.

B49 separately constrains monthly scheduling and permits any qualified original40 member. The B48 artifact adapter had a36-universe guard; that old object is preserved, not edited to pretend it always supported40. Exact model math is asset-agnostic; prospective population/cross-sectional input changes are explicitly registered. Old lifetime bans are not fabricated; unresolved **new** identity windows still fail closed.

Input screening is the original `screen_symbol`: event date and following return, bad OHLCV/identity, extreme or nonfinite intervals, suspicious flat runs, previous-close inconsistency when actually supplied. No unavailable previous-close field is invented. Stable provider snapshots are an operational completion policy, not irreversible exchange finality. Legacy B45's blanket action ban and arbitrary-session cadence are not silently activated for this new protocol.

Real reference preview reproduced twice, matching saved scores exactly; see [real_reference_reconstruction_v2.json](real_reference_reconstruction_v2.json). It remains a past engineering preview. No new real monthly observation or coefficient comparison/performance study was run.
