# Inactive source archive and proposed forward workflow

Implemented now: `collector.py`, `validation.py` and `collector_cli.py` form a local inactive research pipeline. It accepts only `SYNTHETIC_QA` or `RETROSPECTIVE_EXPOSED` under this mission's scratch directory. Every forward/genuine class, operational path or symlink destination is denied. It imports no network client,broker,scorer or scheduler. `acquire` and `record_prediction` always refuse. The default configuration isOFF. Changing a Python/config mode does not provide a forward path. Production transport/master adapters,full qualification,model fitting and prediction/outcome recording remain unimplemented and separately gated.

```mermaid
flowchart LR
  A[Local synthetic or exposed bytes] --> B[Immutable raw object and prepared intent]
  B --> C[Format and consistency validation]
  C --> D[Append-only manifest plus atomic acknowledgement]
  D --> E[As-of version history; never auto-qualified]
  E -. separately authorized future stages .-> F[Scope and identity qualification]
  F -.-> G[Matched research predictions]
  G -.-> H[Later maturity or censor assessments]
```

SQLite holds content-addressed rawBLOBs, immutable metadata, prepared intents,hash-linked manifest events and commit acknowledgements in a separate store. Preparation atomically persists raw bytes and request intent with a locally measured observation time. Finalization validates that same buffer and atomically commits manifest+ack. A crash before either transaction rolls it back; a crash between them leaves a durable pending intent. Explicit bounded recovery finalizes at most64 pending intents. Lost-ack retry returns the original event. Same requestkey with changed bytes/metadata conflicts. SQLite write transactions serialize concurrent duplicate requests. Tests cover these boundaries; real power-loss/media-failure durability is not certified.

Corrections use new request/version identities and links to an existing same-scope event. Original bytes,values,observed times,validation and hashes remain. Scope-mismatched/unknown links fail; no source value is overwritten. The as-of view returns every durably committed version available strictly before cutoff,not an automatically chosen/qualified truth. Conflicting amendment branches require explicit future qualification/review; the archive does not guess which branch is authoritative. Append-only triggers and hash validation detect ordinary mutation,not an administrator rewriting the entire store and all receipts.

Implemented validation checks the common researchJSON schema,identity checksums,duplicate keys,prices,integer share quantities,INR units,typed status/action/exit records and unsupported payoff claims. An existing official bhavcopyZIP decoder verifies bounded expansion,CRC,single exact dated member,headers,dates,identities andEQ values. Malformed/unsuccessful responses are retained asREJECTED manifest events. ParsingPASS never authenticates full membership,permission,action coverage or vintage. Client-supplied observation clocks and authority flags are rejected; historical samples retain historical embedded dates but actual current local-ingest clocks and exposed classification.

Proposed future transport, only after separate permission/scope approval: allowlisted official or explicitly permitted institutional delivery routes,versioned request plans and response/error receipts. Record receiver clock quality and uncertainty; if its interval crosses a cutoff,deny as-of qualification. Bound attempts per source/window,traffic/storage and retries; stop on403/429. No login/cookie or limit bypass. Proposed attempt windows may be reviewed around pre-open and after-close publication opportunities; they never assert when a release exists. Only actually received and committed bytes qualify for a later cutoff. Recurring scheduling requires another explicit instruction and reviewed job/config hashes; none is installed.

Desired downstream qualification consumes complete master-scope receipts,stable lineage,typed instrument/status/series intervals,actual session calendar and dated action/exit amendments. Never trust a JSON `export_complete` claim by itself. Use pre-cutoff versions/effective states and exact60 d-2 observations before top100 selection. Future model/prediction stores must bind protocol,model,training,data,cohort andcutoff hashes and refuse late commits. Outcomes reference immutable prediction hashes;append pending/matured/censored/revised assessments. These stores must never target RAMA-Rank's genuine ledger.

Three uses are separate by origin and authority: exposed historical data for development/tests; newly captured forward source facts requiring source permission/capture authorization; and actual pre-cutoff research predictions with later outcomes requiring scientific/recording authorization. The current implementation supports only the first and synthetic fixtures. No historical download can be promoted to a newly observed or prospective prediction record. The demo records one permitted old special-session sample with its actual local ingest time and0 qualified forward rows.
