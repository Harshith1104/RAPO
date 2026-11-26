# Completed regression evidence and preservation

The completed broad baseline is **1,053 passed, 16 ordinary failures, 7 expected
legacy xfails, 186 deselected**. Its 16 failures comprise **11 preserved older
candidate counterexamples**, **4 historical account-baseline mismatches**, and
**1 write-fuse/exception-type conflict**. None was edited, xfailed, suppressed or
reported as a pass. The seven legacy xfails are a separate category. The historical
pre-B0 .gitignore discrepancy also remains disclosed in the original reconciliation.
The mission baseline was neither rebased nor restored to those historical hashes.

The separately completed final candidate suite is **63/63 passed**. AX2 retains
its **37/37 passed** result with unchanged implementation hashes. The existing
isolated C++ release run retains **5/5 passed**. These scopes overlap earlier
work and must not be added into an invented unique total. The zero-case
safe_full.xml and the first interrupted focused_final.log are incomplete results.
No large suite was repeated: its completed baseline was already available.

Independent final checks match **5,610/5,610 protected files** and **130/130 runtime
files**, including the exact runtime file set. Every pre-resumption mission file
also matches its captured hash. Prior B491/B492/B493/B494/B495/B496/AX1 seals match.
Controls, approval references, frozen model bytes and environment-file metadata
match; secret contents were not read or hashed. The genuine ledger hash chain has
**47 events, 0 predictions and 0 outcomes**, head
`4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b`. Recorder mode is **OFF**, with existing
configs paused and approval/start references null. Candidate7 has the same OFF
posture and has not been registered, approved or activated.

Tests use independent scratch stores. The reviewed safe_suite.py adds protected
file/runtime write rejection and disables test network connections; subprocess
QA tests additionally enforce their own scratch-only Ledger.connect boundary.
No application/account/order suite was launched. Full machine-readable categories,
case IDs and limitations are in failure_reconciliation_final.json. Passing focused
engineering tests are neither genuine prospective evidence nor a scientific result.
