# B0 — implementation and startup

The existing React/TypeScript, FastAPI and SQLite implementation survived the interruption. Resume work added reproducible verification scripts and final reports; no application logic, prior tests, research sources or archived outputs required modification. No B1 work was started.

## Delivered vertical slice

The dashboard lists 40 NSE research equities, charts stored historical bars, displays saved mean/shrinkage/reversal forecasts, uncertainty and covariance diagnostics, and previews saved equal-weight/minimum-variance/experimental regularized-MVO weights. It supports virtual INR account initialization, manual synthetic buy/sell confirmation, holdings, synthetic-only P&L, order history, transaction journal and safe epoch reset. High allocation sensitivity, missing independent certification and the unpromoted HMM remain visible. Allocations cannot execute or generate orders automatically.

Only archived, hash-checked outputs are read; no rendering-triggered HMM fitting, return-model fitting or optimization occurs. C++ remains unchanged and verified through its existing targets plus an isolated synthetic-demo process, not misrepresented as the B0 quote-fill engine.

## Exact startup commands (existing Arch Linux checkout)

Use the existing research virtual environment; do not recreate it or upgrade unrelated dependencies. Python, Node.js/npm and the C++ tools are already available. If system tools are missing on another Arch installation, install them using its normal package-management workflow first. Tested here: Python 3.14 environment, Node v26.10.0, npm 12.1.0; exact frontend dependency resolution is in `package-lock.json`.

From the project root, install only B0's backend dependencies:

```bash
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
.venv/bin/python -m pip install -r paper_trading/requirements.txt
.venv/bin/python -m pip check
npm --prefix paper_trading/frontend ci
```

Terminal 1 — backend:

```bash
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
.venv/bin/python -m uvicorn paper_trading.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Terminal 2 — React development server:

```bash
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
npm --prefix paper_trading/frontend run dev
```

Open `http://127.0.0.1:5173/`. Verified backend URLs are `http://127.0.0.1:8000/api/v1/health` and `http://127.0.0.1:8000/docs`. Vite proxies `/api` to port 8000. Port 8001 was used only by isolated acceptance processes. Stop servers with Ctrl-C; all bind only to loopback. Verification servers are stopped at final teardown, so run the commands above to use the terminal.

Initialize virtual cash on Overview. Open Order Terminal, select an instrument, generate a synthetic quote, enter whole shares, acknowledge the synthetic-fill assumption and confirm. Generate another quote before a partial sell. Quotes expire after 30 seconds. For an uncertain HTTP order response, use the same idempotency key; do not create a second instruction merely to retry.

## Tests and build

```bash
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
.venv/bin/python -m pytest -q
cmake --build hft_engine/build-release -j2
ctest --test-dir hft_engine/build-release --output-on-failure
npm --prefix paper_trading/frontend run build
.venv/bin/python -m paper_trading.engine_boundary
```

The existing CMake Release build directory was reused. If it is absent, configure it first with `cmake -S hft_engine -B hft_engine/build-release -DCMAKE_BUILD_TYPE=Release`.

For a reproducible isolated HTTP/process-restart acceptance run, keep ports 8000/5173 running, leave port 8001 free, and use a **new** output directory (never overwrite evidence):

```bash
.venv/bin/python -m paper_trading.verify_b0 outputs/b0/v3
```

This creates a separate test account DB under `paper_trading/runtime/acceptance-v3/`, waits 31 seconds for actual quote expiry, restarts its own backend, and runs the full suite/build/checks. To repeat Firefox smoke verification, leave port 9222 free; it requires installed Firefox and the existing `websockets` package:

```bash
.venv/bin/python -m paper_trading.verify_browser outputs/b0/v3
```

The browser script is a read-only dashboard smoke check expecting an uninitialized default account. If your default account is already initialized, use the HTTP acceptance runner and perform manual browser checks rather than resetting your account just to satisfy that smoke fixture. Evidence filenames are exclusive; choose another fresh version for another run.

## Safe demo reset

Preferred: Activity → Reset demo account → confirm. Old audit history remains; do not delete or overwrite the SQLite file. The following CLI alternative obtains the current epoch and requires a typed confirmation:

```bash
.venv/bin/python - <<'PY'
import httpx
base = 'http://127.0.0.1:8000/api/v1'
with httpx.Client(timeout=20) as client:
    response = client.get(base + '/account')
    response.raise_for_status()
    account = response.json()
    if not account['initialized']:
        raise SystemExit('No account exists; initialize it from the dashboard.')
    if input('Type RESET_SYNTHETIC_ACCOUNT to reset virtual cash/holdings: ') != 'RESET_SYNTHETIC_ACCOUNT':
        raise SystemExit('Cancelled; no changes made.')
    response = client.post(base + '/account/reset',
        headers={'X-B0-Local': '1'},
        json={'epoch': account['epoch'], 'confirmation': 'RESET_SYNTHETIC_ACCOUNT'})
    response.raise_for_status()
    print(response.json())
PY
```

## Known limits

Single-machine single-account use only; no authentication or production hosting. Immediate full synthetic fills model neither liquidity, spreads, slippage, queues, taxes nor exchange clearing. There are no pending limit orders or cancel/replace operations in this B0 UI. Fees are a configurable demonstration schedule, not NSE's complete charge schedule. Positions use historical-reference identifiers, not verified current listings. Account marks become unavailable when synthetic quotes expire. Journal/activity APIs return the latest 500 rows; complete audit history remains in SQLite. No browser-click order-submission test was performed: buy/sell acceptance used actual HTTP APIs and real backend-process restart. Firefox checked rendering, navigation and responsive containment only.

Research publication vintage, corporate-action completeness and return certification remain unresolved. HMM regime visualization remains withheld. Do not interpret virtual P&L or target weights as executable historical performance or investable recommendations.
