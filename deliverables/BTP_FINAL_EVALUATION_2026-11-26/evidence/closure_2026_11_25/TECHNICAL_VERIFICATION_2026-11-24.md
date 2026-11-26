# Technical verification • 24 November 2026

Commands ran from `BTP_Eval_NEW` unless a working directory is stated. The output paths are relative to this evidence folder. Current Python exceptions are retained in XML and logs.

| Check | Actual command or entry point | Exit and result | Evidence |
| --- | --- | --- | --- |
| Launch and shutdown | `./deliverables/BTP_FINAL_EVALUATION_2026-11-26/START_BTP_QUANTLAB.sh`, then orderly SIGTERM of the owned process | Startup complete, HTTP served, no listener after shutdown | backend-final.log, shutdown.txt |
| Browser and HTTP | `PYTHONPATH=. .venv/bin/python -B deliverables/BTP_FINAL_EVALUATION_2026-11-26/evidence/browser_smoke.py` | 0, 26 passed. 1366 × 768 Firefox | browser-rehearsal.json, browser-rehearsal.log, browser-events/ |
| Frontend | `./deliverables/BTP_FINAL_EVALUATION_2026-11-26/BUILD_BTP_QUANTLAB.sh --test`, npm test stage | 0, 110 passed, 0 failed/skipped/todo | evaluation-build-and-tests.log |
| TypeScript and Vite | Same staged build script, `npm run build -- --base /terminal-assets/ --outDir <absolute submission folder>/web --emptyOutDir` | 0, tsc --noEmit and Vite production build | evaluation-build-and-tests.log |
| Python isolated API/preview group | `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B <bundle>/evidence/run_python_checks.py backend paper_trading/tests research/rama_live_completion/v1/test_completion.py research/rama_live_terminal_redesign/v1/test_api.py research/rama_live_paper_operational_readiness/v1/test_operational.py research/rama_live_paper_strategy_bridge/v1/test_bridge.py` | 1, 282 passed, 3 failed, 0 errors/skips/xfails | backend-tests.log, backend.xml |
| Dated master | `PYTHONPATH="$PWD:<absolute bundle>" .venv/bin/python -B <bundle>/evidence/check_dated_master.py` | 0, 2 checks: valid at archived acquisition clock, expired at the current clock. NAV withheld in both cases | dated-master.log |
| C++ Release | `cmake -S hft_engine -B "$build" -DCMAKE_BUILD_TYPE=Release && cmake --build "$build" --parallel 4 && ctest --test-dir "$build" --output-on-failure` where build is a new /tmp dir | 0, 5/5 CTest targets | cpp-release.log |
| Archived result arithmetic | `.venv/bin/python -B <bundle>/evidence/check_research_claims.py` | 0, independently recomputed Ridge mean/count and both portfolio risk estimates from saved evidence. Strict AX2 remains unfitted | research_numeric_receipt.json, research-numeric.log |
| Runtime and pinned evidence | `.venv/bin/python -B <bundle>/evidence/verify_state.py before` and `after` | 0, 130/130 runtime hashes, 202/202 sealed artifact hashes, 47 linked ledger events, frozen Ridge and approval bindings verified | state_before.json, state_after.json |
| Document renders | `libreoffice -env:UserInstallation=file:///tmp/quantlab-lo-profile --headless --convert-to pdf --outdir <absolute bundle> <report.docx> <deck.pptx>` | Both files converted | document-render-submission.log |

## Python API exceptions

| Fresh failing assertion | Explanation | Assessment |
| --- | --- | --- |
| `paper_trading/tests/test_b0.py::test_every_pre_b0_file_preserved` | Saved pre-B0 SHA-256 for .gitignore differs. Its current file timestamp predates this mission | Historical baseline mismatch. Current preservation receipt checks the current runtime and recorded artifacts |
| `research/rama_live_completion/v1/test_completion.py::test_real_account_projection_and_sources_stay_isolated` | Test uses current wall time but expects validity of 1 November instrument master. The production gate expires it after 24 hours | Time-sensitive expectation. Additional isolated read test verifies both the dated positive case and current refusal |
| `research/rama_live_terminal_redesign/v1/test_api.py::test_eligible_fixture_valuation_uses_exact_paise_and_expires` | Fixture claims eligibility while omitting instrument key and quote ID. The current quote gate rejects the incomplete identity/reference | Known outdated positive fixture. The current complete-identity fixture and stale/incomplete negative cases passed |

The first broader attempt was interrupted after a harness defect. It interpreted a SQLite `file:///tmp/…?mode=ro` as a relative project path. See python-first-failure.log, failure-diagnostic.xml and initial_python_harness.txt. The corrected harness resolves the actual URI destination, preserves protected paths and allows isolated fixtures. No source test was rewritten or marked xfail.

## Browser observations

The first smoke reached the runtime but incorrectly expected the unavailable-observation list to be empty. The corrected check inspects eligibility instead. The screenshot review exposed a historical-mode 409 toast caused by requesting account and activity in a mode where the backend correctly withholds them. The evaluation-only patch suppresses those requests and retains the API gate. It is applied during the staged build. The verified preimage was restored to the original repository path so prior research source pins remain valid. A separate run caught a cached HTML entrypoint after an in-place rebuild. Restarting the verified launch process served the matching bundle. The final evidence includes the successful production rehearsal and 26 explicit checks. Firefox requested a missing favicon, an auxiliary asset outside the demonstrated workflow. The browser reported zero critical JavaScript errors.

External provider access was deliberately outside the offline evaluation. The last admitted master and strategy session shown by the app are expired. The demo produced one dedicated preview request, no new genuine predictions, no outcomes and no new virtual or brokerage orders. Network checks and synthetic scenarios in API tests are confined to isolated fixtures.

## Protected inputs

The intermediate 1 November manifest comparison shows four original application updates, the pre-existing version of b0.sqlite3 and the temporary checkout edit. The final reconciliation checks the original source was restored and the fix ships only in the new evaluation build. The exact entry version of the TSX source is preserved in evidence/. Both live-completion and AX2 recovery seals were separately checked against their own final hashes. Before/after state is the authority for whether this mission changed the current SQLite account or other runtime data.

## Broader scoped Python result

The selected suite collected **950 distinct cases** under `tests/`, `paper_trading/tests/` and the completion, native terminal, operational-readiness and preview bridge suites listed above. Across fresh XML receipts the exact result was **924 passed, 19 failed, 7 expected failures, 0 skips and 0 errors**. The 285-case API group is included in the 950. Unselected research modules outside those explicit paths were not part of this run.

The corrected serial run was interrupted after 559 completed cases to reuse the finished API run and parallelize the remaining isolated cases. Exit 2, 536 passed, 16 failed and 7 expected failures. There was no retry of any completed node when combining the 950-case result. The two XML selection diagnostics were local harness parsing issues and launched no tests. The completion selector used the collected node IDs and actual names in the receipts, then executed the 106 unrun cases through four isolated runs. Exit codes were 0 for all four, with 27, 27, 26 and 26 passes. The older five preservation nodes were separately rechecked after restoring the exact entry source and still failed. Their recheck is retained separately and does not add cases to the count.

| Count | Classification |
| --- | --- |
| 11 | Reproduced original adversaries against older recorder candidates in B4.9.4 and B4.9.6. These cases deliberately bind those older implementations. They do not test the inactive candidate 9 or the demo application |
| 6 | Historical baseline mismatches. The pre-B0 .gitignore assertion and five sealed historical scope assertions retain older file versions. The earliest snapshots expect a QuantTerminal.tsx hash different from the byte-identical pre-evaluation version that is restored and checked here. The current runtime hashes match before versus after |
| 2 | Time-sensitive 1 November master expectation and incomplete quote-identity fixture. Both are detailed in the API table above |
| 7 | Existing expected failures in the explicitly legacy recorder suite |

Commands, selection and exact node outcomes are in `run_python_checks.py`, `finish_python_suite.py`, `python-collection.log`, `python-corrected.log`, `backend-tests.log`, the four remaining shard logs, `preservation-recheck.log` and `python_all_fresh_results.json`. No historical test was edited. The report describes the suite as mixed, with the validated offline demo path passing.

The final 1 November manifest reconciliation shows **7,521/7,526** exact matches, four recorded application changes from that earlier mission and the known pre-evaluation b0.sqlite3 version discrepancy. The original frontend preimage matches byte for byte. There are zero unexplained differences in that check. See final_inherited_manifest_reconciliation.json.
