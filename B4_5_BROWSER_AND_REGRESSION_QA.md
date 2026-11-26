# B4.5 — browser and regression QA

## Executed final results

| Check | Result | Receipt |
|---|---|---|
| Complete Python suite | **732 passed,1 failed**,31 warnings;160.82seconds | [Final log](outputs/b4_5/v1/python_full_verified.log) |
| New B4.5 cases within full suite | **47 passed** | `research/prospective_b45/tests/test_prospective.py` |
| Frontend tests | **78 passed,0 failed** | [Log](outputs/b4_5/v1/frontend_tests.log) |
| TypeScript + production build | **Passed**; existing motion-library directive warnings | [Log](outputs/b4_5/v1/frontend_build_final.log) |
| C++ Release | **5/5 targets passed** | [Log](outputs/b4_5/v1/cpp_release.log) |
| Actual Firefox acceptance | **Passed**, headless Firefox, not HTTP-only | [Final receipt](outputs/b4_5/v1/browser-v3/acceptance.json) |
| Synthetic complete research chain | **Passed**, isolated clock and database | [Receipt](outputs/b4_5/v1/dry-run-v1/acceptance.json) |
| Archived frozen-score arithmetic | **20/20 reproduced; max error0.0** | [Receipt](outputs/b4_5/v1/frozen_arithmetic_check.json) |

The sole final Python failure is the existing `test_every_pre_b0_file_preserved` `.gitignore` mismatch. It predates B4.5; the required `.env` ignore rule remains present. No test or preservation baseline was weakened to hide it. Earlier working runs and fixture-timestamp corrections are retained in separate logs; one intermediate run also detected processing-code changes while implementation was still in flight. The final suite ran after frozen processing edits stopped and has no new failing case.

New cases cover malformed/partial/missing candles, duplicates/revisions, stale/future/out-of-order observations, holidays and special sessions, unsafe completion policy, authorization/outage/rate-limit bounded handling, identity mismatch/delisting/rename/reorganization, action absence uncertainty, unit jumps, insufficient history/cross-section, frozen hash/horizon changes, future-label exclusion, concurrent duplicates, input-snapshot races, rollback, trigger/hash tampering, restart, early/missing/revised outcomes, overlap-aware evaluation, fixture isolation, read-only API bounds and mistaken account paths.

## Browser proof

Final test used API `http://127.0.0.1:8010` and Vite `http://127.0.0.1:5174/strategy`. Firefox displayed actual stored Upstox research receipts, OFF/zero-genuine counts, missing feature evidence and null prospective performance. Trusted clicks exercised refresh, event pagination and exclusions. Screenshots were inspected in dark/light themes;375/768/1440px checks found no document overflow. The design skills guided semantic status/error/empty states while retaining Midnight Glass tokens and Manrope; no platform redesign or new decorative animation.

The isolated test account executed browser BUY5/SELL2/mobile SELL1 for WIPRO with synthetic data, integer-paise fees and balanced journal checks. Backend restart preserved the test account and exact research status. Deliberate disconnect/quote expiry blocked order review. Untrusted-origin CORS was denied; mutation of research status was rejected. No authorized-live account was initialized or broker order submitted.

Final console errors: five expected WebSocket connection failures during deliberate stop/restart/expiry; no component/font errors. Earlier browser-v1's canceled dynamic-import/font messages are retained, not represented as the final result. Three separate fresh acceptance databases were used; no existing account was reset. Temporary backend, Vite and Firefox services were stopped. [Preservation receipt](outputs/b4_5/v1/preservation.json) distinguishes checkpoint coverage from runtime checks.

## Reproduce

From project root, with the existing environment and dependencies:

```bash
.venv/bin/python -m pytest -q --disable-warnings
npm --prefix paper_trading/frontend test
npm --prefix paper_trading/frontend run build
ctest --test-dir hft_engine/build-release --output-on-failure
```

Local application commands (the composition/ports were verified with isolated QA accounts; normal defaults can open existing accounts):

```bash
.venv/bin/python -m uvicorn paper_trading.prospective_api:create_app --factory --host 127.0.0.1 --port 8010
B2_API_TARGET=http://127.0.0.1:8010 npm --prefix paper_trading/frontend run dev -- --port 5174
```

For another **fresh** automated acceptance while Vite is running: `.venv/bin/python -m paper_trading.verify_prospective_browser --run v4`. The script refuses an existing test database/output directory and disables provider credentials for synthetic trading regression. Do not point research `--db` at user accounts, delete ledgers to reset evidence, or rerun preparation/export into existing versioned output paths. No additional dependencies were installed for B4.5.
