B4.9.2 — Independent review of five archived validation failures

Verdict: **PASS for explaining/reproducing the five archived failure causes; the archived full suite remains FAIL.** These failures are distinct from the new implementation findings. They neither establish software correctness nor justify restoring user state or weakening tests.

The closed full log [outputs/b4_9_1/v1/python_full_final.log](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/outputs/b4_9_1/v1/python_full_final.log:17) contains exactly five failures and ends with 1,011 passed / 5 failed / 31 warnings. Targeted archived results are 55 passed / 1 failed; six focused repaired cases pass. Frontend 87/87 and TypeScript/build passed with recorded existing warnings; C++ 5/5. These are historical receipts, not tests rerun by B4.9.2. All associated sealed bytes match.

Each failed assertion was independently reconstructed with standard-library hashing against its actual saved baseline; no pytest imports, fixture execution, database restoration or baseline edit was needed.

| Exact archived failing test | Independently observed mismatch | Current matched count in failing comparison |
| --- | --- | --- |
| `tests/test_manual_evidence_b48.py::test_real_intake_no_silent_inference_or_protected_rewrite` | paper_trading/runtime/b0.sqlite3 | 125/126 |
| `tests/test_monthly_b491.py::test_real_source_dry_run_and_global_preservation` | paper_trading/runtime/b0.sqlite3 | 125/126 |
| `tests/test_protocol_b49.py::test_preservation_and_genuine_recorder_off` | paper_trading/runtime/b0.sqlite3 | 125/126 |
| `tests/test_provenance_closure_b48_v3.py::test_no_source_review_or_preview_mutated_prior_seals_or_accounts` | paper_trading/runtime/b0.sqlite3 | 125/126 |
| `paper_trading/tests/test_b0.py::test_every_pre_b0_file_preserved` | .gitignore | 1259/1260 |

For the four runtime assertions, every accompanying protected research-file comparison has zero mismatches. The exact totals, expected/current hashes and baseline paths are recorded in [read_only_checks.json](read_only_checks.json), under archived_failure_rechecks.

**.gitignore**

Pre-B0 expected SHA: `3f67a50b515f2faaafd57ea96f30c2370a41c65a4656d4c35b6ec4b079128411`.
Current SHA: `60a7d47387e4bb3418cd9d1882aa2705d70e2cabf560993a6bf054ea63ebb355`.

These exactly match the two hashes in the archived traceback. The current file includes credential ignore rules such as .env and kaggle.json. The original archived preimage is not reconstructed from its hash; this audit does not claim an exact historical textual diff or author attribution. The failure is an existing archival-preservation exception, not evidence of a B4.9.1 scoring/recorder defect. Keep the current protection rules and old baseline; no repair was authorized.

**User account database**

Original checkpoint SHA: `808980875547d8380f532a89357285046361a4c98f1d0da1e37665e298ad55bc`.
Current and saved post-user-activity SHA: `da4df73c5cec941bb3df83f05fcd11d8c6da7524ad65750e6dd6630aaa03d6ae`.

The archived [outputs/b4_9_1/v1/concurrent_operator_activity.json](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/outputs/b4_9_1/v1/concurrent_operator_activity.json) records the user's confirmation “Yes i ran the app,” links the observed quote timestamp to the app activity and preserves the original checkpoint. The current database still exactly matches that acknowledged observation. All 126 files in the post-confirmation observational checkpoint match; that checkpoint does not supersede or fix the earlier mismatch.

This supports classification as previously acknowledged concurrent user state, rather than a newly discovered B4.9.1 implementation write. Hashes and the archived confirmation cannot independently identify every historical writer; no stronger forensic attribution is claimed. The active database was neither restored nor opened writable. Its original assertions correctly continue to flag divergence from the old baseline.

The new B4.9.2 checkpoint recursively includes 130 runtime files. Four nested databases were outside the old nonrecursive 126-file enumeration: acceptance-v2/account.sqlite3 and the three b2-final databases. This is a coverage difference, not evidence that these files were newly created during B4.9.1 or B4.9.2. Their hashes are protected by the new audit checkpoint.

**Software defects versus preservation exceptions**

The five archived tracebacks fail byte-preservation comparisons, not numerical assertions, model fits, approval enforcement or transaction semantics. Their observed causes are explained and remain disclosed. The independent source audit nevertheless finds F01–F07, which the archived passing functional cases do not cover. In particular, the existing outcome adversaries alter an outcome-window action or a raw anchor price; they do not establish correct invalidation for an action-mask-only correction inside the earlier consumed lookback. Engineering completion and archived pass counts are insufficient acceptance evidence.

No historical assertion, seal, test, source file, account or .gitignore was changed to obtain a passing result.
