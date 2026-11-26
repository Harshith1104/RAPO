# Stage 2.5C — executed regression and preservation checks

- python_tests: exit 0; 270 passed, 30 warnings in 60.26s (0:01:00)
- cpp_release_build: exit 0; 
- cpp_release_tests: exit 0; 100% tests passed out of 5

733 prior files hash-identical, including uploaded archives, Stage 2.5B manifests/amendment, prior research, source datasets, Python models and C++ source. Immutable input inventory precedes generation. This package alone and the new runner/reports are new. No React modifications.

New tests check real-file pinned hashes/CRC/header/date/EQ/ISIN/five-row coverage, all-field match scope, raw aliases, volume separation, numerical rounding tolerance, failed hash rejection, unsupported capability/date denial, and reference loader reparsing. Existing parser adversarial tests remain active. Tests do not tune a model, run a backtest or evaluate profitability. Validation and completion receipts contain code/input/output hashes and exact test commands/logs. No sanitizer run claimed.
