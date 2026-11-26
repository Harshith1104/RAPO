# A3.4.1 research gate decision

Engine: `nse-correctness-v2.0.0`. Status: **correctness tests PASS;
realistic historical execution BLOCKED by source provenance**.

| Requirement | Decision |
|---|---|
| Missing-emission state updates | PASS: transition propagation and partial Gaussian marginalization |
| Refit information state | PASS: new-model historical filtering and exact boundary timestamps |
| Reporting/evaluation separation | PASS: saved artifact/checksum reporting only |
| Executable historical quotes | UNRESOLVED DATA: affected simulations fail closed |
| Missing held-price handling | PASS: invalid NAV or explicit bounded stale policy; no silent zero return |
| Four critical regressions | PASS as ordinary tests, no xfails |
| Preservation | PASS: zero unexpected changes; 69 A3.3 archive hashes match |

The engine-level defects are repaired in a new version; legacy A3.3 remains the
historical record. Unsupported historical execution remains explicitly blocked.
No corrected performance table, alpha model, strategy trial, or fresh final
evaluation has been produced. No return/Sharpe improvement is claimed.

**Stop here. Do not automatically start Stage 1.** A later Stage 1 may use the
corrected inference primitives for exploratory signal research under a newly
frozen protocol, but realistic trading/cost-adjusted comparisons require
independent historical execution-price and volume-unit verification. The
remaining price-provenance restriction must not be bypassed through the legacy
engine. Fresh evaluation also requires a separately qualified post-2025 dataset
or prospective observations; 2024–2025 remains non-pristine.
