# B4.9.5 — Full validation and archived failure reconciliation

| Executed run | Passed | Failed | Expected legacy failures | Ordinary skips |
| --- | ---: | ---: | ---: | ---: |
| Original residual reproduction | 0 | 5 | 0 | 0 |
| Published candidate 6 focused | 56 | 0 | 0 | 0 |
| Complete Python suite | 1148 | 10 | 7 | 0 |
| C++ Release ctest | 5 | 0 | 0 | 0 |

The full Python suite is **NOT all green**. Five failures are unchanged B494 adversaries against sealed candidate 5, whose defective source was deliberately preserved. Five are previous archival/account assertions: pre-B0 `.gitignore` differs due retained secret-ignore protection; four old runtime checkpoints differ only at `paper_trading/runtime/b0.sqlite3`, attributed to user-confirmed app use. All five causes are recomputed independently in `archived_failure_reconciliation.json`. No baseline was rebased, database restored or test removed. Seven strict expected failures continue to demonstrate legacy B491 defects. No unexpected failure, new-candidate failure or ordinary skip was found. `regression_receipt.json` lists every test and classifies these groups separately.

The run retained 31 dependency deprecation warnings: one Starlette/httpx TestClient warning and 30 hmmlearn/NumPy array-shape warnings from unchanged synthetic unit tests. No dependency was upgraded or warning suppressed. Full-suite elapsed time was 367.33 seconds; published-candidate focused elapsed time was 93.34 seconds.

Commands actually executed (logs retained):
```sh
.venv/bin/python -m pytest -q tests/test_safety_b495.py --junitxml=outputs/b4_9_5/v1/targeted_final.xml -o junit_family=xunit1
.venv/bin/python -m pytest -q --junitxml=outputs/b4_9_5/v1/python_full.xml -o junit_family=xunit1
ctest --test-dir hft_engine/build-release --output-on-failure
```

Frontend production/browser checks were not rerun: no UI/API/frontend source changed. No browser verification claim. Existing full tests exercise prior components with synthetic fixtures; no model-training experiment or real trading run was invoked. C++ results are actual preservation checks, not inferred from earlier phases.

Persistence recovery: preserve the exception operation_id and explicit `intent_persisted` state (true/false/unknown). Restore storage availability without editing events, then inspect the append-only chain and intent/result. A completed accepted result is read recovery, not duplicate business execution. A pending authorized attempt may retry identical unchanged inputs only while the original decision is still permissible; validation runs again. After opening, no prediction backfill is allowed. Explicit `resolve_failed_attempt(operation_id, reason)` records audit abandonment under current approval only, never a fabricated prediction/outcome. OFF/approval revocation prevents even this write: leave the attempt explicitly unresolved. No method here authorizes genuine candidate 6 use; this procedure is for isolated tests and a separately reviewed future release.
