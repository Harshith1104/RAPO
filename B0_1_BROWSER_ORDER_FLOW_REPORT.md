# B0.1 — browser WIPRO buy/sell flow: verified and corrected

Decision: **PASS — synthetic browser order flow verified; STOP after B0.1.**

## Reproduction and cause

Firefox reproduced the reported initial state: WIPRO selected, no server-issued quote, unchecked acknowledgment, three ₹0.00 amounts and disabled confirmation. The original application could buy and partially sell WIPRO when a fresh quote was generated and the acknowledgment was checked. There was no reproduced WIPRO-specific backend, CORS or API-routing defect. The observed defect was inadequate frontend guidance and misleading zero-price presentation when price data was absent.

Original successful browser evidence is retained in `outputs/b0_1/v1/original_retry2/`. The first original attempt stopped because the browser automation opened Firefox's native select popup incorrectly; it submitted no order. The harness was corrected to use native keyboard selection on the focused instrument selector. That failed harness attempt is retained, not described as an application failure.

## Focused corrections

- Absent quote/quantity now shows awaiting/unavailable amounts, not a fictitious zero-price trade.
- The order terminal explicitly explains missing account, missing quote, missing acknowledgment, invalid whole-share quantity, wrong instrument/source, expired/invalid quote timing, insufficient fee-inclusive cash, insufficient holdings, and in-progress requests.
- Confirmation becomes enabled only when the normal requirements are met. Submit handler also checks eligibility rather than relying solely on a disabled button.
- Freshness covers both market and receive timestamps; source must remain DEMO_SYNTHETIC. The server's original freshness, identity, cash, holdings and fee checks are unchanged and authoritative.
- New quote requests clear the previous quote and acknowledgment; changing quantity or side also requires acknowledgment again. No quote generation or trade is automatic.
- Uncertain-response retries retain the frozen idempotent instruction and never refresh/reprice it. An old quote may be retried only through that original request, allowing server idempotency to resolve an already committed fill without duplicating it.

Application edits are limited to `paper_trading/frontend/src/main.tsx`, the npm test script, and the new pure `orderFlow.ts` helper. No backend, research library, data, model, C++ engine or capability gate was changed. The Sites skill was used in local-only mode for browser verification; nothing was published.

## Actual browser acceptance

Firefox 156.0.1 used trusted pointer/key input actions on the rendered React controls. Account initialization, quote generation, BUY and SELL were initiated through UI handlers, **not direct HTTP test mutations**. Independent HTTP GETs checked persisted state. The default account was not modified: the backend used the dedicated `paper_trading/runtime/b0_1-browser.sqlite3` test database.

The final successful run (`outputs/b0_1/v1/fixed_verified/`) verified:

1. Native keyboard selection of WIPRO and entry of three whole shares. Before quote generation, confirmation disabled, acknowledgment unchecked, awaiting messages visible.
2. Clicking Generate fresh synthetic quote produced HTTP 200 from `/api/v1/quotes/WIPRO`. Price ₹1,081.62 gave notional ₹3,244.86, fee ₹3.25 and cash required ₹3,248.11.
3. Confirmation remained disabled until acknowledgment was checked, then enabled.
4. Clicking Confirm virtual buy submitted `/api/v1/orders`, returned a FILLED BUY for three shares and showed the success notice. Cash moved from 99,566,594 to 99,241,783 paise; displayed/persisted holdings increased from four to seven shares.
5. Clicking SELL, entering one share, generating a fresh quote and acknowledging enabled Confirm virtual sell. The browser submitted a FILLED SELL at ₹1,081.67 with ₹1.09 fee. Cash became 99,349,841 paise; holdings became six shares. This dedicated test account contained earlier reproduction fills, so these are incremental changes, not a claim of a newly funded account for each attempt.
6. Every journal transaction summed to zero, journal cash equaled account cash, and total synthetic P&L reconciled to net-realized-all-fees plus unrealized P&L. Holdings updates were checked both in the DOM and through persisted account data.
7. Waiting for actual 30-second quote expiry disabled confirmation and displayed an expiry explanation without creating an order. No freshness bypass was used.
8. A one-million-share buy displayed insufficient-cash guidance and remained disabled without creating an order.
9. Activity visibly displayed the WIPRO BUY, SELL and inventory journal entries.

Final browser capture found **zero JavaScript console errors, zero API network failures and zero non-API network failures**; captured API responses were successful. An earlier fixed-code attempt completed BUY/SELL/expiry but its overly broad network assertion flagged a Firefox-canceled optional favicon request (`NS_BINDING_ABORTED`). The final harness records such non-API cancellations separately while continuing to fail on API/CORS or JavaScript errors; it does not hide them. That attempt remains in `outputs/b0_1/v1/fixed/`.

Screenshots and exact network/log events are in the final successful directory: `before_quote.png`, `buy_ready.png`, `buy_filled.png`, `sell_filled.png`, `quote_expired.png`, `activity_ledger.png`, `browser_receipt.json`, and `browser_events.json`.

## Regression results actually executed

| Check | Result |
| --- | --- |
| B0 backend suite | 44 passed, 0 failed |
| Complete Python suite | 511 passed, 0 failed; 31 existing dependency-deprecation warnings |
| New frontend state tests | 21 passed, 0 failed |
| TypeScript/production build | Passed |
| C++ Release build and five CTest targets | Passed; no engine source changes |
| Original pre-B0 protected research files | 1,260/1,260 SHA-256 identical |
| Broader pre-B0.1 inventory | 1,308/1,312 unchanged; two authorized frontend edits and two expected regenerated Vite build outputs; zero unexpected changes |

The initial broad inventory comparison correctly surfaced replacement of the old generated JavaScript bundle and rebuilt `dist/index.html`. These are compiled frontend products, not historical research artifacts. `regression_receipt.json` explicitly distinguishes those rebuilds from the two authorized source edits and retains the unmodified original baseline. All existing reports, archived outputs, certification manifests, backend/C++ source and default account database remain hash-identical. Existing B0 reports and completion receipt are retained as the prior version, not rewritten to claim their application-code hashes still describe B0.1.

Frontend tests cover no-quote presentation, acknowledgment, account setup, cash including fee rounding, invalid quantities, wrong identity/source, future/stale/invalid timestamps, naked-short prevention, busy state and idempotent retries. No existing test was weakened or removed.

## How to use and reproduce

Normal application startup remains unchanged, in separate terminals from the project root:

```bash
.venv/bin/python -m uvicorn paper_trading.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

```bash
npm --prefix paper_trading/frontend run dev
```

Open `http://127.0.0.1:5173/`. Initialize an account if necessary. Order Terminal → WIPRO → whole-share quantity → Generate fresh synthetic quote → review nonzero amounts → tick acknowledgment → Confirm virtual buy. For SELL, select SELL, enter a quantity within holdings, generate a fresh quote, acknowledge again and confirm. Regenerate expired quotes; never bypass freshness or funds checks. No orders are placed automatically.

Run tests with `.venv/bin/python -m pytest -q`, `npm --prefix paper_trading/frontend test`, `npm --prefix paper_trading/frontend run build`, and `ctest --test-dir hft_engine/build-release --output-on-failure`.

The automated browser runner is intentionally for an isolated backend database, not a user's account. Start the following instead of the normal backend, keep Vite running, leave port 9222 free, and choose a fresh output directory:

```bash
.venv/bin/python -c "from paper_trading.api import create_app; import uvicorn; uvicorn.run(create_app('paper_trading/runtime/b0_1-browser-reproduction.sqlite3'), host='127.0.0.1', port=8000, proxy_headers=False)"
.venv/bin/python -m paper_trading.verify_order_browser outputs/b0_1/reproduction_v2 fixed
```

Run the browser command in another terminal while that isolated backend is running. It creates a test account through the UI if needed and submits synthetic orders only. Verification services were stopped at final teardown; restart the normal backend to use your preserved default account, not the test DB.

Remaining limits: all fills and resulting P&L are synthetic demonstrations; no broker/live feed, no realistic liquidity model, no research certification upgrade. Browser acceptance covered this Firefox desktop order flow, not every browser/device or network-disconnection scenario. **STOP after B0.1.**
