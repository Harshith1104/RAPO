# DRISHTIQ technical verification

Fresh evaluation release verified on 25 November 2026. The earlier [24 November verification](closure_2026_11_25/TECHNICAL_VERIFICATION_2026-11-24.md) and its original logs remain available. The current and historical counts have separate denominators.

| Scope | Result | Exit | Receipt |
| --- | --- | --- | --- |
| Application, backend API, preview, market-data, numerical and release guards | 327 passed, 1 explicitly deselected historical hash assertion | 0 | [XML](python/application.xml) · [log](python/application.log) · [selection](python/application_selection.json) |
| Inactive candidate 9 independent acceptance tests | 15 passed | 0 | [XML](python/recorder.xml) · [log](python/recorder.log) · [selection](python/recorder_selection.json) |
| Original B4.9.4 adversaries against candidate 9 | 5 passed | 0 | [XML](python/b494_replay.xml) · [log](python/b494_replay.log) · [selection](python/b494_replay_selection.json) |
| Original B4.9.6 adversaries against candidate 9 | 7 passed, including one originally passing parameter | 0 | [XML](python/b496_replay.xml) · [log](python/b496_replay.log) · [selection](python/b496_replay_selection.json) |
| Historical B4.9.1 expected failures | 7 strict xfails, 0 xpasses | 0 | [XML](python/legacy.xml) · [log](python/legacy.log) |
| Staged frontend | 110 tests passed, TypeScript and Vite passed | 0 | [build log](frontend/build.log) · [exit](frontend/build.exit) |
| C++ Release | 5/5 CTest targets | 0 | [log](final_test_results/cpp-release.log) · [exit](final_test_results/cpp-release.exit) |
| Firefox production rehearsal | 36/36 at 1366 × 768 and 390 × 844 | 0 | [checks](browser/browser-rehearsal.json) · [asset hashes](browser/served_assets.json) · [exit](browser/drishtiq.exit) |
| Compatible launcher | Same DRISHTIQ assets at loopback. Clean startup and shutdown | 0 | [server log](browser/legacy-launch.server.log) · [exit](browser/legacy-launch.exit) |

The 354 active Python passes had zero failures, errors, skips or expected failures. The only explicitly deselected node in the application gate is the pre-B0 `.gitignore` snapshot hash assertion. Historical implementation reruns, archived research adversaries outside the listed replays, and obsolete snapshots are outside this release gate. The 950-case historical result remains **924 passed, 19 failed and seven expected failures**. [Per-node selection, exit codes and complete historical dispositions](final_test_results/python_result.json) · [Executed-node CSV](final_test_results/python_test_inventory.csv) · [Repository test-file inventory and not-run scope](final_test_results/python_suite_inventory.csv).

## Python scope and failure disposition

| Scope | Selection |
| --- | --- |
| Application and numerical | `paper_trading/tests` inventories current data, account, optimization and preview tests. The current hash gate is separately sourced from the 24 November submission and this run's before/after receipts |
| API and preview | Completion, native-terminal API, operational gates and strategy bridge tests under `research/rama_live_*/v1`, plus offline release boundary tests in `evidence/python/test_release_guards.py` |
| Market-data safety | Provider, timestamp and instrument/quote identity disciplines from the application and completion tests. No provider credentials or genuine feed are required |
| Current inactive recorder | Sealed candidate-9 independent acceptance tests and eleven original vulnerability cases replayed with original assertions through candidate 9 |
| Historical implementation and archived research | Original `tests/test_adversarial_b494.py`, `tests/test_adversarial_b496.py`, other earlier revision checks, six old snapshot assertions and the separately reproduced B4.9.1 xfails. Historical logs and assertions stay intact |

The release selector verifies the original assertions before applying dated fixture input corrections. It uses the recorded instrument-master acquisition timestamp for the positive check and asserts current expiry separately. The positive quote includes instrument key and quote ID. Removing either field is separately rejected. The active guard tests exercise genuine-recording OFF enforcement before ledger IO, order/reset/provider rejection against a temporary snapshot, and WebSocket denial. Their scratch account never writes into the real account directory.

See the [original failure disposition](python/LEGACY_DISPOSITION.md) for all 19 failures and seven expected failures. The Nov24 broad-run harness required a corrected SQLite URI reader. Its original stack and corrected runner remain in the archived verification. During closure, the first new WebSocket guard assertion used exception text that was empty. It now checks close code 1008 from the actual exception. The [first run](python/initial_application/) remains separately available. The first Firefox receipt likewise expected obsolete source badge text. The corrected browser assertion uses the actual badge wording and verifies the visible offline banner. [First browser receipt](browser/initial/).

## Commands executed

These commands were run from the project root. Use an isolated workspace or copy the output paths when reproducing them to preserve these receipts.

```bash
bundle=deliverables/BTP_FINAL_EVALUATION_2026-11-26
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 RAMA_ACCEPT_VERSION=9
for group in application recorder b494_replay b496_replay; do
  .venv/bin/python -B "$bundle/evidence/python/release_gate.py" "$group"
done
.venv/bin/python -B "$bundle/evidence/run_python_checks.py" drishtiq_legacy tests/test_safety_b493_legacy.py
BTP_EVALUATION_WEB_OUT=/tmp/drishtiq-production-build "$bundle/BUILD_BTP_QUANTLAB.sh" --test
cmake -S hft_engine -B /tmp/drishtiq-cpp-release -DCMAKE_BUILD_TYPE=Release
cmake --build /tmp/drishtiq-cpp-release --parallel 6
ctest --test-dir /tmp/drishtiq-cpp-release --output-on-failure
"$bundle/evidence/browser/rehearse.sh" START_BTP_QUANTLAB.sh legacy-launch smoke
"$bundle/evidence/browser/rehearse.sh" START_DRISHTIQ.sh drishtiq full
```

The browser checked historical and offline labels, navigation, S1/S2, risk and rank-IC charts, expired targets, a missing-quote preview, withheld NAV, 409 request avoidance, and matching served CSS, JS and favicon. The stale-quote rejection was exercised with an isolated Python fixture. The browser used recorded historical data. Python logged a nonfatal Starlette test-client deprecation warning. The frontend log contains nonfatal SSR SVG-title warnings and test-only Vite WebSocket port contention from parallel test servers sharing the default port. The production build separately completed with a nonfatal dependency directive warning. The production Firefox run recorded zero critical script errors and the port had no remaining listener. Only the dedicated preview POST was sent during the browser rehearsal.

## Integrity and science

The [before receipt](integrity/state_before.json), [after receipt](integrity/state_after.json), and [final receipt](integrity/state_final.json) are byte-identical. All 130 runtime and 202 sealed-artifact files matched. The final preservation check also verified 23 additional candidate-9 acceptance seal entries and all 152 entries in the archived 24 November submission. [Preservation details](integrity/final_preservation.json). The frozen Ridge SHA-256 is `e4e785284479ef8774b148ab28450286f63fe098a9bbc35e3af38fddb2b8adc1`. The existing protocol registry SHA-256 is `3e1a96de89ad5110635e9b3a17942c24d51e9eabe35f3bd3075619f18ebe76af`. Candidate 9 remains unregistered, unapproved and inactive. The operator control remained OFF and paused, with no design, passive or first-signal approval reference.

The genuine ledger remained at 47 linked events with head `4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b`, zero predictions and zero outcomes. The active account retained ₹613,889.27 in cash, 50 APOLLOHOSP shares and one existing virtual order. Account database hashes were identical. There were zero new virtual or brokerage orders. The protected environment file was checked through metadata and an isolated ignore-rule test.

The [numerical verification receipt](research_numeric_drishtiq.json) checks saved outputs. The evaluation did not fit or promote a model. Current Upstox connectivity was outside the offline verification. The only evidence for live access here is the archived bounded provider check.
