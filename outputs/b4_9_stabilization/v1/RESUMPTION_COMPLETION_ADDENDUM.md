# RAMA-Rank engineering completion from the interrupted state

Candidate7 engineering verification is complete: **63 passed, 0 failed, 0 errors,
0 xfail, 0 skipped**. The six original B4.9.6 counterexamples pass unchanged
through the new candidate. The cache interleaving, prediction-only source changes,
missing nested source, unavailable current view and pending-to-censored deadline
cases pass. Calendar, cap, terminal freeze, immutable prefix, dependency pins,
lost acknowledgements and thread/process initialization remain covered.

No repair source or existing test was edited during resumption. The two failures
in attempt4 came from a test process that overlapped the preceding test-file edit;
the saved current tests passed in the two-case probe and the completed full focused
run. Attempt3's censor transition failure and all other earlier failures remain
in their original logs. The first resumed full run was interrupted and remains
incomplete; use **focused_final_resumed.log** with **focused_final.xml** for the
completed result. The file named focused_final.log is an incomplete log.

Protocol hash: `66a60b805e6cb636f66d03337acef133653fd66c732f3421c38f00c9a2d87089`.
Processing hash: `71aa2d16434e1bcdb952e73ab1561373353460e33804f9132f684c1c73f715f2`.
The new hash-bound proposal and OFF configuration were absent at restart and
were written exclusively after inspection. Their local timestamp is not evidence
of production registration. Frozen science and recorder definitions match revision6.
All code/data/library pins validate. Registered, approved and activated remain false;
the inherited non-QA write guard continues to reject this unregistered candidate.

Engineering completion does not grant independent safety acceptance. That review,
any subsequent exact binding registration and distinct approvals remain outstanding.
No new phase was started. Real power-loss durability and privileged compromise
remain outside the tested scope.
