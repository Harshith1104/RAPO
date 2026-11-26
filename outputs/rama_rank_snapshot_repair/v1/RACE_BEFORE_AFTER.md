# Exact independent race: before and after

Before: the unchanged independent acceptance test fails against sealed candidate7.
A second scratch recorder commits an identity correction between event capture and
calculation. Returned mean delta IC is **0.9390243902439026**,
with no as-of head or view marker; the next read returns null. Exact chain heads,
the stack and witnesses are retained in before_race.xml/before_race_completed.log.

After: the **same unchanged function object** passes through the new candidate8
fixture/binding. The wrapper still uses the exact inherited calculation boundary
that the adversary intercepts. It detects the ledger advance and returns **null
current IC**, view **STALE_OR_INVALID_REQUIRES_RETRY**, and the exact original
snapshot head. This is an engineering repair result, not an independent safety PASS.

The real-thread variant also passes. Repeat/restart and missing-source restoration
checks pass without appending evaluation events or returning a cached old metric.
Verifiable stable/stale example receipts and their synthetic ledger prefixes are
in examples/. Snapshot and result hashes detect content changes; they are not
digital signatures or independent source-authenticity certificates.

Processing hash: `6c977cefd8d6651901eb795fbe0a0f26c11057457305f2b43faa4f213485b976`.
Protocol canonical hash: `fe26cb5dd0e3d52e735455ee6f02c99b758cc98a96ea4c6b6a7e624383e5e219`.
Exact compact before/after evidence: race_before_after.json.
