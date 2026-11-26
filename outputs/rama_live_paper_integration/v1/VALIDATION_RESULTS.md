# Validation results

| Check | Passed | Failed | Scope |
|---|---:|---:|---|
| New Python/API | 58 | 0 | Source/identity/freshness/session, missing history/universe, availability cutoffs, exact frozen arithmetic, HMM causal prefix, solver feasibility, order-preflight refusals, bounded/idempotent requests, hash/control drift, no execution, preservation |
| Existing app regression suite | 152 | 1 | B0/B2/B3/B3.1; the sole failure is the older B0 `.gitignore` preservation snapshot |
| Frontend Node | 97 | 0 | 93 retained tests plus 4 new source/interface contracts |
| Real Firefox | 21 | 0 | Actual terminal, five shadow panels, explicit evaluation, blocked results, old routes, retained history, source labels, desktop/mobile layout, no execution POST or JS runtime errors |

TypeScript and the additive production build pass. Deterministic replay and duplicate requests return identical results for identical injected clock/input/request; frozen Ridge arithmetic is independently recalculated and causal HMM prefixes are invariant to later fixture changes. No synthetic fixture is market evidence. There was no authorized live-input model end-to-end success; all current strategies remain blocked.

The regression failure is `test_every_pre_b0_file_preserved`: B0 expected `.gitignore` SHA256 `3f67a50b515f2faaafd57ea96f30c2370a41c65a4656d4c35b6ec4b079128411`; existing bytes hash to `60a7d47387e4bb3418cd9d1882aa2705d70e2cabf560993a6bf054ea63ebb355`. Its modification time is 23 October 2026, before this mission's 30 October baseline. It was not edited or restored. `legacy_regression_drift.json` records the evidence. This is a retained regression failure, not a new integration failure or a blanket all-tests-pass claim. The mission-specific 6,555-file baseline and the prior HMM completion seal pass.

Initial development receipts remain: a missing parent scratch directory caused fixture setup errors and an exactly-on-threshold test fixture was corrected to a genuinely sub-threshold integer-share case. Later decisive receipts are `python_decisive.xml`, `frontend_tests_final.log`, `typescript_final.log`, `frontend_build_final.log` and `browser/browser_receipt.json`; repeated runs are not pooled as additional tests. Existing Starlette/httpx deprecation and dependency bundler warnings are retained; no dependencies changed.

Validation used the actual integrated app with explicit disabled provider Settings and isolated task account databases. Credentials were not loaded, provider sockets were not opened and no real observations were consumed. Two real-browser runs each deliberately clicked one evaluation: two memory-only decisions / eight blocked strategy results in total, zero targets or virtual/broker orders. Only the latest process snapshot remains in `validation_shadow_snapshot.json`; the earlier run is separately retained. The task server and Firefox were stopped after validation.

Commands from repository root (use fresh scratch/receipt filenames on future reruns):

```bash
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_live_paper_integration/v1/test_shadow.py research/rama_live_paper_integration/v1/test_api.py
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider paper_trading/tests/test_b0.py paper_trading/tests/test_b2.py paper_trading/tests/test_b3.py paper_trading/tests/test_b3_1.py
PYTHONPATH=. .venv/bin/python -B research/rama_live_paper_integration/v1/verify_browser.py
PYTHONPATH=. .venv/bin/python -B research/rama_live_paper_integration/v1/finalize.py --verify
```

Browser verification needs the disabled-provider validation server in the demo guide. From `paper_trading/frontend`, the executed frontend commands were `npm test`, `./node_modules/.bin/tsc --noEmit`, and `./node_modules/.bin/vite build --config vite.live-strategies.config.ts`. The original distribution was not rebuilt. Rebuilding the sealed new output later requires a new version or subsequent integrity verification.
