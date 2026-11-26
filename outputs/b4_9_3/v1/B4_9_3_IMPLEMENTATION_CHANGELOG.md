# B4.9.3 — Precise additive implementation changes

Only `research/safety_b493/`, two new regression-test files, and `outputs/b4_9_3/v1/` were added. No existing implementation, test, registration, evidence file, account or source archive was patched.

- `adapter.py`: subclasses sealed B491 to reuse frozen candidate arithmetic and existing approvals; overrides settings for candidate pins, outcome admission, dependency assessment, receipt persistence and terminal-aware collection. Genuine candidate writes are explicitly forbidden, even with fabricated local approvals. Default configs stay OFF/paused/null references.
- `semantics.py`: binds the original 190 close scope, normalized bar hashes, action masks, effective events, identity/basis/action coverage and material unit/revision fields. Later interval extensions or unrelated effective dates/securities do not substitute for a relevant correction. A shared-basket correction invalidates the prediction and downstream evaluation without rescoring it.
- `calendar.py`: requires all five reviewed sessions after the 20th endpoint before admission AND maturity. Changed horizon/deadline rejects. No invented 2027 sessions.
- `lifecycle.py`: start independent of prediction success, separate slot counters, inclusive 180th opportunity, three-abstention review condition, immutable first stopping-prefix membership/statistics.
- `commit.py`: one BEGIN IMMEDIATE transaction for START, operational/accepted event and terminal latch. Under-lock guard rechecks current code, config, approvals, source bytes and deadline. Crash rolls back all inserts; unique identities support retries/restarts.
- `evaluation.py`: consumes persisted rejections/invalidations, suppresses invalid current metrics, retains a frozen primary snapshot separately from revision diagnostics, and refuses formal primary inference until the terminal marker is durable. Corrections never reopen collection.
- `binding.py`: new candidate, complete 75 file local import graph, 9 immutable source products and numerical-library versions; every operation rehashes pins. The graph structure is cached, not its byte checks. Adding imports changes a pinned file and rejects. Dynamic source snapshots remain separately versioned, not code pins.
- `report.py`: exclusive engineering receipts/reports and closed-file seal. It is not a runtime processing dependency or an independent auditor.

No FastAPI/React/C++ redesign, new network collector, live schedule, source download, Ridge fit, HMM/MVO work, strategy simulation, account trade or P&L was performed. Synthetic future dates and long-horizon event structures are test fixtures only.
