# B4.9.4 — Cross-cutting counterexamples

## B494-N01 — HIGH: Stale finality/action-scope review accepted for a later endpoint

Observed: Review timestampOctober28supports November30final daily closes/actions;assessment MATURED,n40.

Source: `research/monthly_b491/ingress.py:65`, `research/safety_b493/adapter.py:161`, `research/protocol_b49/core.py:198`.

Required corrective direction (NOT implemented): Separate static identity/basis assertions from session finality and complete action-scope review;bind their availability to relevant actual source receipts and completed session.

## B494-N02 — HIGH: Incomplete dependency suppresses a simultaneously known correction

Observed: changed=true,incomplete=true,no durable invalidation,previous matched_months1 and IC retained;raw archives byte-identical.

Source: `research/safety_b493/adapter.py:129`, `research/safety_b493/evaluation.py:14`.

Required corrective direction (NOT implemented): Distinguish unknown components from established scoped corrections;durably invalidate known affected conclusions without requiring every other source to be available.

## B494-N03 — MEDIUM: Append-time safety rejection loses authorized attempt/abstention history

Observed: SOURCE_CHANGED_BEFORE_APPEND raised;no prediction,START,abstention or durable attempt.

Source: `research/safety_b493/adapter.py:55`, `research/safety_b493/adapter.py:128`.

Required corrective direction (NOT implemented): Provide an authorized durable operational intent/result path for precommit/under-lock rejections;never fabricate a prediction or bypass OFF on logging failures.

## B494-N04 — MEDIUM: Invalidated/no-outcome prediction prevents terminal latch at cap

Observed: START,PREDICTION,INVALIDATION,CHECKPOINT;180cap_closed=true;frozen_primary=null.

Source: `research/safety_b493/lifecycle.py:64`, `research/safety_b493/adapter.py:168`.

Required corrective direction (NOT implemented): Treat a definitive input invalidation as a terminally resolved exclusion under explicit reviewed rules;freeze membership/exclusions at the cap without requiring invented accepted outcomes.

## Interactions and impact

F02×F06: known input invalidation can either be lost when another source is missing,retaining stale matched evaluation,or be recorded but leave a no-outcome prediction unresolved forever at the cap. These are different failure paths,not duplicate descriptions. F01×F04: source admission can reject correctly while losing the operational record; fail-closed prediction safety is not equivalent to durable abstention history. F03×F05: monthly counting does not supply missing official sessions; December1must remain blocked despite any available monthly slot. F07×candidate5: byte integrity of this exact source passes,but correctly hashed code can still implement the four wrong decisions above. New registration cannot turn a flawed implementation into a safe one.

The5newfailed assertions are unmarked ordinary failures: one stale-review case,two correction-plus-missing variants,one append-rejection history case,one terminal-cap case. All5repeated in fresh fixtures. Two HIGH issues can preserve or admit scientifically unsupported evaluation. Two MEDIUM issues compromise audit completeness or terminal lifecycle. No genuine wrong label,account loss or executed trade is alleged; genuine counts remain zero. These are residual/newly demonstrated gaps,not evidence that B493caused every underlying issue.
