# Minimal C8-ACCEPT-01 repair — inactive candidate9

Before modifying implementation, the unchanged candidate8 adversary reproduced:
**1 ordinary failure, 8 deselected**. Candidate8 used old parsed controls but recorded
the replacement hash, returned accepted IC and said no retry was needed. Its original
source, sealed reports and all prior failure evidence remain unchanged.

Candidate9 changes only control capture and the associated evaluation receipt:

- Operator JSON and its protocol document are each captured once as bytes. Parsing
  and SHA-256 use exactly those buffers. Initial snapshot dependency observations
  reuse the captured hashes; the documents are not reopened to establish them.
- A distinct live return-time validation checks required files/dependencies. Changed
  or unavailable bytes suppress current metrics and require explicit retry, even
  if size, mtime and ledger head do not change.
- Receipts carry exact effective controls, captured document bytes/digests, protocol/
  processing identity, event-prefix/head and dependency fingerprints. The verifier
  checks captured bytes against digests, parsed controls, referenced protocol,
  namespace/ledger and the existing snapshot/prefix hashes. Tested inconsistencies
  are rejected even when outer hashes are recomputed. These are integrity checks,
  not digital signatures or independent source-authenticity proof.

After: **15 passed, 0 failed, 0 errors, 0 skips, 0 xfails**. The exact original C8
function/assertions pass using only private release/instrumentation routing. The
hook fires and the emitted witness confirms old controls, old captured digest,
different live replacement bytes, null current IC and explicit STALE/RETRY. This
is not an inactive hook or a substituted assertion.

Coverage includes one capture per document, atomic operator/protocol replacement,
equal-timestamp/same-size updates without ledger advancement, missing return-time
controls, repeated reads/restart/retry, and inconsistent receipt proofs. Affected
calculation-time correction, original C7 race, terminal and receipt-integrity
assertions are replayed. Smoke **2 passed, 13 deselected** overlaps final cases and
is not pooled. The sealed **82-pass** candidate8 receipt and unchanged underlying
code are verified and reused; no broad rerun was performed or relabeled as new
candidate9 execution. The earlier harness conflict remains separately explained
in its unchanged sealed evidence.

New code is limited to research/safety_control_capture/. It subclasses candidate8
and retains the existing evaluation/return-validation flow, writer, calendar,
correction, scoring and terminal arithmetic. changed_code.diff shows the exact
copy/override changes. No model, scientific protocol or terminal sample changed.

Canonical proposal hash: `02ee3bb29a44dbb4c0b7e7c80872221cb7fa4abed8a3c379a4d2bc8749d674b4`.
Processing hash: `a6c03cde490b5cf0ef9a6d19279d621ca72817c795930cb15539ba9555b979ed`.
All **95 code** and
**13 data** pins and library versions
validate. Frozen scientific sections and recorder definition equal candidate8 and
registered revision4. This is a new local proposal, not registration or approval.

Preservation: **5881/5881
protected files** and **130/130 runtime files** match, including account databases,
candidate8, prior seals and RAMA-X. Genuine ledger remains **47 events, 0 predictions,
0 outcomes**, head `4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b`. Frozen Ridge SHA-256:
`e4e785284479ef8774b148ab28450286f63fe098a9bbc35e3af38fddb2b8adc1`. Environment metadata and all registered controls/
approval references match; secret contents were not read or hashed.

Candidate9 remains **inactive, unregistered and unapproved**, recorder **OFF/paused**,
null approvals/start references. Independent safety PASS is **not claimed**. This
task stops after the specific repair; no next numbered campaign is launched.
