# Executed validation and preservation

Stage 2 / stage2-risk-v1. Predictive research only; no trades, investment P&L, portfolio, or alpha claim.

Protected existing files unchanged: 467. All archived negative findings, Stage 1 results, repair code, original Python/HMM/MVO, Phase 5/6 and C++ source remain hash-identical. New implementation is isolated in research/nse_risk_stage2. No Git metadata exists in this workspace.

Commands actually executed (logs and exit codes saved under outputs/nse_a3_4_stage2/v1):

- Stage 2 baseline-only pytest before fitting: 17 passed after correcting exact −1% threshold arithmetic; initial failing log retained.
- Stage 2 mechanics pytest before fitting; then complete `.venv/bin/python -m pytest -q`.
- `cmake --build hft_engine/build-release -j2`.
- `ctest --test-dir hft_engine/build-release --output-on-failure`.

Python final log:

```text
research/nse_alpha_repair/tests/test_filtering.py: 30 warnings
  /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/.venv/lib/python3.14/site-packages/hmmlearn/utils.py:27: DeprecationWarning: Setting the shape on a NumPy array has been deprecated in NumPy 2.5.
  As an alternative, you can create a new view using np.reshape (with copy=False if needed).
    a_sum.shape = shape

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
196 passed, 30 warnings in 12.56s
```

C++ final log:

```text
3/5 Test #3: nse_a2_tests .......................   Passed    0.00 sec
    Start 4: nse_a3_1_tests
4/5 Test #4: nse_a3_1_tests .....................   Passed    0.00 sec
    Start 5: nse_a3_2_tests
5/5 Test #5: nse_a3_2_tests .....................   Passed    0.01 sec

100% tests passed out of 5

Total Test time (real) =   0.03 sec
```

Adversarial checks cover causal timestamps and future mutation, fixed strict thresholds, compounded five-day events, missing labels/features, purged fold ends, nonnegative units/probabilities, partial/missing marginal filtering, training-run gaps, new-model refilter/no duplicate consumption, state permutation, convergence/numerical failures, training-only moments, proper losses, calibration/count arithmetic, family integrity, deterministic block sampling, unchanged archive hashes. Existing repair filtering regressions remain active. All baseline folds match a repeat exactly; all successful fitted models replay exported parameters to 1e-12 relative tolerance without refitting. Optimizer reproducibility across different libraries/hardware is not certified.

One synthetic partial-emission fixture initially accidentally supplied both features; corrected fixture now actually omits a coordinate. Initial report generation also hit a pandas 3 read-only boolean view: fixed without changing forecasts or fitting again, added a regression test, then reran the full suite (latest log: all_python_tests_attempt4.log). Saved-result hashes before/after finalization match. No test was removed or relaxed. Dependencies, code/input hashes and machine metadata are in validation_receipt.json; completion receipt hashes outputs/reports. No ASan/UBSan rebuild is claimed in this Python-only phase. No execution simulation or historical C++ behavior change occurred.
