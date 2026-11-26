# Executed Stage A and preservation tests

A3.5A / Stage A v1. **Historical input gate BLOCKED.** Numerical unit-test components only; no NSE forecasting experiment, covariance evaluation, allocation or trading result.

- all_python_tests: exit 0; 325 passed, 30 warnings in 84.58s (0:01:24)
- cpp_release_build: exit 0; 
- cpp_release_tests: exit 0; 100% tests passed out of 5

New Stage A cases cover future mutation across all seven models, publication lag, completed labels/target alignment, deterministic output, unit mismatch, clipping bounds, training-only shrinkage, mean/SE arithmetic, small samples, missing/latest missing signals, duplicates/numerical errors, rank versus expected-return distinction, registry definitions, strict adjusted-return denial and raw reference capability rejection. All original tests remain.

C++ Release build/tests actually execute; no C++ source change or sanitizer run claimed. Existing HMM filtering/engine tests are preserved. New covariance PSD/singularity, optimizer weight/cash/turnover/infeasibility and HMM challenger tests are NOT APPLICABLE: those new stages were not implemented or reached. Synthetic tests do not enter historical outputs or registry as historical trials. No market-model fit or backtest was executed.
