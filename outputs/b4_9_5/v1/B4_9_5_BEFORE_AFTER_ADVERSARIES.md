# B4.9.5 — Executed before/after evidence

Original run: **5 failed / 0 passed**,22 deselected, against unchanged candidate 5 (`before_adversaries.log/xml`). These are F01 stale review, F02 missing dependency plus known correction (two variants), F04 source change before append losing history, and F06 invalidated/no-outcome cap freeze. Original stack traces and assertion witnesses are retained.

| Exact adversary | Original observed behavior | Candidate 6 observed behavior |
| --- | --- | --- |
| F01 review October 28 endorses November 30 endpoint | MATURED,n 40 | No accepted metrics; no matured outcome |
| F02 known correction + missing other security source | matched 1,no invalidation | matched 0,durable invalidation,explicit unknown component |
| F02 known correction + missing same security source | matched 1,no invalidation | matched 0,durable invalidation,explicit unknown component |
| F04 source changes just before append | No ledger events | START,intent,abstention,result;zero predictions |
| F06 invalidated prediction without outcome at cap | cap closed,terminal null | Durable terminal,empty valid membership,explicit exclusion,no invented outcome |

`before_after_witnesses.json` records the original and repaired test-emitted values, with the source XML retaining complete failure traces. These are synthetic adversarial observations, not genuine research outcomes.

Published candidate 6 focused run: **56 passed / 0 failed / 0 xfail / 0 ordinary skips**, including all five exact original counterexamples and materially different tests. `targeted_final.xml` enumerates every case. Earlier completed engineering runs are retained as separate attempts, not pooled into a unique-test count. `targeted_attempt5.log` is empty and has no completion evidence; it contributes no pass claim.

Additional challenges include causal same-day second receipts, commit-time fingerprint/source changes, concurrent known invalidation, stale cached receipts, later source versions, partial action exports, corrected identity/basis, unknown-after-known history, excluded-symbol and future-action isolation, failed storage and ACK-loss ambiguity, process restart, malformed sources, concurrent duplicate/conflicting attempts, cap 179/180/181, interrupted freeze, invalidation at/after cap and copied code tampering. Test fixtures use no authentic future market data.

Reproduce using NEW log destinations: `.venv/bin/python -m pytest -q tests/test_safety_b495.py -o junit_family=xunit1`. The preserved `tests/test_adversarial_b494.py` deliberately remains red against candidate 5. Do not overwrite earlier XML/logs or run one-shot freeze/publication into this occupied version.
