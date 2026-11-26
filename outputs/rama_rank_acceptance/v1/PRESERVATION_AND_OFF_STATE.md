# Independent preservation and OFF state

**5731/5731 protected files match**,
including all 5,610 original protected files and previously completed mission
artifacts. **130/130 runtime files** match, and the runtime file set is unchanged.
Every old completion receipt and source binding included at the independent
baseline remains unchanged. Candidate7 production code was not rewritten.

Genuine ledger chain independently recomputed: **47 events**, **0 predictions**,
**0 outcomes**, head `4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b`. No WAL/SHM/journal sidecar
is present. SQLite inspection uses read-only immutable mode and query_only.
All active account database hashes, including the previously app-modified b0
database, match this mission's unchanged baseline; exact hashes are in the JSON.
No historical account hash was restored or a prior baseline rebased.

Registered protocol, Ridge file/artifact hashes, registry references, design/passive
approval references and first-signal references are unchanged. All relevant recorder
configs are OFF/paused with null approvals/start references. Candidate7 remains
unregistered/unapproved/inactive. The non-QA write prohibition is unchanged.
Environment-file metadata matches; secret contents were not read or hashed.

The original broad suite remains 1,053 passed, 16 ordinary failures, 7 legacy xfails,
186 deselected. Eleven failures target preserved older candidates, four compare
historical account baselines, and one is the now-reproduced audit-runner exception
conflict. New independent failures are reported separately and not called legacy.
No broad account/order or trading path was executed.
