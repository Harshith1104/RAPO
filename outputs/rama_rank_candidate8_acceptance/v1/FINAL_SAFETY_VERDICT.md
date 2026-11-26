# Candidate8 independent safety acceptance — FAIL

**FAIL — C8-ACCEPT-01, reproducible snapshot/control-version attribution defect.**
The control parser and separate file digest can identify different versions. The
receipt calls that pair consistent and binds metrics to the replacement hash,
despite using old parsed start controls. Exact repro succeeds twice without a
ledger-head change; a fresh reader of the hashed controls rejects the namespace
binding. Candidate8 production code and all earlier evidence remain unchanged.

| Review item | Finding |
| --- | --- |
| Candidate7 original race | Reproduced failure; candidate8 unchanged assertion passes |
| New independent challenge | 8 passed / 1 failed; six new adversaries include the material failure |
| Exact new-defect repeat | 1 failed / 8 deselected |
| Closed invariants | Verified retained scoped execution and unchanged bound sources |
| Harness | Explained B conflict; two fresh regressions pass |
| Scientific model / protocol | Preserved; changed processing still needs separate registration |
| Preservation / OFF | 5852 protected and 130 runtime files match; 47-event ledger unchanged |

Original candidate7 verification: 1 failed / 15 deselected. All fresh runs have
zero errors, skips and xfails. The retained 82-pass result is verified, not rerun
or pooled. No material check is claimed beyond the reviewed scope.

Minimum correction: parse/hash the same captured configuration bytes and bind
effective scope to that version, requiring retry when later bytes change. No fix
or further phase is implemented. Candidate8 is left inactive, unregistered and
unapproved; recorder OFF/paused; genuine predictions/outcomes 0/0. This review
grants no operational permission and starts no automatic continuation.
