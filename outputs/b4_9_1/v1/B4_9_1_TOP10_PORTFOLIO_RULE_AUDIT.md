# B4.9.1 — Frozen Top-10 source audit

There are two distinct benchmarks; conflating them caused the apparent discrepancy.

| Source | Actual rule |
| --- | --- |
| Archived author baseline `outputs/b4_3/v1/source_review/code_baseline.py.txt` | Top10 forward outcomes averaged: fully invested analytical Top10 benchmark |
| Frozen NSE adaptation `research/rama_rank/protocol.json` | Explicit exposure0.90,cash0.10,max stock0.10 |
| Actual NSE calculation `research/rama_rank/risk.py` | B_ridge capped proportional allocation with equity budget0.90 and cap0.10; identical top-score inputs imply0.09each |
| Stored `outputs/b4_3/v2/theoretical_weights.csv` | Every B_ridge decision group checked:0.09positive weights,equity0.90,cash0.10 |
| `B4_3_PAPER_REPLICATION.md` | Explicit NSE adaptation:0.09per top stock,0.10cash |
| B49 revision2 | Same0.09each+0.10cash |

Thus the frozen NSE benchmark was **not fully invested**, although the archived author baseline was. The cash convention is explicit research methodology, not an accidental new inheritance from virtual-account accounting. No evidence that either old study had received an external human approval is manufactured: “frozen” does not mean “operator approved.” B49 faithfully retained the actual NSE adaptation. No weighting correction or cash optimization is warranted.

Switching to0.10each would alter secondary analytical-return scale/exposure and must be a distinct prospective variant, not a retroactive rewrite. It does not change the primary matched rank-IC experiment. Keep descending-score selection, alphabetical tie break,0.09each+0.10cash. New protocol revisions concern calendar/integration/safety only, not portfolio economics. No new outcome-based portfolio comparison was run. Hash-pinned evidence: `top10_source_comparison.json`; regression checks the stored weight groups.
