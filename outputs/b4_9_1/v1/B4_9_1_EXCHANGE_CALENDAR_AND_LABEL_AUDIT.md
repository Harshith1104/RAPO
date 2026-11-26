# B4.9.1 — Exchange calendar and label audit

The first session is the first **calendar exchange session** of the month, not the first subsequently eligible day. November2 is the planned decision; October30close is its reference anchor. A missed/invalid first decision is ABSTAIN, with no catch-up or backfill. Commitment must occur after completed input review and strictly before session open09:15IST. Prior-close anchoring is not a claim that tomorrow's prediction existed at yesterday's close.

The exact20forward slots (anchor excluded; decision session is slot1) are:

`2026-11-02, 2026-11-03, 2026-11-04, 2026-11-05, 2026-11-06, 2026-11-08, 2026-11-09, 2026-11-11, 2026-11-12, 2026-11-13, 2026-11-16, 2026-11-17, 2026-11-18, 2026-11-19, 2026-11-20, 2026-11-23, 2026-11-25, 2026-11-26, 2026-11-27, 2026-11-30`

The endpoint is November30. November8 is included; November10 and24 are holidays, not missing sessions. Five-session post-endpoint evidence deadline is December7. Missing provider November8 remains pending until deadline then censored, never removed to shift the horizon. January15 special closure is excluded; February1 exceptional session is included. Calendar tests independently exercise these cases and off-by-one behavior.

For CAS stocks continuous trading ends15:15, auction confirmation ends15:35 and post-close ends16:00. Non-CAS continuous close15:30 is separate. Special-preopen stocks retain their documented delayed start. UNKNOWN is never silently non-CAS. Operational completion conservatively waits through16:15trade modification for all classes, then30minutes. **16:45 is only an earliest source-observation floor, not proof the source is final.** Both identical normalized source observations must be post-floor, at least2seconds apart, consumed later, and supported by a hash-bound scoped final-daily-close review. CAS membership must be checked at the actual date; no made-up dated40-stock mapping.

Decision calendar review must postdate cutoff completion; endpoint review must postdate endpoint completion, both before consumption. Future notices that alter the sealed session set/mechanisms cause rejection and need a reviewed version, not quiet runtime edits. `end` in this operational calendar means the conservative completion barrier; `normal_close` separately preserves15:30. This policy does not claim trading runs continuously to16:15.

`exchange_calendar_revision4.json` and `calendar_and_label_rules.json` preserve all rules and source references. Only2026 is currently reviewed;2027+ needs a new reviewed calendar/processing revision before use. Settlement dates never substitute for session dates. Late provider retrieval cannot backfill a missed monthly prediction. October26–30 and November outcomes are future on this audit date: **PENDING_FUTURE_DECISION_DATE**, not fabricated now.
