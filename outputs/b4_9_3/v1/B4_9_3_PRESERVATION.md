# B4.9.3 — Preservation and genuine-ledger integrity

Pre-existing checkpoint: **5355/5355 files unchanged**. Mutable user runtime: **130/130 files unchanged**, with the file set unchanged. These are current-phase before/after results, not a rewrite of the old B491125/126 comparison.

The genuine ledger was opened read-only/immutable for independent canonical chain checks: **47 events**, unchanged head`4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b`, zero genuine predictions/outcomes, no new event types. No schema initialization, cleanup, reset, truncation or account restore was performed. Model file SHA`e4e785284479ef8774b148ab28450286f63fe098a9bbc35e3af38fddb2b8adc1`and artifact`60575d38a59b9146f96250800518c58138e07c2ab3c904a11396a8c7f976ece4`remain unchanged. Revision 4 registration/configuration and all sealed source files match.

B49 seal 66/66, B491 seal 1496/1496 and B492 seal 11/11 match; their protected nested evidence is covered by the full checkpoint. `.env`metadata remains unchanged; contents were not inspected or hashed by this work. Existing secret-protective ignore rules remain. Git status is unavailable; no invented clean-tree/diff claim. Existing user services were not stopped or manipulated.

`before.json` and `preservation_receipt.json` retain exact hashes, event counts/types and scope. Final completion seal covers only closed new artifacts, code and tests and excludes itself/open stdout. This is local tamper evidence, not external timestamp certification, source authentication or independent safety approval.
