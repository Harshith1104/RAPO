# Focused validation and preservation

**94 focused tests pass, zero failures:** 36 new adapter/API tests and 58 retained shadow-integration regressions. Cases cover frozen bindings, exact feature arithmetic, masked nonconsecutive history, current effective intervals, session/cutoff timing, observed availability, source tampering, return/close consistency, missing cross-section, stability of full bar contents, unit/action conflicts, forbidden model overrides, read-only GET behavior, explicit/idempotent requests and no execution or provider polling. The real current path is tested with the inference function replaced by a failure sentinel; it remains blocked without calling that function. Qualified positive cases are explicitly synthetic software fixtures and are never presented as real signals. The existing Starlette/httpx deprecation warning remains.

Earlier development receipts are retained: one check caught selection of an older root freeze with superseded processing pins; the exact final-v1 snapshot used by V3 was selected without altering any freeze. An API test caught the original SPA catch-all preceding the additive GET; the new routes are now ordered before that fallback, with no old route/source edits. Decisive receipts are `tests_decisive.xml` and `regressions.xml`; repeated runs are not pooled. The complete repository/frontend/browser/C++ suites were not rerun because no UI, dependencies or C++ changed. Prior sealed build/browser receipts remain preserved. The older known B0 `.gitignore` regression mismatch was not repaired or relabeled.

All **6,637 protected files** and **130 original runtime files** match, including the completed shadow-integration seal and all prior reports, models and approvals. Genuine ledger is **47 events**, head `4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b`, zero predictions/outcomes, recorder OFF/paused and candidate 9 inactive. No registration, approval, collection activation, schedule, account mutation, order or fit occurred. Nine source files were added; exact paths/hashes are in `CHANGED_FILES.json`.

The existing secure loader was used for the authorized reads. Credential values were never printed or recorded, and `.env` inode/size/mode/modification time match the baseline. Raw received market data is isolated in this mission's private content-addressed files (mode 0600), with separate timestamped receipts. Neither provider permissions nor the original active mapping pointer was changed. No validation server or browser was started, and no background process remains required.

Recheck without source requests or model inference:

```bash
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
PYTHONPATH=. .venv/bin/python -B research/rama_live_signal_qualification/v1/finalize.py --verify
```

To rerun focused tests, use a fresh scratch path and leave sealed receipts untouched:

```bash
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_live_signal_qualification/v1/test_admission.py research/rama_live_signal_qualification/v1/test_api.py
```

Optional actual-app factory: `paper_trading.qualified_rank_api:create_app`. It preserves the existing frontend and adds `GET /api/v2/qualified-rank` and explicit local `POST /api/v2/qualified-rank/evaluate`. GET never generates a forecast or performs network retrieval. Later requests outside this version's decision window fail closed; archived results retain their original timestamps.
