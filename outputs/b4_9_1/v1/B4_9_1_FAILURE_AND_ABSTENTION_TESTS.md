# B4.9.1 — Failure, abstention and regression tests

Executed final targeted suite: **55passed,1failed**. All functional cases pass; the unchanged global-preservation assertion fails on the user-modified account hash. Repaired focused cases: **6passed,0failed**. Final complete Python: **1011passed,5failed**. **This is not an all-green suite.** Closed raw logs and exact pytest failures are in `regression_receipt.json`.

- `paper_trading/tests/test_b0.py::test_every_pre_b0_file_preserved - Ass...`
- `tests/test_manual_evidence_b48.py::test_real_intake_no_silent_inference_or_protected_rewrite`
- `tests/test_monthly_b491.py::test_real_source_dry_run_and_global_preservation`
- `tests/test_protocol_b49.py::test_preservation_and_genuine_recorder_off`
- `tests/test_provenance_closure_b48_v3.py::test_no_source_review_or_preview_mutated_prior_seals_or_accounts`

One failure is the existing pre-B0`.gitignore`archival mismatch; secret-ignore rules were retained. Four assertions detect the changed runtime account DB. User explicitly confirmed running the app during verification; the synthetic-quote timestamp aligns with that activity. No quote was deleted,no account restored,no old seal/runtime baseline/test changed to make these pass. All1801protected research files and prior B48/B49seals still match. Post-confirmation observational checkpoint matches126/126runtime files; this DOES NOT repair or supersede the initial125/126result.

Earlier results are preserved:42/42and51/51initial targets; first full1006passed/5failed; three newly written adversaries intentionally failed against the initial adapter (stale decision review,stale endpoint review,changed evaluated source). Revision4 repairs those. An intermediate targeted run54passed/2failed included a test-fixture mistake: future November30review at a November8clock rejected with CALENDAR_REVIEW_NOT_AVAILABLE before NOT_MATURE. Fixture review moved to already-available October30; exact premature-outcome rejection assertion retained. Not a weakened freshness gate. Two additional cases verify post-wait market-open/approval revocation. No old tests weakened/deleted.

Mandatory coverage includes circular integrity/table,CAS/non-CAS/unknown completion,holidays/Janclosure/Febspecial/NovSunday,first-month/no-catch-up/anchor/off-by-one,31/33/36/40dynamic and14abstain,ISIN/action/source/current-bar/feature/mixed-cutoff/delayed-revision failures,wrong hashes,different approvals/defaultOFF/genericON rejection,expiry/pause/revocation,partial/corrected/censored outcomes,matched comparator omission,null-not-zero IC,crash-before/during/after SQLite append,duplicate/concurrent/restart recovery,and unchanged genuine ledger. Fixture clocks/invented prices are confined to SYNTHETIC_QA,never provider evidence.

Frontend87passed/0failed;TypeScript and production build passed with existing Framer Motion warnings. C++Release5/5passed. No UI/API changed; no new app-browser acceptance claimed. Actual normal headless Firefox was used only for official PDF byte authentication; that is not browser trading validation. Existing full-suite numerical/HMM fixtures execute as regression tests,not new research fits or experiments. No HMM/MVO refits,backtests,P&L or new live provider requests.

```sh
.venv/bin/python -m pytest -q tests/test_monthly_b491.py
.venv/bin/python -m pytest -q
ctest --test-dir hft_engine/build-release --output-on-failure
(cd paper_trading/frontend && npm test && npm run build -- --config vite.b48.config.ts)
```

Do not interpret synthetic fixture significance or historical replay as genuine prospective evidence.
