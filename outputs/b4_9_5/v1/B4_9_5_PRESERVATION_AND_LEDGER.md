# B4.9.5 — Preservation and genuine ledger receipt

**5425/5425 protected prior files and 130/130 runtime files hash-identical**, with unchanged runtime file set. Prior B491/B492/B493/B494 closed-file seals also match. Source archives, all earlier research, frozen models, tests, manifests, registrations, approvals and runtime accounts were preserved. `.env`stat metadata only was compared; its contents were not read or hashed by this work.

The genuine ledger was inspected with SQLite `mode=ro&immutable=1` and `query_only`, after checking absence of sidecars. The entire 47-event chain recomputes, unchanged head `4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b`. Genuine predictions **0**, outcomes **0**, latest mode **OFF**. Runtime hashes before/after cover the account and genuine ledger; no deletion, restore, quote insertion or research event append was performed.

All revision 4/5 controls remain OFF/paused/null approvals/null first_signal, as does the new candidate 6 example. The original active pointer and scientific specification remain byte-identical within the prior-file checkpoint. Current account baseline is the previously acknowledged user state, not the obsolete pre-app hash. This observation does not make old failing assertions green. Full machine receipts are in `preservation_and_OFF_receipt.json` and `archived_failure_reconciliation.json`.
