# B2.5 — Midnight Glass implementation

2026-10-23 · Local-only frontend redesign of the existing React/TypeScript +
FastAPI B3 application. Not a new backend, research experiment or trading phase.

## Implemented

- Reusable `src/ui/` primitives, shell, controlled order components,
  market/portfolio views and read-only research visualizations.
- Original QuantLab mark/SVG icons; self-hosted Manrope; separately designed
  dark/light palettes; static frosted navigation, opaque financial details.
- Overview, Markets, Watchlist, individual equities, Portfolio, Orders,
  Quant Lab, Strategy Lab and Settings. Real source, session and freshness labels
  remain visible. Missing five-pilot-external quotes remain unavailable.
- Large exact prices, observed-session area chart, historical daily OHLC/volume
  controls, watchlist actions, explicit quote/fee/cash/holdings order estimates.
- Phone-specific bottom navigation, secondary menu, reachable trading dock,
  scrollable opaque order sheet and explicit confirmation. Desktop uses a
  collapsible rail and sticky ticket; tables scroll inside their own containers.
- Exact saved HMM probabilities/entropy, covariance diagnostics, forecasts,
  Markowitz weights/cash/solver diagnostics and sensitivity warnings. Historical
  HMM remains unpromoted; forward signal remains ABSTAIN. No live HMM invented.
- Active navigation/tab motion, page/section entrance, watchlist fades,
  confirmation/sheet transitions, skeletons, press feedback and dismissible
  success/error feedback. Successful notices expire after 5.5 seconds; errors
  persist until dismissed. Stored ledger entries remain available.

`QuantTerminal.tsx` retains the existing callbacks, one normalized stream hook,
integer-paise API contract and confirmation/requote/idempotent retry behavior.
The chart is lazy-loaded/memoized with stable arrays and identity, rather than
reconstructed by the one-second display clock. A race that could erase an early
genuine provider point when historical requests finished was removed. Connection
copy now follows the browser stream's disconnected state, not only a cached
upstream status. Departing search rows become inert during exit animation.

No B3 backend file, provider authorization, account engine, migration, risk
gate, research adapter or previous test was edited. Old frontend CSS is retained
on disk; `midnight.css` supplies the new active presentation. The checkout is not
a Git repository; before/after filesystem hashes are the change evidence.

## Validation actually executed

| Check | Result |
| --- | --- |
| Python complete suite | 600 passed; 1 known pre-existing `.gitignore` preservation failure; 31 warnings |
| Frontend tests | 55 passed, 0 failed: original 44 plus 11 real TSX presentation tests |
| TypeScript + Vite production build | Passed; Motion/Rolldown `use client` directive warnings retained in log |
| C++ Release CTest | All 5 targets passed; cache confirms `CMAKE_BUILD_TYPE=Release` |
| Firefox functional acceptance | 13 grouped checks passed in `browser-v6/acceptance.json` |
| Final visual pass | 24 screenshots; all seven requested widths without horizontal page overflow |
| Original protected inventory | 1,259/1,260 unchanged; only the already-known `.gitignore` difference |

Evidence: `outputs/b2_5/v1/{python_regression.log,frontend_tests.log,
frontend_build.log,cpp_release.log,integrity.json}`. The Python failure is not
waived or represented as a green full-suite result.

## Performance observations

Before: combined application/chart JS 439,700 bytes, gzip 136,230. After:
entry JS approximately 442.83 kB / gzip 139.63 kB plus lazy chart 173.21 kB / gzip 56.45 kB;
CSS 53.34 kB / gzip 13.46 kB. The total increases with Motion and reusable presentation;
the chart is deferred for non-chart routes. Five emitted font subsets total
about 72 kB; browser downloads depend on glyph coverage. No paid asset/CDN needed.

Firefox measured 182 requestAnimationFrame intervals over about 3 seconds while
real quotes were active: median 16.44 ms, p95 17.30 ms, max 17.38 ms. The chart canvas
identity survived price/clock updates. This short headless/dev sample is not a
60fps guarantee or a production hardware benchmark. Firefox did not expose the
Long Tasks observer, so no unsupported long-task measurements are claimed.
HMM's saved probability visualization is memoized; blur/shadow/layout dimensions
are not continuously animated. No animation creates intermediate market prices.

## Startup and reproduction

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
.venv/bin/python -m pip install -r paper_trading/requirements.txt
npm --prefix paper_trading/frontend ci --ignore-scripts
.venv/bin/python -m uvicorn paper_trading.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Second terminal:

```bash
npm --prefix paper_trading/frontend run dev
```

Defaults remain `http://127.0.0.1:5173` and backend 8000; do not start duplicates
if already running. Existing private backend configuration is loaded by the
application, never pasted into the frontend/commands. Use one backend worker.
This phase actually verified **frontend 5174 → proxy/backend 8010** in isolated
test databases, rather than asserting the default account was tested.

To reproduce isolated functional QA, leave 8010 and 9232 free, start a separate
Vite instance, then run the browser test in another terminal:

```bash
B2_API_TARGET=http://127.0.0.1:8010 npm --prefix paper_trading/frontend run dev -- --port 5174
.venv/bin/python -m paper_trading.verify_b2_5_browser browser-new-unique-name
```

Requires installed Firefox and legitimate configured/eligible five-equity data
during an open continuous session. No fallback/fabrication occurs if unavailable.
The runner creates a new database, owns/restarts its own backend and stops it.
It never resets the user's account. For manual synthetic reset use the existing
Settings confirmation; do not delete SQLite files or reset authorized accounts.

```bash
.venv/bin/python -m pytest -q
npm --prefix paper_trading/frontend test
npm --prefix paper_trading/frontend run build
ctest --test-dir hft_engine/build-release --output-on-failure
.venv/bin/python -m paper_trading.verify_b2_5_integrity
```

Known limitations: same `.gitignore` strict failure; provider entitlements,
mapping expiry and session availability remain existing B3 constraints; LTP
virtual fills do not model exchange liquidity. No formal AA certification,
screen-reader/hardware-touch/Safari/Chromium audit or production fps guarantee.
Full-page QA hard navigations can cancel a font request; see visual QA report.
Stock sub-tabs/timeframe state is local rather than deep-linked. No B4 work.
