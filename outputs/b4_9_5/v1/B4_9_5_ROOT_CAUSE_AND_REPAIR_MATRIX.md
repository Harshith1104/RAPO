# B4.9.5 — Root causes and demonstrated repairs

| Finding | Engineering disposition |
| --- | --- |
| F01 | FIXED |
| F02 | FIXED |
| F04 | FIXED |
| F06 | FIXED |
| F03 | REGRESSION VERIFIED |
| F05 | REGRESSION VERIFIED |
| F07 | REGRESSION VERIFIED |

FIXED is the author's bounded engineering disposition, not independent acceptance. `seven_finding_engineering_matrix.json` traces each defect to production functions and executed tests. All four original residuals were reproduced as five ordinary failures before repair, then the exact original adversaries passed through the new candidate layer without editing their assertions.

F01: a review previously available before an endpoint could be reused as finality endorsement. The current composite review must follow the completed-session floor and the relevant actual second receipt, precede evaluation time, and bind cutoff/calendar/source bytes. Static identity assertions may be older. There is no invented elapsed-hour TTL or scientific horizon change. Changed source/review/fingerprint and concurrent invalidation reject under the transaction guard; newer outcomes cannot be superseded by older or same-clock conflicting finality.

F02: `changed && incomplete` formerly suppressed a known correction. Four explicit states now distinguish verified absence, known correction, unknown components and their combination. Source-bound positive corrections persist invalidation despite unrelated or same-symbol gaps and partial exports. Incomplete exports cannot prove absence. Identity/basis corrections and historical action revisions propagate to pending/matured/live and terminal-validity views. Future effective dates and nonconsumed securities remain outside the frozen consumed scope.

F04: a failed business append formerly erased the authorized attempt. Durable intent is separate from business acceptance; business/result/terminal records share a transaction. Rejections retain attributed history when authorized storage permits it. Persistence outages report UNRESOLVED rather than durable success. ACK-loss read recovery, interrupted intent, rollback, simultaneous duplicate and conflicting retries are tested. No audit fallback can bypass OFF or approval controls.

F06: definitive invalidation formerly left a prediction unresolved forever at the cap. It now resolves as an exclusion with prediction/invalidation hashes, never as a fake accepted outcome. The inclusive 180-slot boundary, first 126 valid prefix and original statistics remain unchanged. Terminal records are immutable; later corrections require separately versioned analysis without collection reopening.
