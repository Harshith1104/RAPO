# B2.5 final gate — v1

2026-10-23.

**FUNCTIONAL REDESIGN ACCEPTED WITH EXPLICIT EXISTING PRESERVATION FAILURE.**
This is not an all-green repository gate or a production/trading certification.

- Actual project-local skills installed/read/applied; Motion and self-hosted
  font installed. Working reusable Midnight Glass React source, all major routes,
  distinct phone/desktop navigation and dark/light themes implemented.
- Real Firefox:13 grouped acceptance checks passed, including genuine Upstox
  changing quotes, desktop BUY5/SELL2, mobile BUY/SELL, fee/cash/ledger assertions,
  expired-reference rejection, restart persistence, reduced motion and segregated
  synthetic-account trading. Zero real brokerage orders.
- Final visual run:24 screenshots, seven requested widths without page overflow,
  inspected before/after and repeat refinements. One hard-navigation font request
  cancellation remains recorded; no claim of universally empty consoles.
- Frontend:55 tests passed, production TypeScript/Vite build passed. C++:all five
  Release targets passed. Python:600 passed, **one failed**—the unchanged known
  `.gitignore` preservation mismatch. No previously passing regression failed.
- Original protected inventory 1,259/1,260 unchanged; the sole mismatch remains
  `.gitignore`. Backend, provider, ledger engine, research adapters, historical
  conclusions and previous B3 output/report hashes unchanged. No secret inspection
  or `.env` edit; metadata-only precision limitation is documented.

Authoritative evidence and limitations:

- [Implementation and startup](B2_5_UI_REDESIGN_REPORT.md)
- [Installed skills](B2_5_INSTALLED_DESIGN_SKILLS.md)
- [Design system](B2_5_DESIGN_SYSTEM.md)
- [Browser screenshots and acceptance](B2_5_BROWSER_VISUAL_QA.md)
- [Motion/accessibility](B2_5_MOTION_ACCESSIBILITY.md)
- [Preservation audit](B2_5_B3_PRESERVATION.md)

Remaining restrictions: five-equity authorized-data pilot/entitlements and mapping
expiry, approximate virtual LTP fills without liquidity modeling, no live HMM,
no automatic order conversion, no independent certification promotion. No formal
WCAG-AA or sustained 60fps certification. The strict historical hash gate remains
unresolved; do not remove the `.env` ignore rule or rewrite an old manifest to
conceal it. Stock sub-tabs/timeframes remain local UI state.

Test services were isolated from default accounts and are stopped at handoff.
Use the documented startup commands to launch the application. No B4, research
refit, new optimization, broker execution, paid-data acquisition or publication.
**Stop after B2.5.**
