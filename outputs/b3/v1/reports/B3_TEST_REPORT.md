# B3 test and preservation report — v1, 2026-10-23

All counts below are executed results, not inferred from prior reports.

| Check | Actual result |
| --- | --- |
| Complete Python regression | **600 passed, one failed**, 31 warnings, 163.70 seconds |
| New B3 backend regressions | **46 passed**, final focused rerun 7.74 seconds |
| Existing B2 backend tests | **44 passed**, also included in complete suite |
| Frontend tests | **44 passed**, zero failed; 32 existing + 12 new |
| TypeScript + Vite production build | PASS |
| C++ Release build | PASS, no engine changes required |
| C++ Release CTest | **Five of five passed**, final rerun 0.16 seconds |
| Actual Firefox acceptance | **Nine grouped checks passed** |
| Dependency check | No broken requirements |
| Original protected inventory | **1,259/1,260 identical**, only `.gitignore` differs |
| Sealed B2 non-application artifacts | No unexpected changes |
| Original ledger engine/migration/regression tests | Hash-identical |
| Credential scan | Zero actual-token matches in scanned application/B3 evidence/frontend assets |

## Exact failing regression

`paper_trading/tests/test_b0.py::test_every_pre_b0_file_preserved` compares `.gitignore` with the frozen pre-B0 manifest. The discrepancy was measured **before B3 edits**. Current SHA-256 is `60a7d47387e4bb3418cd9d1882aa2705d70e2cabf560993a6bf054ea63ebb355`; frozen expected hash is `3f67a50b515f2faaafd57ea96f30c2370a41c65a4656d4c35b6ec4b079128411`.

The existing `.env` ignore protection and 0600 private file were preserved. Neither the original strict test nor its frozen manifest was weakened, rebased or removed. No all-green suite or 1,260-file hash identity is claimed. Resolving this requires an explicitly approved preservation-policy amendment, not removal of secret protection or silent alteration of historical evidence.

## Coverage

B3 tests cover secure configuration, no secret repr/interpolation, missing/rejected/forbidden authentication, safe endpoint validation, official schema hash/descriptor, official instrument filtering/ambiguity, timestamp units, duplicates, malformed/future/out-of-order frames, status/CAS/indicative/stale/disconnected rejection, new endpoint on reconnect, binary subscription recovery, queue/frame limits, shutdown, explicit source contracts, mode separation, exact fees, insufficient cash/shares, frozen review, changed-price rejection, committed idempotency, concurrent identical and distinct orders, restart persistence, balanced ledger, bounded operational retention, optional audit permission/whitelisting/retention, CORS and absent broker routes.

Tests use clearly synthetic packets serialized by official generated classes. Real connectivity and browser evidence are reported separately. A long-running production soak, all possible provider error bodies and real holiday/CAS transitions are not claimed. Warnings are the existing FastAPI/Starlette test-client and NumPy/hmmlearn deprecations; no warning suppression was added.

## Reproduction

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m pytest paper_trading/tests/test_b3.py -q
npm --prefix paper_trading/frontend test
npm --prefix paper_trading/frontend run build
cmake --build hft_engine/build-release -j2
ctest --test-dir hft_engine/build-release --output-on-failure
.venv/bin/python -m pip check
.venv/bin/python -m paper_trading.verify_b3_integrity
```

The final integrity command deliberately exits nonzero for the known preservation mismatch rather than masking it. Existing historical research artifacts, original regression files and baseline manifests remain untouched. No historical forecasting, backtest, alpha selection, MVO optimization or production HMM refit was performed by B3.
