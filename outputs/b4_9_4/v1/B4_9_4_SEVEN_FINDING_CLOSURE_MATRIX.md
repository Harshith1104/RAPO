# B4.9.4 — Seven-finding closure matrix

| Finding | Independent verdict | Reason |
| --- | --- | --- |
| B492-F01 | PARTIALLY CLOSED | Original rejection flags propagate;stale source/finality review remains admissible |
| B492-F02 | OPEN | Known corrections are lost when any consumed dependency is missing |
| B492-F03 | CLOSED | Reviewed20+5coverage enforced;December1/December29case rejects;2027not invented |
| B492-F04 | PARTIALLY CLOSED | Ordinary receipts/recovery work;append-time rejection leaves no durable history |
| B492-F05 | CLOSED | Independent start/counters and inclusive180boundary supported in bounded tests |
| B492-F06 | PARTIALLY CLOSED | Ordinary freeze/stop works;invalidated-unmatured case prevents cap latch |
| B492-F07 | CLOSED | Independent75file graph and9data pins match;actual copied-helper changes reject |

Exact ordinary failed/passed adversaries and their source-derived witnesses are in `seven_finding_closure_matrix.json`, `adversarial.xml`, `counterexample_repeat.xml` and `residual_findings.json`. “CLOSED” is bounded closure of that implementation defect,not experiment approval or proof of profitable/real deployment. F03is fixed by rejecting the unsupported December horizon,not by acquiring the missing calendar. F05does not assert that a15-year real calendar/deployment was validated. F07covers the actual local import graph and selected version boundary,not runtime binary/admin attestation.

Original controls that survived independent probes: custom/missing source rejections exclude affected labels; unrelated future action scope does not invalidate consumed inputs; exact20+5session indexing and deadline-only damage reject; lost acknowledgment of a committed operational receipt recovers one receipt; counters distinguish duplicate attempts/missed slots; an ordinary empty terminal snapshot prevents later prediction appends; copied normalizer/control/scoring helper edits reject; omitted pins reject while unchanged-byte timestamp changes pass; OFF never reaches a writer.
