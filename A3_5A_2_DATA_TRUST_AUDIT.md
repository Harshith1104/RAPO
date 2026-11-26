# Vendor analytical-return trust audit

PROVISIONAL_VENDOR_HISTORICAL_PREDICTIVE_RESEARCH_NOT_INDEPENDENTLY_VERIFIED. No independently certified returns, trading fills, allocations, portfolio performance or alpha claims.

Exploratory audit PASSED; 40 of 40 stocks pass frozen arithmetic/coverage criteria. No status is upgraded to VERIFIED_ANALYTICAL_RETURN. Data only 2017–2023; 2024–2025 observations are never input returns, training targets or fresh holdout. Metadata/file hashes may cover whole vendor files, but admitted frames are as_of=2023-12-31.

Qualification tests MORE than structural OHLC: positive paired closes/adjusted closes, actual adjacent canonical sessions, consistency of adjusted/base factor changes with supplied dividend arithmetic (relative tolerance 1e-5), rejection of any factor change >1e-5 even if economically explainable, all corporate-action events plus following session, and source/base or adjusted return magnitude >30% plus following session. Missing records invalidate adjacent returns; no zero-return/ffill substitution. All master action types are masked, including dividends, bonus/split, buyback, OTHER, rights and demerger. No adjustment factors are inferred or inverted. Future event dates never mask an earlier date.

Each asset needs ≥85% admitted 2017–2023 session coverage and ≥126 pre2021 observed returns; at least 30 assets required. This is a prespecified retrospective data-quality universe, NOT a point-in-time investible membership reconstruction. The 40-stock source universe is selected/surviving and may have selection bias. Whole-window audit coverage can select histories retrospectively; it does not prove live availability. No threshold is tuned against forecast errors.

| symbol | admitted_return_observations | coverage | pre2021_observations | all_action_events | factor_transitions | large_adjusted_returns | large_base_returns | gate_pass |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ADANIPORTS | 1708 | 0.9867129 | 973 | 9 | 7 | 0 | 0 | True |
| APOLLOHOSP | 1708 | 0.9867129 | 975 | 9 | 9 | 0 | 0 | True |
| ASIANPAINT | 1696 | 0.9797805 | 967 | 15 | 15 | 0 | 0 | True |
| AXISBANK | 1716 | 0.9913345 | 979 | 5 | 4 | 0 | 0 | True |
| BAJAJ-AUTO | 1712 | 0.9890237 | 977 | 7 | 7 | 0 | 0 | True |
| BAJAJFINSV | 1710 | 0.9878683 | 977 | 8 | 7 | 0 | 0 | True |
| BAJFINANCE | 1712 | 0.9890237 | 977 | 7 | 7 | 0 | 0 | True |
| BHARTIARTL | 1708 | 0.9867129 | 973 | 9 | 7 | 0 | 0 | True |
| BRITANNIA | 1698 | 0.9809359 | 969 | 14 | 9 | 0 | 0 | True |
| CIPLA | 1710 | 0.9878683 | 975 | 8 | 7 | 0 | 0 | True |
| COALINDIA | 1685 | 0.9734258 | 962 | 21 | 15 | 0 | 0 | True |
| DIVISLAB | 1710 | 0.9878683 | 975 | 8 | 7 | 0 | 0 | True |
| DRREDDY | 1712 | 0.9890237 | 977 | 7 | 7 | 0 | 0 | True |
| EICHERMOT | 1710 | 0.9878683 | 975 | 8 | 7 | 0 | 0 | True |
| GRASIM | 1710 | 0.9878683 | 975 | 8 | 7 | 0 | 0 | True |
| HCLTECH | 1660 | 0.9589832 | 943 | 33 | 28 | 0 | 0 | True |
| HDFCBANK | 1710 | 0.9878683 | 975 | 8 | 7 | 0 | 0 | True |
| HINDALCO | 1712 | 0.9890237 | 977 | 7 | 7 | 0 | 0 | True |
| HINDUNILVR | 1696 | 0.9797805 | 967 | 15 | 15 | 0 | 0 | True |
| ICICIBANK | 1714 | 0.9901791 | 979 | 6 | 6 | 0 | 0 | True |
| INDUSINDBK | 1710 | 0.9878683 | 975 | 6 | 7 | 1 | 1 | True |
| INFY | 1694 | 0.9786251 | 965 | 16 | 15 | 0 | 0 | True |
| ITC | 1706 | 0.9855575 | 977 | 10 | 10 | 0 | 0 | True |
| JSWSTEEL | 1710 | 0.9878683 | 975 | 8 | 7 | 0 | 0 | True |
| KOTAKBANK | 1714 | 0.9901791 | 979 | 6 | 6 | 0 | 0 | True |
| LT | 1702 | 0.9832467 | 969 | 12 | 10 | 0 | 0 | True |
| MARUTI | 1712 | 0.9890237 | 977 | 7 | 7 | 0 | 0 | True |
| NESTLEIND | 1690 | 0.9763143 | 961 | 18 | 18 | 0 | 0 | True |
| NTPC | 1688 | 0.9751589 | 963 | 19 | 15 | 0 | 0 | True |
| ONGC | 1688 | 0.9751589 | 965 | 19 | 18 | 0 | 0 | True |
| POWERGRID | 1686 | 0.9740035 | 967 | 20 | 18 | 0 | 0 | True |
| RELIANCE | 1706 | 0.9855575 | 973 | 10 | 7 | 0 | 0 | True |
| SBIN | 1716 | 0.9913345 | 981 | 5 | 4 | 0 | 0 | True |
| SUNPHARMA | 1704 | 0.9844021 | 975 | 11 | 11 | 0 | 0 | True |
| TATASTEEL | 1708 | 0.9867129 | 975 | 9 | 7 | 0 | 0 | True |
| TCS | 1658 | 0.9578278 | 945 | 34 | 29 | 0 | 0 | True |
| TECHM | 1700 | 0.9820913 | 971 | 13 | 12 | 0 | 0 | True |
| TITAN | 1712 | 0.9890237 | 977 | 7 | 7 | 0 | 0 | True |
| ULTRACEMCO | 1712 | 0.9890237 | 977 | 7 | 7 | 0 | 0 | True |
| WIPRO | 1686 | 0.9740035 | 961 | 20 | 8 | 0 | 0 | True |

Additional flagged suspect observations (all rejected; not all are economic errors):

| session | symbol | large_base_return | extreme_return | unverified_factor_transition | adjustment_mismatch |
| --- | --- | --- | --- | --- | --- |
| 2018-06-13 00:00:00 | INDUSINDBK | False | False | True | False |
| 2020-03-26 00:00:00 | INDUSINDBK | True | True | False | False |

RELIANCE/HDFCBANK raw-labeled price distortion is already independently demonstrated at two dates. HDFCBANK's ~0.5 scale and RELIANCE's ~.4615 cumulative scale can cancel in a same-basis ratio within a segment; that is a mathematical observation, NOT evidence the full adjustment chain is correct. Action/transition boundaries are excluded. Vendor adjusted/base factor stability cannot detect EVERY base-series adjustment mistake: incomplete action masters, silent revisions, unobserved symbol changes and smaller unexplained events remain residual risks. Known rights/demerger/unknown-event intervals are rejected rather than reconstructed. Exact exclusions, available before-screen values and quality flags are exported.

Source is the existing pinned aswinv90 research snapshot with noncommercial/educational licence and attribution obligations; no new rights or download. Original normalized/source/action hashes in input_sources/data_audit_gate and frozen protocol. Existing official bhavcopies remain independent evidence only about sampled price units, not independent verification of these returns. No true dividend-inclusive or certified total-return label is applied.

Decision: internally consistent, screened vendor percentage-return observations are adequate ONLY for a separately consented exploratory forecast calculation, conditional on these limitations. This does not retroactively qualify A3.5A's strict track or its blocked adjusted-return gate.
