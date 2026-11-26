# B4.9.1 — Monthly recorder adapter

Implemented additive package `research/monthly_b491/`; sealed B43–B49 source,FastAPI,React,C++ and matching behavior are unchanged. The genuine-capable path exists but has executed **zero genuine writes**. Default configuration is `recorder_OFF_revision4.json` (OFF,paused,no approval references).

Path: reviewed exchange calendar → exact monthly window → hash-bound offline source/evidence intake → all40diagnostic rows → dynamically qualified names,minimum15 → unchanged B49 `make_candidate`,original frozen feature/Ridge/momentum arithmetic → deterministic ranks/percentiles → whole-cross-section B491_PREDICTION transaction. No separate fitted/scoring model was introduced.

Protocol revision4 canonical hash: `34300e0a83397a0854a7fb15eaf91265203ede3269edeb68a2aeac796f852b1c`. Processing `B491_MONTHLY_REAL_ADAPTER_V2`, hash `6dfb0916182ed78d94fdf0b459e8837481b5374cca648c4b80777ce26cb27ae4`. Model artifact `60575d38a59b9146f96250800518c58138e07c2ab3c904a11396a8c7f976ece4`; original file `e4e785284479ef8774b148ab28450286f63fe098a9bbc35e3af38fddb2b8adc1`. Revision2 and initial revision3 proposal/receipts remain immutable. Revision3 was unapproved; its bound initial implementation was superseded after failing adversaries, not silently rebound to patched code. `active_registry.json` points only to an **unapproved proposal**, never activation.

Input contract: `B491_SOURCE_SNAPSHOT_V1` with namespace,cutoff,40series and hash-pinned scoped review. Every series has two receipt references; optional old history-pair plus fresh current-pair. Receipt metadata binds instrument key,HTTP200,actual retrieved_at,allowlisted HTTPS daily endpoint URL,payload path/hash and namespace. Review `B491_SCOPED_REVIEW_V1` binds actual source files and40identity/action/basis/finality diagnostic rows with intervals. Missing or unsupported names stay explicitly excluded; no fabricated bars. REAL never accepts SYNTHETIC_QA namespace. Source URL text alone is not authenticity proof: an operator must substantively review provenance against actual acquisition evidence; local filesystem hashes cannot stop a privileged operator fabricating a receipt. No credentials/network fetching are in this adapter.

Prediction preserves model/processing/protocol hashes,cutoff,source retrieval/review/generation/append-request/event timestamps,anchors,190lookback slots/126minimum valid history,eligible/excluded names,features,scores,ranks,source/raw-bar hashes and20future sessions. Event created_at is obtained after acquiring SQLite BEGIN IMMEDIATE and immediately before INSERT; it is the actual transaction event timestamp, **not a claim of independently timestamped durable fsync completion**. Append-request time is distinct. Under-lock guard rechecks source hashes,config,two approvals and market-open deadline. Atomic unique event key prevents partial or duplicate cross-sections. Crash-before/during rolls back; after-commit-before-ack retries recover the same event. Identical already-committed recovery after open is read-only, not backfill. Different input bundle for the same decision is rejected.

No daemon,cron,broker connection,account coupling,web API or automatic startup task added. Existing provider acquisition must supply newly reviewed files at a later authorized run. `operator.py` is an explicit one-shot interface. Future schema-compatible ingestion and approval preparation are manual/operator responsibilities, not an unadvertised auto-collector.

```sh
.venv/bin/python -m research.monthly_b491.operator status
.venv/bin/python -m research.monthly_b491.operator evaluate
.venv/bin/python -m research.monthly_b491.operator preflight --calendar /absolute/reviewed_calendar.json --bundle /absolute/reviewed_snapshot.json --signal 2026-11-02
```

`record` and `mature-due` exist for a later separately authorized passive configuration; default OFF rejects writes. No command here grants approval. Reproduction tests: `.venv/bin/python -m pytest -q tests/test_monthly_b491.py`. Exclusive registry/QA publishers must not overwrite existing output paths.
