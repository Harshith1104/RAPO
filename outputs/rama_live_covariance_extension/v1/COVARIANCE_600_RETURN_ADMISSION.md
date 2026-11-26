# Frozen covariance admission: BLOCKED

The exact archived wrapper in `research/rama_rank/risk.py` selects the last **756 NSE session slots before the decision**, admits each stock only with **>=600 valid daily returns**, requires **>=15 admitted stocks**, then drops incomplete stock-date rows and requires **>=126 common dates**. It does **not** require600 common dates, and600 individual returns do not imply126 common dates. These thresholds were not lowered. One previous close is necessary to form a return; source screening also excludes action/bad-data intervals and their following returns. Six hundred returns need not be consecutive, but missing sessions cannot be bridged or filled. The available621-slot suffix is within the756-slot ceiling; earlier unrequested slots are not claimed complete.

The frozen basis is screened **raw-close price returns**, not dividend-reinvested adjusted total returns. Accordingly each name retains195 qualified raw closes; certified adjusted closes are0 and are not a requirement substituted into this model. The admitted close interval begins16January2026, admitted returns begin20January2026 after initial masks, and latest admitted date is30October2026 for every name. Positive official event dates and the following return remain excluded; no old mask was removed.

| Stock | Observed closes | Qualified raw closes | Qualified returns | Diagnostic screened returns, NOT admitted | Shortfall to600 admitted |
|---|---:|---:|---:|---:|---:|
|ASIANPAINT|621|195|191|607|409|
|BAJAJ-AUTO|621|195|189|609|411|
|BRITANNIA|621|195|191|611|409|
|CIPLA|621|195|191|611|409|
|DIVISLAB|621|195|191|611|409|
|EICHERMOT|621|195|191|611|409|
|GRASIM|621|195|191|611|409|
|HDFCBANK|621|195|191|607|409|
|HINDALCO|621|195|191|611|409|
|ICICIBANK|621|195|191|611|409|
|INDUSINDBK|621|195|191|613|409|
|INFY|621|195|191|605|409|
|JSWSTEEL|621|195|191|611|409|
|LT|621|195|191|611|409|
|MARUTI|621|195|191|611|409|

**Qualified:**0stocks pass600; **168 all-cohort common return dates**. The estimator pool is empty, so no admitted common risk matrix exists. Current qualified counts remain191 for14 names and189 for BAJAJ-AUTO.

**Diagnostic only:** screening the recovered content against observed event dates yields605–613 returns/name and537 common dates, numerically enough for the600/126 rules. These are not admitted returns because the official action-export count is unreconciled, earlier interval identity/basis reviews are unsupported, and HDFCBANK has an explicit official/provider OHLCV basis conflict. The nested diagnostic counter's `QUALIFIED` label in JSON describes counts alone; its namespace is explicitly `diagnostic_counts_NOT_QUALIFICATION` and cannot authorize estimation. `CANDIDATE_SCREENED_RETURNS_NOT_ADMITTED.csv` and `candidate_bars_NOT_ADMITTED.json` remain separate from `QUALIFIED_RETURNS.csv`.

`SYNCHRONOUS_COHORT_COVERAGE.csv` records all621 expected dates, observed stock counts, admitted return counts and the joint15-stock mask. There are0missing observed sessions and0unexpected source dates;426earlier closes/name remain unqualified. Actual source completeness and scientific return admission are separate results. Per-stock reasons, source references, effective dates and identity points are in `source_admission_rows.json` and `PER_STOCK_ADMISSION.csv`.

The unchanged estimator is daily Ledoit-Wolf, symmetrized, with floor `max(trace(C)/n*1e-8,1e-12)` and diagonal addition `max(0,floor-lambda_min)`. The allocator validates/safeguards the matrix again; ordering must match the mean vector. Frozen code has finite/symmetry/PSD checks and regularization, without an invented new condition-number cutoff. Current covariance, eigenvalues, condition number and risk are **NOT_ESTIMABLE**, because current covariance estimation and optimization were not invoked. Synthetic tests verify numerical guards separately. No current data was used for Ridge/HMM fitting, and no future bar relative to30October entered the panels.
