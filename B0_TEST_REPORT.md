# B0 — final verification results

Final resumed evidence: `outputs/b0/v2/`. All commands below actually executed. Original interruption artifacts remain in `outputs/b0/v1/`.

| Verification | Actual result |
| --- | --- |
| Complete Python suite | **511 passed, 0 failed, 31 warnings**, 37.13 seconds; includes 44 B0 cases and the prior 467 |
| C++ Release build | Success, exit 0; existing build up to date |
| Existing C++ CTest targets | **5/5 passed**, 0 failed |
| TypeScript + Vite production build | Success, exit 0 (`tsc --noEmit && vite build`) |
| Python dependency consistency | `pip check`: no broken requirements |
| Separate C++ integration boundary | Existing synthetic demo ran successfully, isolated journal SHA-256 recorded; not used for B0 fills |
| HTTP/API acceptance | All 9 grouped checks passed, including real process restart and actual 31-second quote expiry |
| Firefox rendering/navigation smoke | Passed, Firefox 156.0.1 headless; desktop 1500×1050 and mobile 390×844 |
| Pre-B0 protected file hashes | **1,260/1,260 unchanged**, zero missing or modified |

The C++ targets were `hft_tests`, `phase_a1_adversarial_regressions`, `nse_a2_tests`, `nse_a3_1_tests`, and `nse_a3_2_tests`.

## Acceptance accounting (synthetic demonstration only)

An isolated account at `paper_trading/runtime/acceptance-v2/account.sqlite3` began with 100,000,000 paise (₹10,00,000) and 10-basis-point demo fees. The default `b0.sqlite3` account was not initialized, traded or reset by verification.

1. Generated eligible RELIANCE synthetic quote at 361,609 paise (₹3,616.09). Bought 10 shares: fee 3,617 paise, resulting cash 96,380,293 paise, quantity 10.
2. Repeated the identical idempotency key and payload: identical order ID/result, still one order and one fill, no extra cash movement.
3. Generated another synthetic quote at 361,614 paise. Sold 4 shares: fee 1,447 paise, gross realized gain 20 paise, resulting cash 97,825,302 paise, remaining quantity 6, inventory cost 2,169,654 paise.
4. With that fresh mark, unrealized demo gain was 30 paise. Realized gains minus **all** buy/sell fees were −5,044 paise; total synthetic demo P&L was −5,014 paise. These are accounting examples, not a strategy result.
5. Terminated and restarted the isolated Uvicorn process using the same database. Cash, epoch, position quantities/cost, orders, reservation events and journal survived unchanged.
6. Rejected an overspending order including fees. Waited 31 real seconds and rejected the stale quote. Neither rejection changed cash/holdings.
7. Confirmed every transaction's signed journal amounts sum to zero; journal CASH and INVENTORY agree with account cash and position cost; no residual cash reservation or negative available cash.
8. Read archived forecasts, covariance and historical bars with source hashes. Allocation preview returned stored minimum-variance weights and did not create an order.

Full details and timestamps: `acceptance.json`, `acceptance_server.log`, and per-command logs/JSONs in `outputs/b0/v2/`.

## Adversarial coverage

B0 tests cover closed request schemas, invalid/fractional/boolean quantities, unsafe symbols/paths, unexpected account/price fields, insufficient fee-inclusive cash, unsupported shorts/oversells, future/stale or wrong-identity quotes, wrong source/series/quality, duplicate/conflicting keys, concurrent overspending, concurrent duplicate submissions, injected persistence failure and full rollback, safe reset epochs, marks expiring to unavailable, deterministic quote sequences, restart persistence, origin/host/write guards, research mutation rejection, unsupported allocation models/capabilities, changed/missing archive rejection, and 120 randomized multi-step accounting operations with invariants after every step. No existing test was removed or weakened.

## Browser verification scope

The original v1 Firefox screenshot captured a loading state only and is **not** evidence of loaded research. The resumed Firefox BiDi smoke check waited for the real archived RELIANCE close dated 2023-12-29, the 40-name universe, all three saved forecasting models, the successful allocation vector and caution labels. It navigated Overview, Research Lab, Portfolio Optimizer, Order Terminal and Activity; no horizontal page overflow was detected at the two tested widths. It captured `dashboard_loaded.png` and `dashboard_mobile.png` under v2.

Synthetic/demo and no-live-feed labels rendered visibly. No broker or live source is enabled. No account mutation was performed by the browser smoke check. **Browser form entry, buy/sell clicks, accessibility conformance and broad cross-browser behavior were not verified.** Order acceptance was instead verified over real HTTP, plus API/unit tests. `verification_receipt.json` records the earlier API-only stage as browser-unverified; the subsequent `browser_receipt.json` records the distinct completed render/navigation checks.

## Preservation and warnings

The pre-B0 manifest SHA-256 is `cbc45a90b6c1259df1a8578f3d894e432b5931753278401d7df70663210ad9fa`. All 1,260 entries match, including earlier HMM/MVO research, price-recovery/certification manifests, results and C++ source. Inventory scope excludes dependencies, caches and build/runtime outputs; explicitly inventoried `.gitignore` files are also protected. No Git metadata exists, so no Git diff/commit claim is made.

Warnings: 30 existing hmmlearn/NumPy shape-deprecation warnings from regression fixtures and one Starlette/httpx TestClient deprecation. The separate Firefox harness emitted a websockets context-manager deprecation warning but completed successfully. No dependency upgrades were made to suppress warnings; `pip check` passed. Existing regression fixtures ran as requested; no new historical research fit, backtest or strategy optimization was performed.
