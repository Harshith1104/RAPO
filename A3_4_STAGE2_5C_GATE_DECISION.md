# Stage 2.5C — gate decision

PASS: both user-supplied files match their expected hashes, pass ZIP integrity and legacy row checks, and supply ten exact EQ reference OHLC records. Six vendor records (ICICIBANK, INFY, TCS on both dates) match all sampled OHLC/volume; four records (HDFCBANK, RELIANCE on both dates) are demonstrably not unadjusted session prices. raw_* aliases are not trustworthy as a universal raw-price guarantee.

LIMITED CERTIFICATION: only hash-bound supplied-reference records and explicit sampled matches, with user-attributed origin recorded honestly. PARTIALLY_VERIFIED status retained; no independent download authenticity, publication-clock, complete return-chain or executable-fill capability is granted. The older certification policy is not relaxed and no flag was set to bypass it.

BLOCKED: whole-period historical execution, 2017–2023 certification, total-return chains and any strategy promotion. Two sampled dates cannot validate all dates or adjust historical source data. Stage 2 Gate E remains FAIL. Prior manifests and original dataset/model/simulator behavior are unchanged.

Next evidence, if authorized, is specified by exact date and rationale in PRICE_RECONCILIATION. This stage stops here: no new HMM fits, MVO optimization, strategies, executions, P&L, exposed-holdout rerun or website work.
