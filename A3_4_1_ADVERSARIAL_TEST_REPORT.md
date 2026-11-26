# A3.4.1 adversarial test report

## Actual execution

| Check | Result |
|---|---:|
| Original defect reproductions, before repairs, `--runxfail` | 4 failed as required |
| Converted ordinary defect regressions | 4 passed |
| Full Python suite after repairs | 133 passed |
| Expected failures | 0 |
| Skipped tests | 0 |
| Python failures/errors | 0 |
| C++ Release preservation targets | 5 passed, 0 failed |

Python completed in 11.59 seconds. Thirty third-party hmmlearn/NumPy
deprecation warnings were reported; they are not suppressed and did not cause
test failures. Synthetic HMM refits are permitted mechanical fixtures, not new
historical alpha models.

Executed release commands:

```bash
.venv/bin/python -m research.nse_alpha_repair.validation
.venv/bin/python run_nse_a3_4_1.py audit-provenance
.venv/bin/python run_nse_a3_3.py --refresh-reports
.venv/bin/python run_nse_a3_4_1.py verify
```

The validation command executed the complete `pytest -q` suite with JUnit output
and `ctest --test-dir hft_engine/build-release --output-on-failure`, then checked
archive hashes and byte-stable reporting.

The 133 cases include all original A3.3/A3.4 and acquisition/normalization
preservation tests, the four converted regressions, and new HMM, reporting,
provenance, and share-account tests. No original test was removed or skipped.
Original failing source and output are in the checkpoint.

Receipt: `outputs/nse_a3_4_1/validation_summary.json`.
Versioned run: `correctness-ee01f61cf7fa46c5afa089f5c403d0b5`.
Its directory contains JUnit XML, Python/C++ command logs, exact exit codes,
runtime, engine code hashes, archive verification, and reporting determinism.
