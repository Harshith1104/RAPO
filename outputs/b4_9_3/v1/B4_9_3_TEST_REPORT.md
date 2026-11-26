# B4.9.3 — Executed validation

- Final focused: **59 passed, 0 failed, 7 expected legacy failures, 0 ordinary skips**.
- Complete Python: **1070 passed, 5 failed, 7 expected legacy failures, 0 ordinary skips**. This suite is **not all green**.
- C++Release: **5/5 passed**. Existing binaries/targets; no C++changes.
- Frontend production build/tests and Firefox application acceptance were not rerun: no UI/API contract changed. Prior 87 frontend passes are historical evidence, not new validation.
- New functional failures in the final suite: **0**. Initial and diagnostic failures are preserved and explained, not erased.

The five archived exceptions remain separate: one pre-B0`.gitignore`hash mismatch and four old runtime-account baseline assertions on`b0.sqlite3`. The prior user acknowledgment and B492 independent hash attribution remain untouched. Current B493 before/after account hashes match; no restore, ignore-rule relaxation, old-baseline rebase or test weakening was used. Exact final failure IDs are in `regression_receipt.json` and raw XML/logs.

All mutable tests use pytest temporary files/DRY_RUN ledgers, with namespaceSYNTHETIC_QA and explicit fake-approval labels. No user account DB or genuine research ledger was used as test storage. A real-mode OFF guard was checked without entering a writer; no live recorder/maturation or real score generation was executed. Existing broad-suite numerical fits are old isolated test fixtures, not new research fitting/backtests. Local engineering self-tests do not constitute independent safety acceptance.

Reproduce in the existing virtual environment:

```sh
.venv/bin/python -m pytest -q tests/test_safety_b493.py tests/test_safety_b493_legacy.py
.venv/bin/python -m pytest --runxfail -q tests/test_safety_b493_legacy.py  # deliberately fails7legacy cases
.venv/bin/python -m pytest -q
ctest --test-dir hft_engine/build-release --output-on-failure
```

Do not rerun one-shot binding/report publishers over this output version. No activation command is provided.
