# QUALIFIED —15assets,537complete daily return rows

The final matrix was independently recomputed from `FINAL_QUALIFIED_RETURNS.csv`, not borrowed from diagnostic counts. HDFCBANK contributes607qualified returns, **416newly admitted** beyond its previous191. All14other accepted series and every previously admitted HDFCBANK return remain unchanged.

|Stock|Qualified daily returns|
|---|---:|
|ASIANPAINT|607|
|BAJAJ-AUTO|609|
|BRITANNIA|611|
|CIPLA|611|
|DIVISLAB|611|
|EICHERMOT|611|
|GRASIM|611|
|HDFCBANK|607|
|HINDALCO|611|
|ICICIBANK|611|
|INDUSINDBK|613|
|INFY|605|
|JSWSTEEL|611|
|LT|611|
|MARUTI|611|

The frozen rules are **>=600valid returns per asset within756past slots**, **>=15eligible assets**, then **>=126finite synchronized rows** after complete-case deletion. Current supported suffix is621session slots; earlier unobserved slots are not treated as known or filled. All15meet600;537joint rows remain, versus168previously, so **369new common dates** qualify. The bound is not600common dates. No pairwise deletion, forward fill, unqualified gap splice or asset substitution was used.

The common84date exclusions remain the previously explained80action/following,2initial and2retained-boundary exclusions. HDFCBANK's earlier numeric diagnostic count also happened to be607, but final return values come from actual raw official prices, and their source/basis admission is now independent. Matching counts were not used as proof of equal returns. Every admitted row precedes/corresponds to30October cutoff; all actual source observations and reviews precede the current solve.

The unchanged Ledoit-Wolf estimator was invoked **once** on the537x15finite admitted matrix. Estimated shrinkage `0.05524472045810849`; minimum eigenvalue `8.243471270819863e-05`; condition number **15.436011**; symmetry error `0.0`. Matrix is finite, symmetric and positive definite. Existing diagonal floor `max(trace(C)/n*1e-8,1e-12)` required0additional ridge; allocator safeguard likewise required0. No arbitrary new conditioning threshold was introduced.

Covariance units remain daily decimal return squared, mean inputs daily decimal active price return, horizon1, and exact saved15-asset order. This covariance estimation is the explicitly authorized risk-statistic fit, **not Ridge/HMM retraining**. Actual matrix, diagnostics, weights and input hashes are sealed in `CURRENT_S2_CALCULATION.json` and `S2_CALCULATION_RECEIPT.json`. Reproducibility checks replay stored vector/matrix arithmetic; neither estimator nor current optimizer was rerun.
