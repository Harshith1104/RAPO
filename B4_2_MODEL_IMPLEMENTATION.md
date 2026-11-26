# RAMA-X — implementation and reproduction

New source only under `research/rama_x/`: data reconciliation/acquisition, causal residual beta/experts, HMM reuse, hazard/entropy, ridge reliability, thirteen-control runner, three sensitivities, paired statistics, evidence publisher and descriptive window stability. Existing `research/b4`, original HMM/MVO modules and B3.1 trading engine are unchanged.

Run order actually executed:

1. `python -m research.rama_x.data` → immutable ingress/acquisition v1.
2. Initial preregistered run stopped **before any outer evaluation**: strict-window sensitivity had fewer than 126 calibration rows. v1 registration/log retained. Correctness-only v2 revision records that unsupported sensitivity as a rejection; no minimum or significance threshold changed.
3. `python -m research.rama_x.run` → results under `outputs/b4_2/v2/`. Exclusive files refuse overwrite. Six successful main/sensitivity HMM fits; initial failed run also attempted two fits (do not erase them). Six training-only ridge trials; thirteen main configurations plus three sensitivity specifications; strict sensitivity rejected in two years, not silently replaced.
4. `python -m research.rama_x.publish` → hash-bound, whitelisted read-only public evidence; no raw provider data.
5. `python -m research.rama_x.falsification` → three **post-result descriptive** neighbor-window fits, not new independent validation or performance-selected candidates.
6. `python -m research.rama_x.identity_probe` → two bounded current/archived identity probes.

Main frozen model files remain hash-identical to v2 preregistration. Later publisher, tests and descriptive probes are separately recorded. No completed output directory can simply be rerun; a separately reviewed version must be chosen. Never delete v1/v2 to make reproduction work. Seed42; numerical/library dependence remains.

`python -m research.rama_x.export_predictions` reconstructs the per-stock main-model historical predictions from frozen HMM parameters and calibration rules, checks every exported date/model MSE and state probability against the original outputs, and writes `timestamped_predictions.parquet`. It performs zero HMM fits/new trials and is explicitly retrospective, not prospective. The first export attempt hit a pandas read-only-array issue before publication; an explicit mask copy fixed the exporter only. Both logs remain; model outcomes/thresholds were unchanged. See `prediction_export_receipt.json` for the exact row/date/model counts and checksum.

## Tests executed

Python **653 passed**, one known unchanged pre-B0 `.gitignore` hash failure, 31 dependency warnings. Thirteen new tests: future mutations, beta lag, missing action intervals, hazard/entropy boundaries, permutation/constant-hazard identity, invalid posteriors, small samples, training-only fitted coefficients, rank preservation, immutable inactive manifest, evidence tampering, read-only/account isolation and no capability escalation. Two initial new assertions were corrected: deliberately five-session-lagged momentum can remain known during a current missing bar; floating-point fits require explicit 1e−12 tolerance rather than literal list equality. No old test changed.

Frontend **72/72**, production build passed (existing nonfatal Motion warnings). C++ Release **5/5**. [Logs](outputs/b4_2/v2/python_tests.log), [frontend](outputs/b4_2/v2/frontend_tests_final.log), [build](outputs/b4_2/v2/frontend_build_final2.log), [C++](outputs/b4_2/v2/cpp_release.log).

Original archive **1,259/1,260** unchanged: sole pre-existing security `.gitignore` discrepancy. B4 handoff **63/63** unchanged. B3.1 seal changes are only authorized frontend entry/build outputs; **all B3 backend files unchanged**, no unexpected changes. `.env` metadata identical and never printed or hashed. [Audit](outputs/b4_2/v2/archive_integrity.json).

No broker API, user/default account writes, production-HMM refit, paid data, gate mutation or automatic strategy orders. Browser tests used fresh isolated runtime ledgers.

