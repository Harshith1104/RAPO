# A3.5A.1 — executed bridge and preservation checks

- python_tests: exit 0; 341 passed, 30 warnings in 41.69s
- cpp_build: exit 0; 
- cpp_tests: exit 0; 100% tests passed out of 5

Protected prior files hash-identical: 845. Original two ZIP SHA256/CRC and five-EQ coverage rechecked via Stage 2.5C helper. No old capability loader, gate, model, dataset, report or C++ source changed. Prior A3.5A synthetic forecasting tests remain active in the full suite.

New cases: holiday-aware consecutive sessions, isolated endpoints rejected, split/bonus share math, price return vs dividend entitlement total return, invalid prices, incomplete/no-action coverage, record/effective-date distinction, dividend basis/entitlement without invented payment time, complex-action rejection, missing identity evidence, missing source documents, changed action-document hashes, minimum sample and explicit later gate review. Tests use clearly synthetic documents where necessary; fake official-looking URLs in test fixtures are not acquired evidence and never enter real certification.

No historical forecast, HMM fit, MVO optimization, backtest/P&L or execution simulation. C++ Release build/tests actually run; no sanitizer claim. Frozen outputs/inputs and code hashes retained in receipts.
