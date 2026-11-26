# Gate D: BLOCKED —14 risk-eligible assets, minimum15

The actual frozen wrapper in `research/rama_rank/risk.py` is unchanged (SHA256 `3d80f0078e605a981ec65389cd97a475dd543befd549f467f65a754d4bf08efc`). It takes756past session slots; retains **each asset with>=600valid returns**; requires **>=15assets**; then uses complete-case deletion and requires **>=126joint dates**. The underlying Ledoit-Wolf estimator requires126finite rows. **Neither requires600synchronized dates.** Six hundred individual returns do not guarantee126common dates. No pairwise deletion, forward fill, threshold change or estimator substitution was introduced.

The recovered621close/session suffix is within the756slot ceiling. Of621diagnostic dates, **537remain jointly aligned;84are excluded**. The complete9,315stock-date `COMMON_DATE_GAP_MATRIX.csv` classifies every cell and both diagnostic/admitted joint flags:

|Mutually exclusive lost-date class|Dates|Explanation|
|---|---:|---|
|Corporate action or following return|80|Union of52stock-action cells and52following-action cells; overlapping stock exclusions are not double-counted as dates|
|Initial return and following exclusion|2|2–3May2024: no preceding close at window start, plus unchanged screening propagation|
|Preserved accepted-history boundary|2|16and19January2026; old exclusions remain intact when joining source scopes|
|Genuine missing observations|0|All15have all621reviewed sessions|
|Unexplained identity/timestamp/validation date losses|0|HDFCBANK basis instead blocks its earlier scope; it was not mislabeled a missing candle|

There are164excluded diagnostic stock-date cells:15initial,15following-initial,52action,52following-action and30preserved-boundary. Weekends/holidays outside the reviewed calendar are not silently counted as missing returns. Special live sessions18May2024,1February2025,1February2026 and weekday Muhurat sessions remain included. All diagnostic losses are explicitly accounted for; no additional candle request is needed for these dates.

After action reconciliation and composite review, **14stocks have605–613qualified returns**; HDFCBANK still has191, short409. The supported14-stock intersection contains **543dates**, but14assets cannot satisfy the minimum15. Across the required15stocks there are **168joint admitted dates**; although168exceeds126, HDFCBANK fails600 and the estimator pool has only14members. Diagnostic all15counts would give605–613returns and537common dates, sufficient numerically if the missing source/basis evidence qualified; diagnostic content cannot authorize estimation.

Current covariance estimation and optimizer calls remain0. Matrix, PSD result, condition number and current risk are null, not a recycled archived covariance. The frozen estimator remains daily Ledoit-Wolf, symmetric validation and diagonal floor `max(trace(C)/n*1e-8,1e-12)` with nonnegative floor-minus-minimum-eigenvalue addition; numerical safeguards are not substituted for source admission. The stored qualified panel is cutoff30October, contains no future-date row and preserves prior admitted return values. Input/return hashes are sealed in the completion receipt.
