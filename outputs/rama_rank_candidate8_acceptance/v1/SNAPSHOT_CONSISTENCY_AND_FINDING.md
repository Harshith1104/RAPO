# C8-ACCEPT-01 — MEDIUM: torn control version in snapshot identity

Root cause: research/safety_snapshot/adapter.py:13 parses controls with read(self.path)
and then hashes the path in a separate read. A legitimate file replacement between
those reads yields old parsed settings and the new file's digest. snapshot_evaluate
copies that pair at evaluation.py:66–69 and uses it for identity/dependency binding
at lines 72–81. Both pre/post observations then match the new hash, so lines 91–102
do not require retry. The calculation and ledger binding still use old parsed controls.

Independent scratch repro replaces only the QA control file between parse and
digest. Used first signal: **2026-11-02**; hashed file first signal:
**2026-12-01**, which conflicts with the existing bound namespace/start. The ledger
head never changes. Returned view is **HISTORICAL_AS_OF_LEDGER_HEAD**;
retry_required is **false**; current mean delta IC is **0.9390243902439026**;
validation reasons are empty. The public receipt verifier accepts that same prefix
and receipt. The recorded configuration hash is the replacement hash, not the hash
of the controls actually used. Two runs independently reproduce the mismatch.

First-run old hash: `f413adb16da42c8c4622f0b980fac9647e19bd8f89d8e5463c461a10a7ad5c35`.
First-run new/receipt hash: `7eb3731678f58324b6e7af2a955004f94c01de6e4498d1bffb4669f15097834b`.
The read-only fresh-reader diagnostic on that exact replacement control file
correctly raises EVALUATION_SNAPSHOT_UNAVAILABLE_RETRY with
INITIAL_PROCESSING_BINDING_CONFLICT. Thus the allegedly consistent receipt does
not describe a replayable control/ledger combination. Its metrics are valid for the
OLD context; this finding does not claim an incorrect label, mutated terminal
sample, genuine event or authorized live operation.

Minimum correction only: parse and hash one captured byte buffer, bind effective
controls/start scope to that same version, and compare post-calculation bytes
against the captured hash so a replacement requires retry. Apply that consistency
rule to other parsed-and-hashed snapshot documents. Preserve the scientific model,
protocol and exact test. **No fix was implemented and no remediation phase begun.**

Otherwise, candidate8 correctly detaches a chain-verified event prefix, hashes its
head/count/content, fingerprints bound dependencies and suppresses current metrics
for detected calculation-time changes or failed validation. Stable responses never
promise unqualified CURRENT. Independent probes confirm ordinary control changes,
calculation-time corrections, restart/retry and terminal separation. Receipt/prefix
hashes reject the tested tampering and cross-field inconsistencies. They are not
origin signatures, and this review does not claim resistance to fully recomputed
forgeries by an actor able to replace all unsigned evidence.
