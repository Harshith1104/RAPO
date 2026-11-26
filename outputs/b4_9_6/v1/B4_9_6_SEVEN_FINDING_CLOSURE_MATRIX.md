# B4.9.6 — Independent seven-finding closure matrix

| Finding | Original severity | Audit disposition | Evidence summary |
| --- | --- | --- | --- |
| F01 | HIGH | PARTIALLY CLOSED | Original stale endpoint rejected; late history and cached batch gaps remain |
| F02 | HIGH | PARTIALLY CLOSED | Simple mixed-gap original fixed; heterogeneous action evidence still loses known corrections |
| F03 | HIGH | CLOSED | 20+5 calendar dependencies and missing January/special-session damage reject |
| F04 | MEDIUM | PARTIALLY CLOSED | Ordinary durable failures/restarts pass; intent metadata and namespace race remain |
| F05 | MEDIUM | CLOSED | Inclusive 180 slots with missed/invalid decisions retained |
| F06 | MEDIUM | CLOSED | Definitive exclusions, atomic retry, first 126 prefix and immutable post-freeze handling pass |
| F07 | MEDIUM | CLOSED | 84-file closure, 10 data products, versions and copied tampering checks pass |

CLOSED is bounded implementation closure, not registration, design approval, source qualification or activation. All five original B494 failing cases fail again against preserved candidate 5 and pass unchanged assertions through candidate 6 with the independent generator. New failures reopen the broader F01/F02/F04 closure claims. No apparent candidate 6 failure is classified as legacy. Case IDs, test-emitted witnesses and exact source references are in `seven_finding_closure_matrix.json`, `new_findings.json` and final XML/logs.

The F06 original invalidated/no-outcome case now freezes an explicit exclusion without an invented outcome. Additional audit probes cover 179/180/181, empty interrupted freezes, real scratch post-freeze correction and a synthetic 126-event stopping prefix. F03 rejects unsupported December/January coverage instead of inventing 2027 sessions; F05 keeps missed opportunities and invalid decisions in lifetime accounting; F07 detects new and transitive copied-source changes. None of these successes compensates for the material open counterexamples.
