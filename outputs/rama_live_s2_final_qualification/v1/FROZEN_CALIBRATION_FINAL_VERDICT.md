# QUALIFIED — frozen map application, no accuracy or alpha claim

The stored Ridge-to-return map now qualifies for this **15-stock forward SHADOW_ONLY computation**. This conclusion distinguishes artifact/application compatibility from the empirical assumption that its expected-return relationship transports to2026. It does not certify current forecast accuracy, profitability, or an unchanged market distribution.

Exact Ridge SHA256 `e4e785284479ef8774b148ab28450286f63fe098a9bbc35e3af38fddb2b8adc1`; canonical model hash `60575d38a59b9146f96250800518c58138e07c2ab3c904a11396a8c7f976ece4`; calibration SHA256 `70cdd360cb11e2e5545507b603f6ca034ce322fee0abb9b73ca9f59b12dd6475`. Model coefficient/intercept, training-only median imputation, scale means/scales and15-feature order match the frozen manifest and unchanged implementation exactly. Saved current scores are reused from31October06:20UTC, with no new Ridge inference. Current HDFCBANK Rank-window closes are unchanged because all195accepted OHLCV observations match the new raw source; no feature or model input order was changed.

The selected Ridge2023calibration has horizon20, slope20 **0.0005129248351150667**, shrinkage0.1 and residual SD20 **0.0678742266585428**. Original training labels end13November2020, validation labels3November2021 and calibration labels30December2022. Independent read-only inspection of the immutable panel confirms4,400pairs/162dates, last calibration decision5December2022 and last label30December2022. No2023outer or current future label was used for fitting, selecting or changing the coefficient. The panel was inspected for provenance/membership only; no slope was recomputed or refit.

All15current stocks appeared in that calibration. Its36unique names occurred in daily cross-sections of **15–35stocks**, already covering the current population size. Original pair counts:

|Current stock|Original2022 calibration pairs|
|---|---:|
|ASIANPAINT|118|
|BAJAJ-AUTO|133|
|BRITANNIA|125|
|CIPLA|146|
|DIVISLAB|146|
|EICHERMOT|145|
|GRASIM|146|
|HDFCBANK|121|
|HINDALCO|146|
|ICICIBANK|146|
|INDUSINDBK|146|
|INFY|120|
|JSWSTEEL|135|
|LT|146|
|MARUTI|146|

This resolves the earlier missing population evidence: the fixed15cohort is not an unseen-stock population, and the unchanged risk constructor intentionally reranks scores on its independently eligible subset. There is no documented mandatory36-stock or fixed2022-membership requirement. Population overlap does not prove absence of drift; it establishes application consistency with the frozen minimum15/risk-subset rule.

The current consumed histories now share the original screened **raw-close price-return** convention, with identity/action boundaries excluded and no dividend reinvestment. HDFCBANK's raw direct source removes the earlier unit ambiguity. Therefore the full required risk pool can be formed without substituting names or adjusting the mean map to force feasibility.

Exact transform: `mu = clip((rank(score,pct=True)-0.5) * slope_20 / 20, -0.002,0.002)`, in exact risk-asset order. Positive frozen slope retains percentile direction. Target is20-session stock price return minus same-date cross-sectional mean; output is **daily decimal active price return**, not rupees, annual return, absolute wealth growth or an assured realized return. Division by20 is the preserved first-order approximation. With fixed90%equity a common active-return offset does not change allocation ordering; expected-return numbers remain labeled active.

Confirmed: hashes, ordering/preprocessing, historical endpoints, horizon/frequency/scale/direction, all15identities/population support and same current price/target basis. Assumptions retained: rank-to-return stability, fixed-survivor universe and daily approximation/shrinkage. Unknown: original historical publication vintages and current economic efficacy. A frozen map does not expire solely because its outer-fold label says2023; requiring unavailable future current labels would prevent legitimate deployment. No new approval form, refit or efficacy gate was invented. Full machine-readable evidence is `frozen_calibration_admission.json`; final expected means are in the sealed calculation/portfolio outputs.
