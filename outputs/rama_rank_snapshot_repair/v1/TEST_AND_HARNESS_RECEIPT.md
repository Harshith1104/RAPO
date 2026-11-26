# Focused regression and harness evidence

Final developer run: **82 passed, 0 failed, 0 errors, 0 skipped, 0 xfail**.
It comprises **63 previously passing candidate7 focused regressions replayed on
candidate8**, including all six original B4.9.6 counterexamples, and **19 targeted
snapshot/acceptance/harness checks**. Calendar/deadline, 180-slot inclusion,
correction invalidation, source pins, terminal freeze and lost-ACK contracts remain
covered. Thread/process mutations use isolated stores and source fixtures only.

The candidate7 regression copy changes only fixture/import/subprocess routing,
the candidate filename/revision assertion and the copied-runtime parent filename.
All scientific/safety assertions remain. The exact diff and transformation list
are retained. The original independent evaluation-race body is not changed at all.
The known overly strict immediate rejection-ACK expectation was not silently added
as a passing contract: its old red evidence is retained; the accepted explicit-
uncertainty/explicit-retry contract is replayed unchanged instead.

Before repair: **1 ordinary race failure, 15 deselected**. Smoke: **2 passed,
17 deselected**, overlapping final cases and not pooled. A startup log records a
runner-creation timing error before any tests ran; it is not an application failure
or a completed result. The subsequent completed before-race run is authoritative.

The earlier harness conflict independently reproduces: **1 ordinary failure,
53 deselected**, PermissionError from the old protected-write hook before the OS
occupied-exclusive-create FileExistsError. Classification remains B, audit harness
exception incompatibility. The prior corrected runner is copied byte-identically;
it rejects occupied exclusive create with FileExistsError while all other protected
writes remain denied. Both exact original AX1 assertion and distinct protected-
write regression pass in the final run. Earlier logs, runner and reports are sealed
and unchanged. No RAMA-X research or qualification rule was modified.

No broad suite, account/order path or market research run was executed. The older
broad-suite failures and expected legacy failures remain in their original receipts.
This task makes no new claim that those preserved historical suites are green.
