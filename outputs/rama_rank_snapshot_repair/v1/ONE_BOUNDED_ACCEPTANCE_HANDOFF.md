# One bounded independent acceptance check — handoff only

Review only the C7-ACCEPT-01 direct-evaluation snapshot repair at protocol
`fe26cb5dd0e3d52e735455ee6f02c99b758cc98a96ea4c6b6a7e624383e5e219` / processing `6c977cefd8d6651901eb795fbe0a0f26c11057457305f2b43faa4f213485b976`.
Verify the sealed unchanged candidate7 failure and the new source/binding diff.
Confirm the original race function actually uses candidate8 fixtures and the
inherited calculation hook. Challenge head advance, source/control dependency
change, unavailable final validation, initial read/calculation failure, repeated
reads and restart. Check that receipt IDs/fingerprints/result hashes and an actual
ledger prefix verify, and tampering is detected.

Confirm that quiet results are explicitly historical as of the recorded head,
never unqualified CURRENT. Changed/unavailable cases must suppress current metrics
and require retry. Check the distinction between immutable frozen terminal content
and current formal inference, and that corrections never reopen collection.
Inspect the 63-case rerouting diff and six original counterexample results. Reuse
completed unrelated regression receipts; do not start a broad new audit or data phase.

Reproduction (new output names and a fresh /tmp basetemp are required):

```sh
PYTHONDONTWRITEBYTECODE=1 RAMA_SAFE_PATHS='outputs/rama_rank_snapshot_repair/v1/test_candidate8_regressions.py outputs/rama_rank_snapshot_repair/v1/test_snapshot_repair.py' RAMA_SAFE_BASETEMP=/tmp/rama_c8_independent_acceptance RAMA_SAFE_RECEIPT=independent_selection.json RAMA_SAFE_XML=independent.xml .venv/bin/python outputs/rama_rank_snapshot_repair/v1/safe_suite.py -vv -p no:cacheprovider
```

Keep all stores/fixtures in scratch space. Preserve all existing outputs and seals.
The runner uses an exclusive selection receipt, so a repeated invocation must use
new names. This command is a handoff and was **not** launched as another phase.
An independent decision must state scope and limitations; developer tests do not
constitute independent PASS. No registration, approval, activation, broker path or
RAMA-X work is included. If accepted later, operational steps still require their
separate exact binding and approvals; no automatic continuation follows.
