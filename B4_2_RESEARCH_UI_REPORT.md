# RAMA-X — read-only Midnight Glass integration

Strategy Lab now includes a lazy-loaded RAMA-X evidence section: hypothesis/null/prior art, Holm-paired comparisons, forecast table with sorting/intervals, historical p/hazard/entropy chart plus exact accessible values, training intervals, residual expert means, numerical allocations/turnover/solver status and inactive forward disposition. Unknown financial metrics remain explicitly unavailable; no fake confidence/P&L, no live-state claim, no order conversion.

Existing Midnight Glass tokens, typography, navigation, trading tickets and layouts retained. Skills used: **frontend-design** for content-first hierarchy within the established design; **ui-ux-pro-max** for labeled comparison data, exact-table alternative, responsive containment and truthful empty/error states. No new animation or dependency migration. A targeted chart-data search supported comparison/table semantics, not a redesign. Lazy loading and loading/error/retry messaging avoid unexplained blank panels.

New API composition `paper_trading/rama_x_api.py` wraps the original application, adding only GET `/api/v1/research/rama-x`. It verifies evidence/underlying hashes and whitelists evidence filenames. No raw provider response, credentials or arbitrary file access is exposed. The original B3/API/account engine code is not edited. If started with the old factory instead, the UI explains the unavailable evidence route rather than pretending the study is loaded.

## Actual Firefox checks

Headless Firefox with trusted pointer/keyboard input, not direct-HTTP trade submission. Isolated backend8010, Vite5174, fresh synthetic test ledgers. [Final acceptance](outputs/b4_2/v2/browser-v2/acceptance.json): research renders actual720 decisions, sorting works, no account/order mutation from research reads, no body overflow at390/768/1440, light and dark verified. First captures exposed heading under fixed chrome and had not explicitly established dark mode; scoped scroll-margin and explicit theme setup corrected these. Final screenshots were visually inspected: [dark](outputs/b4_2/v2/browser-v2/research_dark.png), [mobile](outputs/b4_2/v2/browser-v2/research_390.png), [light](outputs/b4_2/v2/browser-v2/research_light.png). Mobile dense tables intentionally scroll inside their region; no formal accessibility-conformance claim.

Browser regression: desktop WIPRO synthetic BUY5/SELL2; mobile SELL1; correct fees/cash, balanced journal, two remaining shares, authorized account remains uninitialized. Backend disconnect beyond30s blocks review. These synthetic test orders are **not** research market evidence. No genuine intraday order claim is made after market close; provider behavior remains covered by existing tests and unchanged source. Temporary browser/backend stopped; Vite stopped at handoff. Full browser Console conformance was not asserted; events and expected intentional-disconnection errors are retained.

## Startup

From project root:

```bash
.venv/bin/python -m uvicorn paper_trading.rama_x_api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
npm --prefix paper_trading/frontend run dev
```

Open `http://127.0.0.1:5173/strategy`; API `http://127.0.0.1:8000/api/v1/research/rama-x`. These are standard startup ports; **actual acceptance used8010/5174**, with a newly isolated basename and disabled upstream credentials. No default account was reset. Keep one backend worker and normal private configuration controls; no extra token is needed in the browser.

