# B2.5 — Actual Firefox visual and functional QA

Headless Firefox with WebDriver BiDi trusted pointer/keyboard input, not a static
mockup or API-only order test. Tested local frontend 5174 and backend 8010. Account
and order mutations went through the UI; diagnostic API requests were read-only
GET/OPTIONS. No default paper-account reset or real broker execution.

## Before and after

These captures use separate isolated accounts and different actual quote times;
they are layout evidence, not a matched financial-performance comparison.

| View | Evidence |
| --- | --- |
| Before B3 stock page | [Original stock](outputs/b3/v1/browser-v5/01_authorized_stock.png) |
| After dark stock | [Midnight Glass RELIANCE](outputs/b2_5/v1/pass4-final/02_reliance_dark.png) |
| After light stock | [Light RELIANCE](outputs/b2_5/v1/pass4-final/11_reliance_light.png) |
| Overview dark/light | [Dark](outputs/b2_5/v1/pass4-final/01_overview_dark.png), [light](outputs/b2_5/v1/pass4-final/12_overview_light.png) |
| Markets/watchlist | [Markets](outputs/b2_5/v1/pass4-final/04_markets.png), [watchlist](outputs/b2_5/v1/pass4-final/05_watchlist.png) |
| Populated portfolio/orders | [Portfolio](outputs/b2_5/v1/browser-v6/portfolio_after_sell.png), [orders](outputs/b2_5/v1/browser-v6/orders_after_sell.png) |
| Mobile stock/ticket | [Stock](outputs/b2_5/v1/pass4-final/13_mobile_reliance.png), [BUY ticket](outputs/b2_5/v1/pass4-final/14_mobile_order_ticket.png) |
| Confirmation/SELL/menu | [Mobile confirmation](outputs/b2_5/v1/pass4-final/17_mobile_confirmation.png), [SELL ticket](outputs/b2_5/v1/pass4-final/15_mobile_sell_ticket.png), [navigation](outputs/b2_5/v1/pass4-final/16_mobile_navigation.png) |
| Saved HMM research | [Two-/three-state probabilities and caveats](outputs/b2_5/v1/pass4-final/08_hmm_research.png) |
| Markowitz/Strategy Lab | [Weights, cash, diagnostics and blocked forward model](outputs/b2_5/v1/pass4-final/09_markowitz_strategy.png) |

## Review iterations, including failures

First review (`pass1/`) found crowded watch-card labels, notices covering order
controls, undersized critical metadata, low-readability modal capture and
screenshots showing initial skeletons rather than saved HMM results. Fixes:
stronger column specificity, timed success notices, larger critical ticket/source
copy, opaque dialogs and explicit readiness/animation-settle waits.

`pass1` also missed More while a preceding dialog was still exiting; `pass2`
waited for the first alphabetical market row to have a price even though that
instrument is outside the genuine five-equity pilot. Those were runner errors,
not reasons to invent quotes or relax native modal behavior. Their evidence is
retained. `pass2b` completed 23 screenshots with zero console errors.

Further review identified Firefox full-document capture artifacts for fixed
chrome at nonzero scroll, and captures of a translucent entrance mid-transition.
The runner now resets scroll for page captures and uses actual viewport captures
for dialogs. `pass3` and final `pass4-final` retain evidence of improvements.
The final pass completed 24 captures, including mobile confirmation cancellation
and verified focus restoration to the dock.

During functional QA early runs encountered unsettled initial native-select
focus, native popup key handling and a TIME_WAIT preflight-port issue. The runner
now waits for initial account/font readiness, uses the tested trusted keyboard
sequence and permits socket reuse only for preflight. `browser-v5` passed real
desktop trades, then selected an exiting alphabetical search row before its
animation completed. The presentation now makes exiting rows inert, and the test
waits for the actual filtered RELIANCE link. **`browser-v6` completed all 13 grouped
checks.** Failed-run logs/databases have not been erased or called successes.

## Final responsive results

| Requested viewport | Document width (CSS px) | Page overflow |
| --- | --- | --- |
| 360 | 348 | None |
| 390 | 378 | None |
| 768 | 756 | None |
| 1024 | 1012 | None |
| 1280 | 1268 | None |
| 1440 | 1428 | None |
| 1920 | 1908 | None |

The 12px difference is Firefox's reserved scrollbar gutter, not a viewport-size
substitution. Screenshots and `layout.json` are in `pass4-final/`. Wide ledger
tables intentionally scroll internally. Mobile order sheets scroll to their
controls; successful actual mobile submissions verify reachability.

## Real virtual-order acceptance

`browser-v6/acceptance.json` records 13 grouped checks and order evidence. Real
provider timestamps and changing RELIANCE prices were observed on 2026-10-23 in
an open continuous market session. All fills remained approximate **virtual LTP
fills**, never actual exchange executions.

| Step | Reference | Fee | Virtual cash after step |
| --- | --- | --- | --- |
| Initial authorized account | — | — | ₹10,00,000.00 |
| Desktop BUY5 RELIANCE | ₹1,173.00 | ₹5.87 | ₹9,94,129.13 |
| Desktop SELL2 RELIANCE | ₹1,173.00 | ₹2.35 | ₹9,96,472.78 |
| Mobile BUY1 RELIANCE | ₹1,172.90 | ₹1.18 | ₹9,95,298.70 |
| Mobile SELL1 RELIANCE | ₹1,172.90 | ₹1.18 | ₹9,96,470.42 |

Three shares remained. Every checked journal transaction balanced to zero,
cash stayed nonnegative and reservations returned to zero. Restart preserved
cash, positions and the complete ledger exactly. Disconnect followed by expiry
blocked order review. Existing Python tests independently retained fee,
realized-accounting, idempotency and cash/holdings rejection coverage.

Search/watchlist/chart controls and the four saved allocation previews were
exercised. Research previews created no orders. Native menu focus trapping,
Escape and focus restoration passed. A separate OS-reduced-motion Firefox
profile completed synthetic mobile BUY 1 / SELL 1; the authorized ledger was
unchanged. No direct mutation API was used to substitute for UI acceptance.

## Console, network and performance honesty

Functional run: zero unexpected console errors; five expected localhost
WebSocket errors during the deliberately stopped/restarted backend, classified
by timestamp. No upstream provider/signed-authorization browser requests.

Final visual run: one **font-request cancellation** (`status=2152398850`) for
Manrope latin-ext during hard-navigation screenshot collection. It is retained
in `console_errors.json`, not claimed absent. The files are local and fallback
fonts remain available; the completed `pass2b` run had no console errors. This
does not mean every run had an empty console. No other unexpected final visual
error was observed. Production build's nonfatal Motion `use client` bundler
warnings are likewise retained in its log.

The 3-second rAF sample and bundle measurements are detailed in the implementation
report. No exhaustive long-task, production fps, assistive-technology or real
touch-device validation is claimed. No financial historical experiment was run.
