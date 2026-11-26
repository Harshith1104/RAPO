B4.9.2 — Final independent protocol and safety audit verdict

**FAIL — B4.9.1 does not yet satisfy complete independent protocol/safety acceptance. Prospective operation is BLOCKED.** The authorized inspection and additive reporting are complete. Seven implementation findings remain: three HIGH and four MEDIUM. No repairs were implemented.

| Dimension | Verdict | Exact supporting evidence |
| --- | --- | --- |
| Current protocol identity and written scientific conventions | PASS, not approval | Revision 4; canonical protocol hash `34300e0a83397a0854a7fb15eaf91265203ede3269edeb68a2aeac796f852b1c` and processing hash `6dfb0916182ed78d94fdf0b459e8837481b5374cca648c4b80777ce26cb27ae4` match registration/configuration. Exact original 40 identities and fixed 16 match sealed matrices; all eight scientific sections compared with revision 2 are unchanged. Frozen model file/artifact match. See [protocol conformance](B4_9_2_PROTOCOL_CONFORMANCE.md) and read_only_checks.json. |
| Complete implementation conformance | FAIL | F01–F07 below; source lines, reasoning, consequences and separate-authorization corrective work in [implementation safety audit](B4_9_2_IMPLEMENTATION_SAFETY_AUDIT.md) and findings.json. |
| Current approval/OFF boundary | PASS | Registry approval=false/activation=false; config OFF, paused, design/passive references null, first signal null. Original extracted entry guards reject at RECORDER_OFF_OR_PAUSED before event/writer access. Not a full live integration or activation test. |
| Genuine evidence | PASS for absence, no performance claim | Actual dedicated ledger: 47 events, valid independently recomputed chain, zero predictions/outcomes, zero new genuine events. Actual no-prediction evaluator returns null IC/formal inference/P&L. Head `4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b` unchanged. |
| Five archived validation failure explanations | PASS for attribution; full archived suite remains FAIL | Independent hashes reproduce only .gitignore for the pre-B0 assertion and b0.sqlite3 for each of four runtime assertions. User-confirmed activity receipt and current/post-activity hashes agree. No tests/baselines weakened or accounts restored. [Failure review](B4_9_2_VALIDATION_FAILURE_REVIEW.md). |
| November 2 prospective decision | BLOCKED | No design or passive approvals; actual October 26–30 completed observations and fresh scoped/provider/calendar reviews are future/unavailable on October 25. Findings also require separately authorized resolution. [Conditional requirements](B4_9_2_NOVEMBER2_CONDITIONAL_REQUIREMENTS.md). |
| Preservation during B4.9.2 | PASS | All 5,343 initially inventoried existing files match; all 130 recursively inventoried runtime files unchanged with no additions/deletions. B49 66/66, B48 V3 89/89 and B491 1,496/1,496 sealed members match. .env metadata unchanged; contents not read/hashed. [Preservation receipt](preservation_after.json). |
| Git status | BLOCKED / unavailable | Empty .git, git status reports not a repository. No Git cleanliness or complete uncommitted-change claim. |

| Finding | Severity | Verdict | Defect |
| --- | --- | --- | --- |
| B492-F01 | HIGH | FAIL | Outcome admission discards mandatory evidence blockers |
| B492-F02 | HIGH | FAIL | Historical mask and support revisions do not invalidate the shared input basket |
| B492-F03 | HIGH | FAIL | Missing censoring-deadline calendar coverage disables the deadline |
| B492-F04 | MEDIUM | FAIL | Abstention reasons and the three-month review trigger lack a durable path |
| B492-F05 | MEDIUM | FAIL | The 180-month cap is not fully accounted for at admission boundaries |
| B492-F06 | MEDIUM | FAIL | A terminal primary sample is not durably frozen |
| B492-F07 | MEDIUM | FAIL | Runtime processing validation omits critical imported dependencies |

F01 can admit outcome evidence despite provenance/cutoff/attribution rejection reasons. F02 misses a correction to consumed action masks or identity/basis semantics when raw bars remain unchanged. F03 disables five-session censoring when deadline calendar rows are absent: the actual calendar-only function accepts December 1 with December 29 endpoint but no supported deadline beyond December 31. These affect potential future primary label validity and independently prevent safety acceptance. November's planned endpoint/deadline remain November 30/December 7; no November observation was generated.

F04 concerns durable abstention/review history; F05 concerns empty-experiment and inclusive cap accounting; F06 concerns reopening/changing a terminal sample after invalidation; F07 concerns omitted material imported dependencies in runtime hash validation. These remain genuine implementation/workflow gaps even though the five archived failed assertions have separate preservation causes.

The written Top-10 convention is correctly 9% per selected stock plus 10% cash, matching all 33 archived B_ridge target groups. The author's fully invested Top-10 mean is a distinct source benchmark. The monthly prospective IC design explicitly differs from historical daily IC. Neither requires a retrospective economics rewrite. Dynamic-40 eligibility is evidence-driven with minimum 15, not permanently fixed to the old 33. The 16-stock cohort is secondary and uses primary committed scores.

Reproducibility is bounded and explicit: standard-library byte/chain comparisons, source AST/data-flow witnesses, calendar-only function execution, actual zero-prediction evaluation and independent arithmetic on existing saved synthetic labels. No future fixture or genuine decision was simulated; no candidate/maturation/model or bootstrap generator was run. Archived transaction/crash tests were inspected, not rerun. The [method report](B4_9_2_METHOD_AND_REPRODUCIBILITY.md) includes the executed checker source and its initial corrected missing-outcome assumption. No separate external human/model reviewer or live acceptance is claimed.

All corrective work requires separate authorization. Preserve unapproved revision 4 and its seals; changed processing bindings must receive new immutable registration and re-audit. This audit approves no design, recorder, trade, model refit or historical experiment. Local receipt hashes remain subject to substantive operator review and privileged-administrator limitations. Historical selection/survivor/publication-vintage limitations and the long 126-month evidence requirement remain.

Only additive B4.9.2 reports/receipts were written in this repository. The recorder stays OFF, revision 4 stays UNAPPROVED, all prior reports and databases are preserved, and genuine prediction/outcome counts stay ZERO. The new [completion receipt](completion_receipt.json) seals closed audit files and does not hash itself or claim an external timestamp.
