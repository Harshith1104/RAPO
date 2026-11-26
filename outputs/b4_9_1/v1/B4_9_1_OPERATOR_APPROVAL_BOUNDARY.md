# B4.9.1 — Two separate operator approvals

Current mode **OFF**, paused, no approvals, no automatic job. Protocol revision 4 is a local proposal, not approved. Design-only review can proceed; no passive activation is requested now.

| Binding | Proposed value |
| --- | --- |
| Experiment | RAMA_RANK_MONTHLY_DYNAMIC40_B49_V1 |
| Protocol revision/hash | 4 / `34300e0a83397a0854a7fb15eaf91265203ede3269edeb68a2aeac796f852b1c` |
| Model artifact hash | `60575d38a59b9146f96250800518c58138e07c2ab3c904a11396a8c7f976ece4` |
| Processing version/hash | B491_MONTHLY_REAL_ADAPTER_V2 / `6dfb0916182ed78d94fdf0b459e8837481b5374cca648c4b80777ce26cb27ae4` |
| Future research-only destination | `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW/paper_trading/runtime/prospective-b45.sqlite3` |
| Earliest planned session | November 2, 2026, only if separately approved and all fresh gates pass before 09:15 IST |
| Current fresh check | PENDING_FUTURE_DECISION_DATE; not passed |

1. Review design: fixed 40-stock population, dynamic all-qualified eligibility, minimum 15, original 16-stock secondary cohort; unchanged Ridge, 20-session momentum and event-screened price returns; monthly first-calendar-session rule with no catch-up; exact 20 future slots; NSE Top-10 90/10 convention, not the author's 100% equity benchmark; censoring/revision rules; 126 matched-month / 180-slot terminal analysis and fixed dependence methods. Approval must name the exact revision/hash and state it does **not** authorize activation.
2. Only later, a distinct passive-only instruction may bind the same protocol/model/processing, ledger, first allowed future session and expiry. Activation approval must follow design approval; both must postdate revision registration and precede actual append. Both hash-pinned receipts need operator-instruction references, correct namespace and explicit `approved: true`. The `UNAPPROVED_*_template.json` files contain `approved: false` and null timestamps; they grant nothing. Existing generic MODE ON never substitutes for these approvals.
3. At authorized future preflight: recheck official session/closing applicability and superseding notices after cutoff; completed actual daily bars; two real stable provider receipts; identity/action/basis diagnostics for all 40 candidates across the consumed window; finite original features; at least 15 eligible names; model/code/source hashes and ledger health. October 26–30 remain required before November 2. The old 33-stock count is a reference, not guaranteed future eligibility. No impossible future evidence or original-download timestamp is requested.
4. Explicit one-shot command only: no autonomous scheduled job. A missed opening means ABSTAIN and the next calendar-month opportunity after a new qualified calendar, not retrospective catch-up. Disable by mode OFF / paused true, or revoke/remove the activation reference. Admission is rechecked inside the transaction after lock wait. A source/model/protocol/calendar conflict, fewer than 15 names, expiry or disconnection aborts. Duplicate/restart/after-ack-loss retries recover an existing commitment without duplicate records. Backups and files must not be edited to backfill.

This adapter has no trading method, UI action, broker call or account link. Approval concerns passive research only, never virtual/broker orders. Local files/hash-chain cannot withstand a privileged administrator; this is auditable local control, not public preregistration or external timestamp certification. No genuine approval was inferred from this implementation request or the user's concurrent app use.
