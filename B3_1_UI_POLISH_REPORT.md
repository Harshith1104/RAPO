# B3.1 — Midnight Glass refinement

Version 1 · 23 October 2026. Existing React/Motion design retained; no dependency migration or replacement application.

## Actual visual review

Two complete Firefox screenshot passes were generated **and visually inspected**: [pass 1](outputs/b3_1/v1/visual-pass1/visual.json), [pass 2](outputs/b3_1/v1/visual-pass2/visual.json). Each has 24 viewport captures, zero recorded console errors, and no document overflow at 360, 390, 768, 1024, 1280, 1440 and 1920 px.

Pass 1 exposed oversized provenance above the quote, duplicated fresh-state prose and a mobile price pushed below the fold. Pass 2 moved the price first, collapsed detailed identity/timestamp evidence into a native disclosure, removed repeated connection prose and tightened the ticket. Chart axes increased from 10 to 12 px; dense metadata and research legends received legibility corrections. Final functional-run ADANIPORTS rendering was also visually inspected after the company-name and keyboard refinements.

Evidence: [before mobile](outputs/b3_1/v1/visual-pass1/mobile_stock.png), [after mobile](outputs/b3_1/v1/visual-pass2/mobile_stock.png), [final ADANIPORTS](outputs/b3_1/v1/browser-v4/adaniports.png), [light theme](outputs/b3_1/v1/visual-pass2/light_stock.png), [historical chart](outputs/b3_1/v1/visual-pass2/historical_chart.png), [mobile ticket](outputs/b3_1/v1/visual-pass2/mobile_ticket.png).

## Refinements and boundaries

- Main quote uses exact server-issued integer-paise values and tabular INR formatting; no price tweening. Current identity is separated from archived research identity.
- Genuine Upstox and synthetic demonstration source labels are distinct. Socket state, instrument state, trade age and paper eligibility are not interchangeable.
- Upstox-session chart uses only actual bounded observations, available timestamps and sample count. Zero observations do not create a chart with arbitrary axes.
- Historical view shows exact stored coverage, vendor price-basis limitations and “not a current executable reference.” No live/history splice or invented corporate-action adjustment.
- Static frosted navigation, selective depth/borders, restrained active states and contrasting surfaces retain solid data panels. Existing dark/light tokens remain in use.
- Compact cash/fee breakdown, individual quote-state explanation, acknowledgment and explicit re-quote remain visible. Mobile sheets retain native dialog semantics, Escape and focus restoration; explicit Tab wrapping fixes the observed browser-chrome escape.
- Final offline inspection replaced an unfriendly non-JSON proxy parse error with explicit FastAPI connection guidance. Both API versions share the tested response reader; structured re-quote codes and uncertain-order handling remain intact.
- Markets/watchlist show per-instrument states. Research pages keep their archived negative/conditional findings; no HMM or Markowitz performance promotion.

Installed skills used: UI/UX Pro Max, frontend-design, glassmorphism, micro-interaction, 60fps-animation, accessible-animation and web-design-guidelines. They guided compact disclosures, selective static blur, transform/opacity motion, reduced-motion fallbacks and keyboard review. No sustained-frame-rate or formal WCAG conformance claim is made.

Source targets: `QuantTerminal.tsx`, `TradingChart.tsx`, `api.ts`, `midnight.css`, `ui/MarketViews.tsx`, `ui/OrderViews.tsx`, `ui/primitives.tsx`; new `instrumentStatus.ts` and `ui/QuoteProvenance.tsx`. Stream reducer/hook changes are described in the root-cause report. Final [empty/offline rendering](outputs/b3_1/v1/browser-v7/empty_session_no_arbitrary_axes.png) and [reduced-motion mobile rendering](outputs/b3_1/v1/browser-v7/reduced/reduced_motion_synthetic.png) were also inspected.

