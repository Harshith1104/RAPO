# A3.4 statistical and mechanical validation

Status: Stage 0 diagnostics only; no new alpha hypothesis tests.

Executed full Python suite: **72 passed, 4 expected failures, 0 unexpected
failures**, in 22.48 seconds. All 61 earlier preservation tests passed; 11 new
audit tests passed. The four expected failures remain unresolved correctness
issues. Release C++ preservation: **5/5 targets passed**. The Stage 1 guard was
executed and correctly rejected progression. All 69 inventoried A3.3 files
retain their hashes; all 42 input normalized files have current checksums.

The archive's arithmetic P&L reconstructs within 5.97e-16 per day. That verifies
accounting reconstruction, not economic correctness of source prices or model
calibration. The existing negative performance findings are preserved.

Four mechanical reproductions are marked strict expected failures: missing-step
HMM propagation, training-terminal refit initialization, report-refresh final
evaluation, and missing held-price rejection. These intentionally remain
unresolved to preserve A3.3. They must not be counted as correctness passes.
The independent audit tests cover entropy, invalid probability rejection,
five-session target construction, boundary purging, stage gating, exposed-data
labels, P&L reconciliation, and content hashing.

New block-bootstrap utility differences, corrected significance tests, Deflated
Sharpe Ratio, White reality check, and Hansen SPA are deferred. The old paired
bootstrap reports tail mass around zero from uncentered resamples; it is not a
documented null-centered, studentized reality-check/SPA test. Its old numerical
results remain archived, but this audit does not strengthen its significance
claims. Exact legacy trial count is unknown, so a precise DSR would imply
unjustified knowledge about selection and effective independent trials.

Future inference must use paired common-date returns, a declared utility/risk
target, serial-dependence diagnostics, completed/purged labels, block uncertainty,
and the full trial registry. Previously examined 2024–2025 can supply secondary
diagnostics only. See `outputs/nse_a3_4/verification_results.json` for executed
suite counts and unresolved expected failures.
