# B4.9.4 — Executed tests and reproduction

Fresh independent suite: **22passed,5failed,0xfail,0skips** (27cases). The5counterexamples were repeated: **5failed,22deselected**,no new skip/xfail marking. These are findings,not a green audit.

Original repaired suite rerun: **59passed,7expected legacy failures,0ordinary failures,0ordinary skips**. With expected-failure markers disabled, the preserved legacy module produced **7actual failures**. Their traces match the intended vulnerable assertions/absent field,not errors introduced by a new fixture. Thus the7legacy xfails are genuine known pre-repair regressions,not newly failing repaired tests hidden by marking. This coexistence with5newordinary failures refutes complete safety closure without disputing the59oldpasses.

The archived full Python result1070passed/5failed/7xfail was NOT rerun here. Its five failure causes were independently reconstructed by hashing each actual baseline: `.gitignore`only for pre-B0, `b0.sqlite3`only for each of the four old runtime assertions. Every corresponding protected research comparison still matches. This is attribution/reconciliation,not changing failed assertions to pass. Current account hash matches the prior user-confirmed app activity receipt. No restore or secret-ignore weakening.

No fresh frontend/build/browser/C++suite was executed: this is an audit-only change with no UI/API/engine implementation edits. Historical results remain historical. XML/logs and machine `regression_receipt.json` contain every test and witness. Separate test runs are not pooled into a misleading unique-case pass count.

```sh
.venv/bin/python -m pytest -q tests/test_adversarial_b494.py -o junit_family=xunit1
.venv/bin/python -m pytest -q tests/test_safety_b493.py tests/test_safety_b493_legacy.py
.venv/bin/python -m pytest --runxfail -q tests/test_safety_b493_legacy.py
```

The first command deliberately exposes5unfixed safety failures;the last exposes7legacy failures. Use new log/XML destinations if reproducing;do not overwrite this audit version or rerun one-shot publication. No activation command exists here. The audit did not silently repair discovered problems or weaken any existing test.
