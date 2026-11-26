# Phase A3.3 test report

## Executed results

| Suite | Result |
|---|---:|
| New Phase A3.3 adversarial tests | 25 passed |
| Entire Python suite | 61 passed, 0 failed |
| Release C++ CTest targets | 5 passed, 0 failed |
| Synthetic exchange demonstration | Completed normally |

Commands actually executed:

```bash
.venv/bin/python -m pytest -q
ctest --test-dir hft_engine/build-release --output-on-failure
hft_engine/build-release/demo_exchange
```

The Python run completed in 10.40 seconds. CTest covered `hft_tests`, Phase A1
adversarial regressions, and A2/A3.1/A3.2 preservation tests. The demo reported
one synthetic trade and explicitly identified itself as non-historical
evidence.

## A3.3 coverage

The new suite covers future-price perturbation, lagged feature timestamps,
forward-only HMM filtering, train/test boundaries, missing VIX, state alignment,
cross-sectional missing values, next-session execution, no same-bar trading,
split-adjusted versus raw prices, missing opens/sessions, weight bounds,
funding, directional fees, cash/NAV identity, rebalance timing, turnover,
determinism, provenance, frozen-configuration mutation, fixed-panel warnings,
and HMM long-only exposure.

## Artifact invariants

- 40 qualified equities loaded, each with provenance and source hash.
- Final result contains 495 sessions ending 2025-12-31.
- 7,050 trades have `execution_date > decision_date`.
- Maximum target weight: 10.000000000000002%.
- Maximum target sum: 100.00000000000003%.
- Maximum participation: 0.0701% against a 1% cap.
- Ledger cost equals aggregated strategy cost to floating-point precision.
- All annual HMM fits converged.

No sanitizer build was required by Phase A3.3; the requested practical C++
preservation smoke test was performed using the existing Release build.
