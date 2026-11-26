# B2 — NSE QuantLab architecture and local startup

Status: working synthetic paper-trading/research application; authentic provider connectivity and authorized-quote settlement remain gated. Existing B0/B0.1 accounting and research archives were extended, not replaced by a disconnected application.

## Architecture

```text
Existing React/Vite entry → QuantTerminal + TradingChart + useMarketStream
    /api/v1: preserved B0 interfaces
    /api/v2: watchlist, stream, reviewed orders, research and strategy status
        ├─ SQLite Engine: same integer-paise cash/positions/journal
        ├─ SyntheticStream: seeded paths, persistent anchor, bounded history
        ├─ UpstoxV3: read-only LTPC Protobuf adapter, credentials/rights gate
        └─ hash-bound archived research adapters: no fitting/optimization

Existing C++ exchange: unchanged, separate tested process boundary
```

`b2_market.py`, `b2_provider.py`, `b2_research.py` and `b2_api.py` extend the existing FastAPI application. `QuantTerminal.tsx`, `TradingChart.tsx`, `marketState.ts` and `useMarketStream.ts` run through the existing frontend package and entry. The prior component remains in the entry source as a non-mounted legacy implementation; no second server/application was created. The Sites skill was followed in local-only mode; no registration, upload or public deployment occurred.

### Accounting and quote safety

The existing ledger remains transactional SQLite with integer paise, upward-rounded fees, long-only holdings, idempotency and auditable reserve/release events. B2 reviewed orders add `accepted_price_paise`, which is checked against the server-issued quote and latest quote of that source **inside the write transaction**. Price movement or expiry returns `REQUOTE_REQUIRED` before any mutation; the UI requires an updated review/approval. Exact retries resolve prior idempotent fills before rechecking expiry. No client price becomes an execution-price override.

The synthetic stream uses independent symbol/sequence seeds, bounded stochastic increments and positive price bounds. A persistent synthetic anchor avoids a rebase when upgrading an existing demo position. All order-referenced quotes are retained; only the latest 256 unreferenced stream points per symbol remain. Original B0/manual quote records are not pruned. Active quote maps are bounded to the 40-name universe, with at most eight local stream clients and one upstream adapter task per application process. Use one backend worker.

One frontend WebSocket updates the unified quote map and account view. It closes while hidden, reconnects with bounded backoff, and rejects wrong-source, malformed and out-of-order frames. Journal revisions prevent late frames from restoring pre-fill cash. Expired/missing marks withhold valuation and P&L rather than invent accuracy. These diagnostic stream timestamps are not historical publication evidence.

Synthetic, authorized and historical modes never share displayed prices or performance histories. Authorized ledger/UI stores are distinct database files; switching mode does not relabel the original synthetic account. Authorized paper settlement is intentionally unavailable in this release pending current calendar, rights and fill validation. Historical mode cannot trade.

## Working Arch Linux commands

Use the existing virtual environment. Do not recreate it or upgrade unrelated research packages. Tested with the existing Python 3.14 environment, Node 26 and npm 12.

```bash
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
.venv/bin/python -m pip install -r paper_trading/requirements.txt
.venv/bin/python -m pip check
npm --prefix paper_trading/frontend ci
```

**Restart an already-running B0/B0.1 backend** before using B2, otherwise `/api/v2` will not exist. Stop your development servers with Ctrl-C, then run in separate terminals:

```bash
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
.venv/bin/python -m uvicorn paper_trading.api:create_app --factory --host 127.0.0.1 --port 8000 --workers 1 --no-proxy-headers
```

```bash
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
npm --prefix paper_trading/frontend run dev
```

Open `http://127.0.0.1:5173/` or directly `/stocks/RELIANCE`. Backend docs: `http://127.0.0.1:8000/docs`. Health: `/api/v1/health`; B2 source status: `/api/v2/status`. Vite proxies HTTP and WebSocket `/api` requests. CORS and WebSocket origin checks are restricted to the explicit local development origins, including the isolated test frontend on port 5174.

Tests/build:

```bash
.venv/bin/python -m pytest -q
npm --prefix paper_trading/frontend test
npm --prefix paper_trading/frontend run build
cmake --build hft_engine/build-release -j2
ctest --test-dir hft_engine/build-release --output-on-failure
```

The preserved account is `paper_trading/runtime/b0.sqlite3`; auxiliary UI/provider files use distinct suffixes. Settings → Reset synthetic demo account requires confirmation and preserves prior audit epochs. Do not delete the database to reset it. Browser tests used isolated port 8010/5174 accounts, never the default account. Owned test services were stopped at teardown; pre-existing user services were not terminated.

No Git repository exists in this checkout, so preservation relies on SHA-256 inventories rather than a Git diff or commit claim. Evidence is under `outputs/b2/v1/`; the final receipt records authorized application edits and unchanged research hashes.
