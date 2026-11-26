# Earlier Python failures and expected failures

The original 24 November receipts document 924 passes, 19 failures and seven expected failures. These tables record the disposition of every earlier failure. The application release gate has a separate scope and denominator.

| Original failing node | Disposition on 25 November |
| --- | --- |
| `tests/test_adversarial_b494.py::test_F01_final_source_review_cannot_predate_the_source_session` | Original assertion passed with the candidate-9 adapter |
| `tests/test_adversarial_b494.py::test_F02_known_correction_cannot_be_suppressed_by_missing_dependency[other_asset_source]` | Original assertion passed with the candidate-9 adapter |
| `tests/test_adversarial_b494.py::test_F02_known_correction_cannot_be_suppressed_by_missing_dependency[same_asset_source]` | Original assertion passed with the candidate-9 adapter |
| `tests/test_adversarial_b494.py::test_F04_source_rejection_just_before_commit_must_leave_durable_reason` | Original assertion passed with the candidate-9 adapter |
| `tests/test_adversarial_b494.py::test_F06_cap_must_freeze_an_invalidated_prediction_without_an_outcome` | Original assertion passed with the candidate-9 adapter |
| `tests/test_adversarial_b496.py::test_F01_review_must_follow_all_consumed_observations[prediction]` | Original assertion passed with the candidate-9 adapter |
| `tests/test_adversarial_b496.py::test_F01_review_must_follow_all_consumed_observations[outcome]` | Original assertion passed with the candidate-9 adapter |
| `tests/test_adversarial_b496.py::test_F02_positive_action_not_erased_by_other_unsupported_action_and_gap[0]` | Original assertion passed with the candidate-9 adapter |
| `tests/test_adversarial_b496.py::test_F01_F02_batch_retry_does_not_represent_invalidated_metrics_as_current` | Original assertion passed with the candidate-9 adapter |
| `tests/test_adversarial_b496.py::test_F04_intent_ack_loss_must_not_claim_intent_absent` | Original assertion passed with the candidate-9 adapter |
| `tests/test_adversarial_b496.py::test_F04_namespace_initialization_race_is_explicitly_unresolved` | Original assertion passed with the candidate-9 adapter |
| `tests/test_manual_evidence_b48.py::test_real_intake_no_silent_inference_or_protected_rewrite` | Older source reconstructed and independently matched its original hash. Earlier assertion retained |
| `tests/test_monthly_b491.py::test_real_source_dry_run_and_global_preservation` | Older source reconstructed and independently matched its original hash. Earlier assertion retained |
| `tests/test_protocol_b49.py::test_preservation_and_genuine_recorder_off` | Older source reconstructed and independently matched its original hash. Earlier assertion retained |
| `tests/test_provenance_closure_b48_v3.py::test_no_source_review_or_preview_mutated_prior_seals_or_accounts` | Older source reconstructed and independently matched its original hash. Earlier assertion retained |
| `tests/test_rama_x_ax1.py::test_all_protected_research_models_accounts_and_ledger_preserved` | Older source reconstructed and independently matched its original hash. Earlier assertion retained |
| `paper_trading/tests/test_b0.py::test_every_pre_b0_file_preserved` | Original file version unavailable. Unresolved historical hash difference. Current ignore rule verified |
| `research/rama_live_completion/v1/test_completion.py::test_real_account_projection_and_sources_stay_isolated` | Current fixture passed with its original assertions |
| `research/rama_live_terminal_redesign/v1/test_api.py::test_eligible_fixture_valuation_uses_exact_paise_and_expires` | Current fixture passed with its original assertions |

The dated master was evaluated at its recorded acquisition timestamp and also rejected at current time. The valid quote fixture now supplies instrument key and quote ID. Each missing-field case remains in the active suite.

The five older frontend hashes match the same archived source version. The current frontend matches the 24 November entry version. Baseline paths, recorded file timestamps, exact hashes, and original and current testcase identities are in the [per-node receipt](../final_test_results/python_result.json).

## Historical expected failures

All seven original strict expected failures reproduced against the B4.9.1 implementation in `research/monthly_b491`. Their issues remain attributed to that version. The evaluation app does not execute that recorder.

| Original node | Reason | Current or retained regression |
| --- | --- | --- |
| `tests/test_safety_b493_legacy.py::test_F01_legacy_rejected_outcome_must_not_score` | B492-F01 sealed outcome drops provenance blocker | Older source-provenance rejection is checked by repaired finality and outcome guards. |
| `tests/test_safety_b493_legacy.py::test_F02_legacy_historical_action_correction_must_invalidate` | B492-F02 raw-identical action correction not propagated | The current B4.9.6 correction replay checks that a known action survives missing evidence. |
| `tests/test_safety_b493_legacy.py::test_F03_legacy_requires_deadline` | B492-F03 actual December1 calendar lacks five-session deadline | Candidate 7's retained F03 calendar test exercises the required deadline field. Candidate 9 uses the preserved dependency binding. |
| `tests/test_safety_b493_legacy.py::test_F04_legacy_abstention_must_be_durable` | B492-F04 abstention is stdout only | The current B4.9.4 durable rejection and B4.9.6 intent acknowledgement replays pass. |
| `tests/test_safety_b493_legacy.py::test_F05_legacy_empty_cap_count` | B492-F05 empty experiment has no cap accounting | Candidate 7's retained F05/F06 scheduled-slot tests cover the cap. Candidate 9 inherits that implementation path. |
| `tests/test_safety_b493_legacy.py::test_F06_legacy_terminal_must_survive_source_loss` | B492-F06 terminal sample recalculates and can reopen | Candidate 9 independently exercised terminal correction and immutable receipt prefix behavior. |
| `tests/test_safety_b493_legacy.py::test_F07_legacy_dependency_closure` | B492-F07 normalizer absent from runtime pins | Candidate 9's fresh dependency-change adversary passed. Its sealed processing pins bind the normalizer. |
