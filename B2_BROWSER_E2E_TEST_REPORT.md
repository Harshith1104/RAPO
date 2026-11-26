# B2 — actual browser and full regression evidence

Final evidence: `outputs/b2/v1/browser_verified/`, `regression_final/`, `theme_verified/`. All results below were actually executed. Earlier diagnostic attempts remain versioned rather than overwritten.

## First mandatory gate, before redesign

`stage0/receipt.json` records Firefox buying five RELIANCE shares through the existing screen's improved automatic-quote/review flow, selling two, verifying three remaining shares, fee-inclusive cash and a balanced persistent journal. Only after this passed did the visual redesign start.

## Redesigned browser acceptance

Firefox 156.0.1 used trusted pointer/key events against isolated frontend `http://127.0.0.1:5174/` and backend port 8010. Account/quote/order writes came through rendered UI handlers, not direct HTTP test mutations. Independent HTTP GETs verified persistence and invariants. No user's default account was reset or traded.

All ten grouped checks passed:

1. Search RELIANCE, open `/stocks/RELIANCE`, render the chart and persist a watchlist entry.
2. Observe multiple automatically changing server prices without per-tick buttons: ₹2,801.29, ₹2,801.27, ₹2,801.22 in the final observation sequence. Every value was synthetic, visibly labeled and unrelated to an NSE live quote.
3. Deliberately wait during order review for a changed price; require an explicit updated quote and renewed approval.
4. Browser BUY five shares at 280,656 paise, fee 1,404 paise. From 100,000,000 initial paise, cash became 98,595,316 paise and holdings became five shares.
5. Browser SELL two at 280,656 paise, fee 562 paise. Cash became 99,156,066 paise and holdings became three shares. No execution-price substitution occurred.
6. Render both historical HMM models and allocation comparisons, including unpromoted shrinkage MVO; confirm the preview created no orders.
7. Terminate/restart the actual isolated backend process; cash, holdings, orders, watchlist and ledger persist, and the stream reconnects.
8. At a 390×844 mobile viewport, execute another browser BUY one / SELL one, ending with three shares. Final cash after those additional demo fees was 99,155,504 paise. The journal balances, nonnegative cash and zero outstanding reservation were verified; demo P&L reconciled.
9. Exercise historical candles/timeframes and all stock quant/data-quality tabs without interpolated intraday data.
10. Select the unconfigured authorized mode; no synthetic quote or balance fallback appears and order review remains disabled.

Additional browser checks loaded multiple fresh mobile chart points, fixed confirmation-button overlap, and verified dark-theme persistence after reload. No screenshot of an empty loading state is used as the final loaded-mobile evidence.

## Console/network scope and repaired integration defects

Final main acceptance had no application JavaScript errors. One Firefox connection error occurred during the deliberately terminated backend's bounded restart window; it was recorded as an expected WebSocket transport interruption and followed by verified reconnect. Unexpected JavaScript errors remain fatal in the harness. Earlier broad assertions initially treated that expected transport event as a failure; their logs remain available.

Browser testing also exposed an uninitialized B2 account response lacking default `positions`; the response is now normalized and covered by a regression. Fresh quotes were briefly compared to the previous render's timer value; render-time freshness removes that false-future/stale flash without changing the server lifetime. One unsupported terminal HMM clock row per model is excluded/count-reported rather than assigned an invented next date. A mobile presentation adjustment put the Review button back in document flow. Follow-up browser/theme checks recorded zero console errors.

## Executed regressions

| Check | Actual result |
| --- | --- |
| Full Python suite | **555 passed**, 0 failed, 31 warnings; 26.72 seconds in final run |
| Existing tests | All previous 511 retained, including 44 B0 cases |
| New B2 Python cases | 44 passed, including mocked provider integration |
| Frontend tests | **32 passed**, including all 21 prior cases |
| TypeScript + Vite production build | Passed; rebuilt again after the mobile presentation-only adjustment |
| C++ Release build | Passed, unchanged source |
| Five CTest targets | **5/5 passed** |
| Python dependencies | `pip check`: no broken requirements |
| Original protected research inventory | **1,260/1,260 unchanged** |

The existing five targets are `hft_tests`, `phase_a1_adversarial_regressions`, `nse_a2_tests`, `nse_a3_1_tests`, `nse_a3_2_tests`. Warnings are the existing 30 hmmlearn/NumPy deprecations plus Starlette/httpx TestClient deprecation, not hidden test failures.

New tests cover deterministic independent streams, continuation/restart, positive bounded prices, bounded quote history with retained fill references, accepted-price atomicity, idempotent retries after price changes, freshness, WebSocket origin/subscription checks, watchlists, source/account isolation, unconfigured access, HMM probability/date/refit semantics, allocation caps/no execution, protobuf/precision/mapping, duplicates/out-of-order data, gaps, market states, mock reconnect/auth expiry and secret-free status. Frontend tests additionally check stale marks, mode isolation and account-revision reconciliation. The original tests were not weakened.

## Reproduction and limitations

Standard setup/startup is in `B2_ARCHITECTURE.md`. Browser helpers are `paper_trading/b2_browser.py` and `verify_b2.py`. The latter requires a fresh isolated database named `b2-product.sqlite3` under `paper_trading/runtime/`, a backend command line containing that path, frontend proxy to port 8010 on 5174, and the owned backend PID. It intentionally restarts only that isolated process. Existing nonempty test accounts are rejected rather than silently reset.

Genuine Upstox connectivity was **not** tested. Mock binary frames are not NSE evidence. Full accessibility conformance, all chart gestures, every browser/device and extensive soak/load behavior are not claimed. Existing user servers on 8000/5173 were not terminated; restart them before using the new API/UI.
