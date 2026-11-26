# Shadow decision contract

The exact typed JSON schema is in `shadow_decision_schema.json`, generated from the frozen-extra-fields Pydantic models in `live_strategies.py`. The request accepts only `request_id` (8–64 alphanumeric/underscore/hyphen characters). No browser-supplied evidence, model, order, mode or execution flag is admitted.

A decision includes schema/strategy version, request/decision IDs, evaluated-at timestamp, source-snapshot SHA256, source connection/auth/session state, per-instrument current identity, genuine provider attribution and three observation timestamps, authorized virtual portfolio epoch/revision/cash/holdings, per-strategy status/reasons/feature requirements and pinned model path/version/hash. `market_session` is null without an eligible current source session; `candidate_local_date` is only an Asia/Kolkata date. `data_availability_cutoff` is null when no history is admitted.

Forecast/ranking, HMM probability, covariance and target fields remain null unless genuinely computable; all are null in current production. Proposed orders are empty. Missing values are not zero forecasts or all-cash model targets. Execution count is constrained to literal zero, mode to SHADOW_ONLY, genuine-evidence flag to false and brokerage-execution flag to false. Current statuses distinguish source, freshness, closed session and missing-history refusal; the complete reasons also retain model incompatibility and unit/action/publication requirements.

The archived snapshot in `validation_shadow_snapshot.json` is a real diagnostic from a disabled-provider local app. It contains no market forecast and is not prospective research evidence. Synthetic test fixtures are not included in the production decision store.
