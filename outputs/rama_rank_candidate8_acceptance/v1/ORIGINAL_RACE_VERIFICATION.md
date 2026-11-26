# Original race: independently reproduced on7 and closed on8

The exact function in outputs/rama_rank_acceptance/v1/test_independent_acceptance.py
is re-executed unchanged against candidate7 (original7.xml/log): it fails with
accepted delta IC 0.9390243902439026 and no as-of marker after a committed correction.
The same function object, using only private fixture/class/binding routing, passes
against candidate8 in independent.xml. Candidate8 returns null current IC, the
captured ledger head, and STALE_OR_INVALID_REQUIRES_RETRY. Its calculation boundary
really is intercepted by the original adversary; the test is not merely asserting
that an unrelated wrapper exists. Source/binding pins ensure the candidate8 path.

This closes C7-ACCEPT-01 in its demonstrated scope. It does not close the new
pre-capture control-version mismatch found by this bounded review. Full witnesses,
exact heads and the original test file hash are in original_race_verification.json.
