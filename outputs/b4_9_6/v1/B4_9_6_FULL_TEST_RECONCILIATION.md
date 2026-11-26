# B4.9.6 — Full-suite failure classification

The B495 archived XML was independently parsed:1148 passed, 10 failed, 7 strict expected failures, 0 ordinary skips. Fresh full Python: **1185 passed, 16 failed, 7 expected failures, 0 ordinary skips**. It is not all green.

- Five failures execute preserved candidate 5B494 tests. Their fixture reads revision 5 and imports `research.safety_b493.adapter`; the original five counterexamples were also rerun separately and failed as expected. They do not excuse any candidate 6 failure.
- Five failures are the old archival/account assertions. Independent stdlib hashes show only`.gitignore`for the pre-B0 checkpoint, and only`paper_trading/runtime/b0.sqlite3`for each of the other four checkpoints. Current account hash `da4df73c5cec941bb3df83f05fcd11d8c6da7524ad65750e6dd6630aaa03d6ae` matches the retained user-confirmed app activity receipt. The user account was not restored and secret-ignore protections/tests were not changed. Every corresponding old protected-research comparison matches.
- **6 failures genuinely execute candidate 6 in the new audit suite**. They are material audit findings, not archival or expected legacy failures. `regression_receipt.json/full_groups` lists them separately.
- Additional failures outside those groups: **0**. Their exact IDs are retained even if empty; no unclassified failure is silently called legacy.
- Seven strict legacy xfails execute B491, not candidate 6. Disabling the marks produced seven actual failures with the expected violated assertions/absent field. Their import paths and complete traces are preserved; no new failure was hidden behind those marks.

The existing author group 115 passes comprises 56 candidate 6 tests and 59 candidate 5 tests, with 7 legacyxfails. It does not imply the new independent cases pass. Existing warning traces remain in full logs; no dependency upgrade or warning suppression was performed. Browser/frontend checks are not claimed. C++Release 5/5 executed. New source/evidence manipulations stayed in scratch files; full legacy tests use existing isolated unit fixtures, not real strategy backtests or fresh historical research.
