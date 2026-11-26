B4.9.2 — Independent implementation and safety audit

Verdict: **FAIL for complete protocol/safety acceptance; prospective operation BLOCKED.** Current OFF enforcement and ledger isolation pass the bounded checks below. Three HIGH and four MEDIUM findings remain. The findings are independent of the five archived regression failures.

The audit reads the actual source. It does not infer correctness from engineering completion claims. A static counterexample is a code-path defect, not a claim that a genuine bad outcome has occurred. Runtime future prediction/outcome fixtures were not generated to demonstrate these findings. The exact evidence and reproduction limits are preserved in [read_only_checks.json](read_only_checks.json), [read_only_followup.json](read_only_followup.json) and [findings.json](findings.json).

| ID | Severity | Verdict | Finding |
| --- | --- | --- | --- |
| B492-F01 | HIGH | FAIL | Outcome admission discards mandatory evidence blockers |
| B492-F02 | HIGH | FAIL | Historical mask and support revisions do not invalidate the shared input basket |
| B492-F03 | HIGH | FAIL | Missing censoring-deadline calendar coverage disables the deadline |
| B492-F04 | MEDIUM | FAIL | Abstention reasons and the three-month review trigger lack a durable path |
| B492-F05 | MEDIUM | FAIL | The 180-month cap is not fully accounted for at admission boundaries |
| B492-F06 | MEDIUM | FAIL | A terminal primary sample is not durably frozen |
| B492-F07 | MEDIUM | FAIL | Runtime processing validation omits critical imported dependencies |

**B492-F01 — Outcome admission discards mandatory evidence blockers — HIGH / FAIL**

Registered requirement: Supported, source-bound identity/action/basis evidence is mandatory for every scored outcome; unavailable or unverified evidence must fail closed.

Actual implementation: Ingress adds SOURCE_PROVENANCE_UNVERIFIED, MIXED_CUTOFF_REVIEW and identity/basis SOURCE_NOT_BOUND_TO_REVIEW blockers. Outcome projects only supported flags and nonempty source_refs for identity/basis, and checks only blockers containing ACTION for action support. origin_verified and the other rejection reasons are not propagated. Prediction eligibility correctly rejects all blockers; maturation does not.

Effect and scope: A newly reviewed outcome row with unverified provenance, mixed review cutoff, or unbound identity/basis attribution can still reach valid-return/IC computation if the remaining bar and interval checks pass. No such genuine outcome exists now.

Evidence: [research/monthly_b491/ingress.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/ingress.py:79) (lines 79–89), [research/monthly_b491/adapter.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/adapter.py:181) (lines 181–196), [research/protocol_b49/core.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/protocol_b49/core.py:185) (lines 185–205).

Reproducibility: Reproduced by source AST data-flow inspection. Compare load_snapshot blocker construction with the exact observations[s] assignment stored in read_only_checks.json/static_witnesses/outcome_support_projection. No outcome generation or modified fixture was executed.

Corrective work requiring separate authorization: Apply a typed, fail-closed outcome admission decision to every relevant provenance/identity/action/basis/cutoff blocker; preserve pending/censoring reasons. Register changed processing and obtain separate authorization before any implementation.
**B492-F02 — Historical mask and support revisions do not invalidate the shared input basket — HIGH / FAIL**

Registered requirement: Changes to consumed inputs invalidate the committed cross-section because market/basket/rank features are shared. Retain original scores and append invalidation/revision lineage.

Actual implementation: input_changed is initialized false and becomes true only when a normalized historical raw bar hash differs. The candidate stores a hash of its input evidence but the outcome path does not compare the old and new screened-return masks, corporate-action semantics, or identity/basis support over the original full consumed lookback. The current mask is used only when admitting anchor-to-endpoint bars. Rehashing the old, unchanged source files does not detect a separately appended corrected review.

Effect and scope: A newly established Dividend/BuyBack effective inside the consumed lookback, away from the outcome interval, can change old feature and basket semantics while leaving every raw bar unchanged. The old comparison is not marked invalidated. A correction to identity/basis support in that old window has the same missing revalidation concern. This is distinct from raw-price revisions, which are propagated across the basket correctly.

Evidence: [research/monthly_b491/adapter.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/adapter.py:174) (lines 174–200), [research/monthly_b491/ingress.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/ingress.py:109) (lines 109–125), [research/protocol_b49/core.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/protocol_b49/core.py:127) (lines 127–164), [research/monthly_b491/evaluation.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/evaluation.py:35) (lines 35–45).

Reproducibility: The only assignments to input_changed and their source lines are captured verbatim in read_only_checks.json/static_witnesses/input_revision_assignments. Trace the independent mask computation and lack of a semantic comparison. Static counterexample path only; no event, score or label was manufactured.

Corrective work requiring separate authorization: Bind and compare the consumed admission masks, identity/unit/action support and return semantics for the original full window and basket. Append invalidation without rescoring or rescuing the original primary sample. Requires separately authorized code and a new processing/protocol registration.
**B492-F03 — Missing censoring-deadline calendar coverage disables the deadline — HIGH / FAIL**

Registered requirement: A missing label becomes censored after exactly five scheduled exchange sessions beyond the fixed endpoint; late evidence is sensitivity only. Unknown calendar coverage must fail closed.

Actual implementation: decision_window requires the 20-session endpoint but not the following five-session deadline. mature sets deadline=None when those rows are absent, sets late=False, and conditionally skips its late-evidence check. The actual saved 2026 calendar admits December 1 with endpoint December 29 but lacks the fifth subsequent session. It ends December 31.

Effect and scope: Missing labels can stay pending indefinitely, and evidence arriving after the intended deadline is not recognized as late when deadline=None. November 2 itself has a supported December 7 deadline; the defect appears at the year boundary and must be addressed before broader use.

Evidence: [research/protocol_b49/core.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/protocol_b49/core.py:52) (lines 52–63), [research/protocol_b49/core.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/protocol_b49/core.py:174) (lines 174–182), [research/protocol_b49/core.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/protocol_b49/core.py:187) (lines 187–210), [research/monthly_b491/calendar.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/calendar.py:67) (lines 67–81).

Reproducibility: Executed the original calendar_rows/decision_window AST functions on the existing calendar only: December 1 is accepted with 20 slots ending December 29. Independent date indexing shows deadline null. See read_only_followup.json/calendar_only_function_results and read_only_checks.json/calendar_windows. No prediction or maturation was invoked.

Corrective work requiring separate authorization: Require reviewed calendar coverage through the complete five-session deadline before admission and fail closed if that coverage is lost. Never invent a 2027 date or silently extend a label. Any new calendar/processing version and code repair require separate authorization.
**B492-F04 — Abstention reasons and the three-month review trigger lack a durable path — MEDIUM / FAIL**

Registered requirement: Log monthly abstentions, retain missing/negative evidence, and trigger operational review after three consecutive monthly abstentions without retuning.

Actual implementation: Preflight/terminal rejection returns an ABSTAIN object; the CLI prints it. The adapter appends only B491_PREDICTION and B491_OUTCOME. There is no durable monthly abstention receipt, reason history, consecutive-abstention counter or review trigger in this path. The under-15 test explicitly expects an empty event list. The evaluator can retain calendar gaps after a prediction exists, but cannot reconstruct their causes.

Effect and scope: The registered operating review cannot be enforced or audited from the implementation alone. An operator-maintained log could mitigate this only through a separately reviewed operating procedure; none is supplied as an enforced integration contract.

Evidence: [research/monthly_b491/adapter.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/adapter.py:123) (lines 123–145), [research/monthly_b491/operator.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/operator.py:17) (lines 17–29), [tests/test_monthly_b491.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/tests/test_monthly_b491.py:122) (lines 122–125).

Reproducibility: AST enumeration of all _append kinds and ABSTAIN returns is saved in read_only_checks.json/static_witnesses. The existing under-15 receipt confirms an abstention without a prediction. No abstention was appended during this audit.

Corrective work requiring separate authorization: Separately authorize an append-only operational receipt/review mechanism, or an explicit durable external operating procedure. Define what counts as a monthly abstention and how the three-month review is recorded. Preserve the no-partial-prediction behavior.
**B492-F05 — The 180-month cap is not fully accounted for at admission boundaries — MEDIUM / FAIL**

Registered requirement: Retain scheduled missing months and stop at 126 matched dates or the maximum 180 scheduled month slots.

Actual implementation: With no predictions, evaluate returns before computing any scheduled-month count. record defaults that missing count to zero. After at least one prediction, evaluate counts the current calendar month even before its scheduled opening; record rejects scheduled_month_slots>=180. Thus an experiment with no successful commitment has no cap accounting, while an existing experiment loses its 180th admission opportunity at the start of that month.

Effect and scope: The cap depends on whether an earlier prediction exists and can terminate one opportunity early. Future calendar registration is already required for multi-year operation; this is a lifecycle defect in the promised long-run orchestration, not an imminent 2026 activation.

Evidence: [research/monthly_b491/evaluation.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/evaluation.py:19) (lines 19–24), [research/monthly_b491/evaluation.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/evaluation.py:63) (lines 63–75), [research/monthly_b491/adapter.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/adapter.py:130) (lines 130–135).

Reproducibility: Executed the original evaluate AST on the actual 47-event genuine ledger: it returns NO_GENUINE_PREDICTIONS with no scheduled_month_slots field. The current-month period_range and >=180 admission branch are directly inspectable. No hypothetical future event series was constructed.

Corrective work requiring separate authorization: Bind the experiment start independently of successful predictions, define elapsed versus current eligible slots precisely, and enforce the inclusive 180-slot boundary consistently. Requires separate authorization and reviewed lifecycle semantics.
**B492-F06 — A terminal primary sample is not durably frozen — MEDIUM / FAIL**

Registered requirement: One formal terminal primary assessment at the first 126 matched monthly dates or the 180-slot cap; no reopening collection in response to evolving results.

Actual implementation: Each evaluate call selects the latest outcomes and recomputes which dates constitute the first 126 valid months. The next record call uses that current count as its stop guard. No terminal event/snapshot or durable stopped state exists in the adapter. If a previously terminal source becomes unavailable or a later assessment invalidates one date, the count can fall below 126 and the guard can permit another date under the same experiment.

Effect and scope: Good source invalidation can unintentionally reopen the primary collection window and change the originally terminal sample. Original outcome records are append-only, but that alone does not seal a terminal analysis. No genuine sample has reached any terminal threshold.

Evidence: [research/monthly_b491/evaluation.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/evaluation.py:25) (lines 25–45), [research/monthly_b491/evaluation.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/evaluation.py:63) (lines 63–85), [research/monthly_b491/adapter.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/adapter.py:130) (lines 130–135).

Reproducibility: Static lifecycle trace: latest-outcome selection -> source invalidation -> matched_months recomputation -> next record admission. The complete append-kind enumeration contains no terminal marker. No 126-month sample or statistical experiment was generated.

Corrective work requiring separate authorization: Durably bind terminal sample membership and the stopped state. Later invalidations/corrections should retain the original assessment and produce explicit amendments/sensitivities, not silently restart collection. Define the policy before approval and authorize code/registration separately.
**B492-F07 — Runtime processing validation omits critical imported dependencies — MEDIUM / FAIL**

Registered requirement: The approved processing identity must detect changed scoring/normalization/calendar inputs before admission, with new versions for material code changes.

Actual implementation: The normalizer research/prospective_b45/data.py is called by ingress but absent from both code_hashes and base_code_hashes checked at runtime. It is recorded in the old frozen manifest, whose code_hashes are not iterated by this admission validator. Other directly imported control dependencies such as protocol_b49/registry.py and nse_data_recovery/controls.py are also outside the pin sets. The completion seals/manual preservation checks cover current bytes, but admission does not verify those seals.

Effect and scope: A change to normalization or a critical omitted helper can change new processing behavior without the current registered processing validator rejecting it. All inspected current dependencies match their archived bytes; this finding identifies an incomplete detection boundary, not evidence of tampering.

Evidence: [research/monthly_b491/ingress.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/ingress.py:14) (lines 14–19), [research/monthly_b491/registry.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/registry.py:58) (lines 58–67), [research/protocol_b49/core.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/protocol_b49/core.py:17) (lines 17–34), [research/prospective_b45/data.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/prospective_b45/data.py:27) (lines 27–35).

Reproducibility: Set membership and current hashes are recorded in read_only_checks.json/critical_dependency_pin_coverage. Compare the actual normalize import and validator loops. No file was changed to demonstrate the gap.

Corrective work requiring separate authorization: Define and validate a reviewed dependency closure, including material calendar source products, normalization and control helpers; retain all original files. A new registration is required for changed runtime bindings, even if model mathematics remain identical.

**Controls that pass within the inspected boundary**

| Control | Verdict and evidence |
| --- | --- |
| Exact current OFF state | PASS. Config is OFF, paused, with null design/passive references and first signal. The original _approved/record/outcome/mature_due AST guard paths reject before any event or writer access. See read_only_checks.json/executed_original_off_guards. This is a bounded guard check rather than a full adapter execution. |
| Two separate approvals | PASS by source inspection: approved true, distinct kinds/namespaces/files, exact model/protocol/processing/ledger scope, registration-before-design-before-activation-before-use, expiry and PASSIVE_ONLY/no-trading checks. [research/monthly_b491/adapter.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/adapter.py:45). Existing generic MODE ON is not consulted. |
| No backfill / future-data clock | PASS in admission path: first actual exchange session, immediately preceding close, now after cutoff completion and source availability, strictly before signal open; future receipt/review times reject. Current default calendar review would be stale for October 30. [research/monthly_b491/adapter.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/adapter.py:94), [research/protocol_b49/core.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/protocol_b49/core.py:109), [research/monthly_b491/ingress.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/ingress.py:34). No preflight or score was generated in this audit. |
| Source namespace and stability | PASS in prediction intake: REAL cannot consume SYNTHETIC_QA; two receipts, matching key and allowed daily HTTPS path, hash-bound payloads, final-close support and stable post-floor observations at least two seconds apart. Prediction rows with any blockers are excluded. Outcome propagation remains FAIL under F01. |
| Calendar structure | PASS for fixed 2026 schedule checks: compare complete months, session order/set, mechanism times and November 8 table. Decision and endpoint calendar reviews must postdate their completion floors. This does not independently authenticate a new notice review or resolve 2027 coverage. F03 remains. |
| Atomic cross-section writes | PASS by source inspection: BEGIN IMMEDIATE, full-chain read, expected-head check, exact existing-key consistency, guard under lock, timestamp acquisition, single INSERT, commit or rollback, unique key. [research/monthly_b491/commit.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/commit.py:8). No actual write/crash was induced. |
| Crash / duplicate recovery | PASS within code and archived evidence: pre-/during-commit failure rolls back; acknowledged-lost committed event is found by exact decision key and snapshot; retries do not insert another cross-section; read recovery after open is not a new prediction. Archived adversaries remain in [tests/test_monthly_b491.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/tests/test_monthly_b491.py:177). Actual power-loss/fsync durability is not independently certified. |
| Ledger/account isolation | PASS in inspected path: genuine destination resolves to the dedicated research ledger; QA targets under application runtime reject; ledger namespace must match; existing account schemas are rejected. No account/fill/broker writer occurs in adapter methods. [research/monthly_b491/adapter.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/monthly_b491/adapter.py:29), [research/prospective_b45/ledger.py](/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/research/prospective_b45/ledger.py:18). No scheduler or app UI/API connection was found. |
| Existing raw-bar and source invalidation | PASS for implemented cases: any changed consumed raw bar invalidates the whole comparison; changed/missing bound source bytes suppress primary and secondary metrics; late rescue of already censored labels is sensitivity-only. F02 describes semantic corrections not covered by this mechanism. |
| Null rather than fabricated metrics | PASS: actual genuine event list evaluates to NO_GENUINE_PREDICTIONS, zero predictions, null IC/formal inference/P&L. No prediction or outcome events exist in the genuine ledger. |

**Unresolved risks and required interpretation**

- Local receipt hashes do not prove a provider response or substantive official evidence review occurred. This design explicitly relies on an operator verifying actual acquisition and identity/action/basis support. No public preregistration, external human approval or privileged-administrator resistance is established.
- Source review timestamps are checked as available before consumption; the schema does not itself prove the reviewer examined every later receipt or correctly interpreted every supporting document. Fresh substantive decision/endpoint reviews remain mandatory.
- Non-overlap sensitivity is selected inside the metrics-valid branch (evaluation.py lines 46–50). Its selected dates can change when label validity changes. Clarify before design approval whether the greedy subset must be fixed from all committed horizons before label validity, or from scorable horizons. Do not choose an interpretation after genuine outcomes.
- monthly_statistics returns the generic FIXED_TERMINAL_MANUAL_REVIEW_NO_AUTOMATIC_PROMOTION label whenever it can compute inference (core.py lines 248–250). It does not encode a separate pass/fail for the registered positive-mean, positive-lower-bound and p<.05 conditions. Treat the label as an analysis-state indicator; it is not evidence those conditions passed. No automatic trading or model promotion exists.
- The event timestamp is acquired under lock before INSERT, not independently attested durable storage time. Checks cannot certify actual future transaction durability or provider/exchange finality.

No repair, configuration change, approval receipt or genuine ledger event was created. Any correction must be separately authorized, versioned and re-audited while preserving revision 4 and the original results.
