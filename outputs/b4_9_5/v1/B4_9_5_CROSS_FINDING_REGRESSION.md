# B4.9.5 — Cross-finding interactions

| Interaction | Executed coverage / retained boundary |
| --- | --- |
| F01 × F02 | Known corrections persist before stale finality rejection; commit-time invalidation blocks outcome; later unknown/clean review cannot erase invalidation; cached results are not current endorsement |
| F02 × F06 | Invalidation without outcome freezes as exclusion at cap; correction arriving at cap latches atomically; post-freeze correction suppresses current formal inference without changing stored primary |
| F04 × OFF/idempotency | OFF performs no write; revoked approval cannot use a rejection fallback; lost ACK recovers one record; duplicates/concurrent retries produce one prediction; storage unavailable remains explicit unresolved |
| F05 × F06 | Inclusive 179/180/181 boundaries; persisted attempts count as attempts, not eligible decisions; no reset/extension; preserved 126 statistics and deterministic prefix; untrusted calendar cannot close cap early |
| F07 × changed processing | New full transitive source graph and data pins; copied old normalizer/new dependency edits reject; source/config rechecked for append; no repinning from mutable evidence |

F03 is REGRESSION VERIFIED: original exact 20+5 coverage, deadline-only damage and December 1/December 29 counterexample remain enforced. No 2027 calendar is invented. F05 is REGRESSION VERIFIED: scheduled/missed/attempted/eligible distinctions and inclusive slot accounting remain. F07 is REGRESSION VERIFIED: all bound source/data bytes and numerical-library versions are checked; copied-helper attacks reject. These findings were previously closed, not newly repaired.

Boundaries still requiring independent review: honest source authentication/rights are not established by a timestamp or file hash; numerical-library binary/admin compromise and power-loss/fsync durability are not certified by these Python fault injections. The old non-overlap-sensitivity and formal-inference-label ambiguities remain unresolved design-review questions; no favorable reinterpretation was introduced.
