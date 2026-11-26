# Unchanged counterexamples and observed fixes

| Test / release | Candidate 7 | Candidate 8 | Candidate 9 |
|---|---|---|---|
| Original correction-during-evaluation race | FAIL, reproduced | PASS, newly replayed | PASS, newly replayed |
| C8-ACCEPT-01 control parse/hash race | Not applicable | FAIL, reproduced | PASS, newly replayed |

Candidate 7 returned accepted delta IC `0.9390243902439026` without the necessary snapshot marking after a committed correction. Candidate 8 fixed that race but its control reader parsed first-signal `2026-11-02` while binding replacement first-signal `2026-12-01`. The new receipt hash equalled the replacement hash; retry was false and IC remained `0.9390243902439026`. Candidate 9's unchanged test witnesses old parsed controls and their old captured digest, different live bytes, null current IC and explicit retry. Both old defects are reproduced, not assumed from prior reports.

Additional independent atomic replacements occur at `Path.read_bytes`, after byte capture and **before JSON parsing**. Same-length and restored-mtime control changes are detected without ledger advancement. Source-byte change, source deletion and a return-observer exception all suppress current metrics; restored dependencies reproduce stable snapshots without appending events. Truncated prefixes and resealed inconsistent head/control proofs are rejected.

All stores and deliberate replacements are synthetic scratch fixtures under `/tmp/rama_candidate9_independent_*`. No genuine observation is created. Exact witnesses are in `test_evidence.json` and the three XML files.
