# Candidate8 bounded independent methodology and results

Scope: Candidate8 direct evaluation snapshot/read semantics, selected independent interleavings, bound frozen methodology and verified retained regression evidence; no live deployment, power-loss durability or source-authenticity certification.

| Finding or invariant | Evidence and disposition |
| --- | --- |
| Original candidate7 evaluation race | Reproduced failing on7; unchanged assertions pass on8 |
| Calculation-time correction / ordinary dependency change | New independent probes suppress current metrics and require retry |
| Control read/hash version consistency | FAIL: old parsed start scope bound to new conflicting file hash; reproduced twice |
| Failed validation / restart / retry | New independent probe passes; no old cached metric or appended evaluation event |
| Terminal sample / receipt tampering | New independent probes pass within stated integrity scope |
| Six B4.9.6 cases / closed calendar-cap-freeze-pins | Verified sealed execution against unchanged bound candidate8 code; no broad rerun |
| Isolation harness | Explained B conflict; both fresh corrected-harness regressions pass |
| Science / binding / OFF preservation | Verified unchanged; separate processing registration still required; none performed |

Fresh candidate7 original-race run: **0 passed, 1 failed, 15 deselected**.
Fresh candidate8 independent run: **8 passed, 1 failed, 0 deselected**. This is
the same original race (1 pass), six newly authored adversaries (5 pass/1 fail),
and two unchanged harness regressions (2 pass). Exact torn-control repeat:
**0 passed, 1 failed, 8 deselected**. All runs have **0 errors, skips or xfails**.
Repeats are not added into a fictional unique test total. Every result, ordinary
failure, emitted witness and stack is retained. No assertion was weakened, marked
xfail or edited after a failure.

The 82-case developer XML is parsed independently and its code/test/output hashes
are checked against the sealed manifest. It contains 82 passes, including the
six original B4.9.6 cases and closed invariants listed in test_receipt.json.
The 63-case rerouting is reconstructed exactly from the original source and six
documented substitutions: imports/fixture paths, revision assertion and subprocess
adapter. No scientific assertion change is present. This is reused verified
execution evidence, not a claim of 82 new independent test executions.

Each mutable test uses the independent /tmp basetemp and the original scratch-only
Ledger.connect fixture. A byte-identical copy of the corrected audit runner fuses
all old protected files/runtime against Python writes and disables test network
connections. No genuine recorder, broker, order or account path is exercised.
Production code and all earlier reports remain unchanged.
