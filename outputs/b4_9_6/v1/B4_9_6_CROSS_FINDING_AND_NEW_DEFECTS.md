# B4.9.6 — Counterexamples and cross-component interactions

## B496-N01 — HIGH: Composite finality omits late consumed history observations

Observed: Early cutoff receipts 16:50:07 and review 16:51; consumed history receipts 17:10:07; candidate 6 accepts prediction and outcome.

Cause/effect: The source hash proof covers files whose relevant receipt availability was not causally checked against the composite endorsement.

Code: `research/safety_b495/finality.py:10`, `research/monthly_b491/ingress.py:93`, `research/safety_b495/adapter.py:142`.

Scope/uncertainty: No invented TTL or required freshness for static identity claims; this challenges current composite finality and later consumed provider history; no genuine incorrect price is alleged.

## B496-N02 — HIGH: Mixed valid/unsupported actions plus a same-symbol gap erase a known correction

Observed: Source-bound historical Dividend plus unresolved action and missing raw receipts yields changed=false, known={}, no invalidation; later clean review restores matched_months from 0 to 1.

Cause/effect: Valid positive correction is gated by all events being supported, then the action-mask fallback is suppressed by incompleteness; known history is lost.

Code: `research/safety_b495/dependencies.py:25`, `research/safety_b495/dependencies.py:37`, `research/safety_b495/adapter.py:177`.

Scope/uncertainty: Raw files remain unchanged; the other-symbol-gap contrast invalidates correctly. Unsupported structural action is not itself used as valid evidence.

## B496-N03 — MEDIUM: Batch response cache returns accepted metrics after durable invalidation

Observed: mature_due retry returns cached B491_OUTCOME with non-null 40-name metrics after a persisted basis invalidation.

Cause/effect: Batch SUCCESS response lacks receipt_hash, so invalidation/current-dependency checks are skipped.

Code: `research/safety_b495/adapter.py:96`, `research/safety_b495/adapter.py:122`, `research/safety_b495/adapter.py:258`, `research/safety_b495/operations.py:69`.

Scope/uncertainty: evaluate correctly suppresses these metrics and no second outcome is appended; the defect is stale/unmarked batch output, not mutation of the old historical event or an executed trade.

## B496-N04 — LOW: Lost intent acknowledgement is falsely reported as intent absent

Observed: Intent transaction commits; response loss raises PersistenceUnresolved(intent_persisted=false), but the matching operation_id is present.

Cause/effect: Recovery metadata claims absence where commit result is ambiguous or already durable.

Code: `research/safety_b495/adapter.py:114`.

Scope/uncertainty: Exception remains explicitly unresolved and does not claim business success; this is inaccurate persistence attribution, not lost ledger data.

## B496-N05 — MEDIUM: Concurrent namespace initialization leaks an unattributed bare TypeError

Observed: A second authorized scratch attempt passes its initial empty-ledger read, then reads between schema creation and namespace INSERT; TypeError escapes initial intent write.

Cause/effect: No attributed reader intent/rejection and no explicit PersistenceUnresolved state for this unavailable initialization window.

Code: `research/prospective_b45/ledger.py:24`, `research/prospective_b45/ledger.py:42`, `research/safety_b495/adapter.py:73`, `research/safety_b495/adapter.py:114`.

Scope/uncertainty: Deterministic barriers pause actual scratch initialization only; writer completes and one prediction persists safely. No false scientific event, real account alteration or real-recorder call is alleged.

## Interaction assessment

F01×F02: hashing all sources does not causally validate every consumed receipt; batch response caching can also bypass the current invalidation checks applied to direct outcome retries. F02×F06: the terminal helper correctly excludes durably invalidated predictions, but an upstream failure to record known facts cannot be repaired by correct downstream exclusion logic. No separate terminal mutation defect was reproduced. F04×F05: durable ordinary rejections preserve attempted-slot accounting, but a bare exception during namespace initialization has neither an attributed reader intent nor explicit unresolved receipt. F04×F06: interrupted terminal INSERT rolls back and retries to one frozen snapshot; post-terminal corrections retain that snapshot. F03×F01: complete 20+5 coverage rejects missing January and damaged special-session mechanisms; valid calendars do not fix the missing late-history causal check. F07 pins exactly the flawed current bytes: correct dependency integrity does not prove correct logic.

Required direction for separately authorized remediation:review the exact scope/availability of all consumed source endorsements; preserve valid positive facts independently of unrelated unsupported action entries; make cached batch responses explicitly historical or revalidate current dependency state; represent uncertain intent commits truthfully; classify the namespace initialization window without silent history or bare exceptions. These are corrective recommendations, not changes implemented by this audit.
