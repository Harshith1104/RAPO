# Final exact candidate-9 authorization brief

**Decision: AWAITING_EXPLICIT_INACTIVE_REGISTRATION_AUTHORIZATION.** The current prompt authorizes preparation only. The proposed external destination does not exist; there is no completed registration record to inspect. `registration_record_PROPOSED.json` here is the concrete new proposal, with null authority, instruction reference and execution time. It does not replace the old preview or active registry.

| Subject | Exact identity |
|---|---|
| Accepted adapter | `research.safety_control_capture.adapter.SafetyRecorder` |
| Protocol canonical hash | `02ee3bb29a44dbb4c0b7e7c80872221cb7fa4abed8a3c379a4d2bc8749d674b4` |
| Processing canonical hash | `a6c03cde490b5cf0ef9a6d19279d621ca72817c795930cb15539ba9555b979ed` |
| Protocol file SHA256 | `430ccc664e383f1ba3f932c6716b4556b493e28bf3be0067081c7abe190c3781` |
| Parent protocol / processing | `fe26cb5dd0e3d52e735455ee6f02c99b758cc98a96ea4c6b6a7e624383e5e219` / `6c977cefd8d6651901eb795fbe0a0f26c11057457305f2b43faa4f213485b976` |
| Immutable closure |95 code pins,13 data pins; complete pin sets in the proposed record |
| Independent acceptance |Exact candidate 9 inactive control capture, snapshot consistency and tested return validation:15 mandatory cases and 82 retained regressions; not genuine deployment acceptance |

The sole later action is to publish one immutable **external administrative INACTIVE registration record** at `outputs/rama_rank_external_inactive_registration/v1/registration_record.json`, with actual execution time and a separately issued human instruction/authority reference. Necessary parent directories and a same-directory prepared temporary file may be created. No active registry, scientific protocol, accepted implementation, approval, genuine ledger or runtime file may change. The resulting administrative event records registration in this external inventory; runtime registration remains unchanged and unapproved.

Exact proposed invocation, **not executed**:

```bash
PYTHONPATH=. .venv/bin/python -B outputs/rama_rank_final_registration_decision/v1/REGISTER_INACTIVE_PROPOSED.py.txt --execute-inactive-registration --authorization /absolute/path/to/later-human-issued-inactive-authority.json
```

Run only from the exact repository and only after a later explicit human authorization of this mechanism and subject. The human/operator must independently verify the instruction and identity; the JSON is an attestation, not a cryptographic human signature. `AUTHORIZATION_FIELDS_REQUIRED.json` is deliberately unapproved and contains no fabricated authority. The proposed script was statically parsed only and was never invoked, including in a dry-run mode. Candidate 9 independent acceptance covers the unchanged subject, not this new publishing invocation or a future real entrypoint.

The invocation checks its sealed package and all original protected hashes; subject/library/model/science bindings; OFF/paused and null approvals; scope, dates and expiry of the later operator attestation; no target/symlink and no overwriting. It fully writes/fsyncs a temporary file, then publishes by an exclusive hard link and fsyncs the directory. It produces a stdout receipt; it cannot call a recorder, scheduler, network or broker. The operator must still check quiescence and absence of concurrent control changes; this file-level mechanism is not a system-wide lock or source-signature guarantee.

Partial failure before publication leaves no registration target, possibly prepared bytes after a process/OS crash. Inspect and preserve failure evidence; do not treat those bytes as registration. Failure after publication may leave a valid record despite a missing stdout acknowledgment: inspect target hash and bound authority/time before any retry. A retry refuses an existing destination rather than duplicating or overwriting it. If postchecks fail, retain the published record and investigate; never automatically delete or roll back ledger history. Filesystem crash durability depends on the actual filesystem and is not proven by synthetic tests.

Withdrawal/rollback means a later explicitly authorized, dated linked withdrawal or supersession, preserving the immutable original. There is no operational capability to disable because none is enabled. Keep OFF/paused and the deliberate inherited genuine-write denial intact. A future consumer or registered genuine-entrypoint closure needs its own design, immutable identity and independent acceptance if pinned dependencies change; none is introduced now.

Independent post-verification must rehash the record/subject/evidence, check real authority/date and INACTIVE/no-later-grants fields, compare all pre-action protected/runtime bytes and the ledger's47 events/head/zero predictions/outcomes, and observe OFF/paused. The active registry is a candidate 9 immutable data pin; repointing it invalidates acceptance. Fresh scientific approval, source/passive entitlement, genuine recording authorization, an accepted genuine registered entrypoint and final activation remain separate gates. Trading/deployment remains outside scope.

**Exact next human decision:** whether to authorize this subject-bound, single-record external administrative action and designate its executing authority. No additional candidate repair is proposed.

AWAITING_EXPLICIT_INACTIVE_REGISTRATION_AUTHORIZATION
