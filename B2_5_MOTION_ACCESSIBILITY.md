# B2.5 — Motion and accessibility

Motion 14.6.0 (`motion/react`) is installed and used, not merely documented.
The installed glassmorphism/micro-interaction/60fps/accessibility skills informed
the following implementation and review.

## Motion policy

- One shared `MotionConfig reducedMotion="user"`.
- Small transitions 200 ms, feedback 120 ms, dialogs 250 ms; restrained spring active
  navigation. No interpolation of received prices or accounting balances.
- Page entrance changes transform/opacity without key-remounting the quote
  store; stock chart identity is independent of clock ticks. Chart updates are
  immediate actual values. Sidebar collapse itself is immediate layout change;
  active navigation indication animates. No claim of animated sidebar width.
- `useReducedMotion` removes page/dialog translation; short opacity cues remain.
  CSS removes skeleton loops and press translation under OS reduced motion.
- Glass blur is static. Unsupported-backdrop-filter, reduced-transparency media
  and explicit opaque-surface preference fallbacks preserve controls and values.
  Financial modal details are opaque in both themes even with normal effects.
- Exiting market rows are inert so an obsolete search result cannot be clicked
  while its opacity falls. No disabled safety gate is relaxed for animation.

## Actual browser checks

Firefox's isolated reduced-motion profile set `ui.prefersReducedMotion=1`;
`matchMedia('(prefers-reduced-motion: reduce)').matches` returned true. In that
real browser the mobile synthetic BUY1 and SELL1 flows completed, and the
authorized ledger was unchanged. This is not a CSS-only mock of the preference.

Native `<dialog>.showModal()` provides modal/inert behavior. Initial focus enters
the dialog; Tab stayed inside the mobile menu, Escape closed it and restored
More-button focus. Pending submissions lock cancellation. Final visual QA also
canceled mobile BUY confirmation and verified focus returned to the trading dock
when the original ticket element was no longer mounted. Dialogs scroll inside
the viewport and preserve safe-area spacing.

Skip link, visible focus rings, semantic headings/navigation/tables, labeled
fields/checkbox hit areas, signed price changes, textual connection/status
badges and polite status/error roles are present. Exact chart labels are never
announced on every tick. Requote and stale/insufficient-resource guidance remain
visible; disabled review buttons are an intentional financial-safety exception
to the guideline preference for enabled generic form submits.

Selected opaque-surface contrast checks: **18/18 passed**, minimum selected text
ratio 5.11:1; separate field-boundary tokens exceed 3:1. See `contrast.json`.
This is not an exhaustive composited-glass/disabled-state contrast certification.

## Final source audit

Applied the freshly retrieved
[Vercel Web Interface Guidelines](https://raw.githubusercontent.com/vercel-labs/web-interface-guidelines/main/command.md).
Relevant findings/actions in file:line format:

- `src/ui/primitives.tsx:65` — focus restoration now has a connected-element/dock fallback.
- `src/ui/MarketViews.tsx:18` — departing search rows inert; primary market navigation uses real anchors.
- `src/midnight.css:53` — separate visible input/select boundaries; opaque modal surface.
- `src/ui/OrderViews.tsx:16` — labels and stale/cash/holdings guidance retained; review stays safety-disabled until eligible.
- `src/QuantTerminal.tsx:132` — sub-tabs/timeframes remain local state, not independent deep links (remaining limitation).

Checks are targeted, not a blanket WCAG2.2-AA certification. Remaining work would
include assistive-technology testing, keyboard-complete chart exploration,
cross-browser/hardware-touch testing and an exhaustive contrast/content audit.
