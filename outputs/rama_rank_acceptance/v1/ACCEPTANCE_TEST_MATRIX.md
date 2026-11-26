# Candidate7 independent acceptance matrix

| Area | Independent or retained evidence | Case references |
| --- | --- | --- |
| Historical finality / late history | Independent original prediction and outcome cases pass | test_original_late_history |
| Known action/identity/basis propagation | Original mixed-action/gap case passes; direct evaluation presentation fails under a later committed identity correction | test_original_action_gap; test_independent_correction_committed_during_evaluation_is_not_unmarked_current |
| Batch invalidation/cache reads | Original invalidation and new read interleaving pass with explicit as-of head | test_original_batch_invalidation; test_independent_batch_read_interleaving_has_explicit_snapshot_boundary |
| Intent/rejection persistence | Original intent ACK case passes. Stricter immediate rejection-ACK expectation fails; permitted unknown state and exact retry recovery pass | test_original_intent_ack; ack_contract.xml |
| Atomic initialization / append | Original deterministic window and new three-appender first access pass | test_original_namespace_window; test_independent_three_first_access_appenders |
| Complete calendar including deadline | Retained sealed 63-case coverage; not broadly rerun | test_F03_calendar in retained focused_final.xml |
| Inclusive 180 scheduled slots | Retained slots 179/180/181 and missed/invalid opportunity coverage | test_F05_F06_cap in retained focused_final.xml |
| Terminal snapshot / corrections | New terminal/correction interaction passes; no reopening or extra outcome | test_independent_terminal_snapshot_then_correction_and_censoring_do_not_reopen |
| Pending to censored | Distinct unchanged regression independently passes | test_pending_to_censored_deadline_regression |
| Dependency integrity / OFF approvals | Exact code/data/version pins and model verify; immutable controls and ledger match; retained copied-tampering and OFF rejection regressions | processing_binding_review.json; preservation_final.json; retained 63-case evidence |

New bounded run: **14 passed, 2 failed, 0 errors, 0 skipped, 0 xfail** (16 cases).
Six original B4.9.6 failing cases pass through candidate7; the seventh imported
case is the other-symbol-gap positive contrast. Original function objects and
parameter marks are unchanged, loaded under private module aliases that select
candidate7 and its sealed protocol. Routing is independently asserted as revision7
and research.safety_stabilization.adapter. All original files remain hash-identical.

Five newly authored interaction probes: three pass; the direct evaluation race
fails; the stricter immediate rejection-ACK recovery expectation fails. Its allowed
uncertainty/retry contract is separately observed passing in one additive case.
One additional routing case, two corrected-harness cases and the unchanged censor
deadline regression also pass. The race-only repeat is **0 passed, 1 failed,
15 deselected**. The independent ACK contract test is **1 passed**. The original
harness reproduction is **0 passed, 1 failed, 53 deselected**. No failures were
marked xfail or removed. Original and repeat results are not pooled as unique tests.

The sealed earlier 63-pass engineering and 37-pass AX2 results remain verified
and are not relabeled as new independent test execution. No broad suite or account/
order suite was run. Python write guards, temporary fixtures and subprocess scratch
connection restrictions isolate all mutations from runtime and protected inputs.
