# B3 live market-data implementation — v1

Extended B2; did not replace its architecture or transaction engine. The Sites skill was used in local-only mode: existing checkout, local build and actual Firefox QA; no publication or hosting changes.

## Components

- `b3_config.py`: backend-only project-root `.env` loading through python-dotenv, no interpolation/environment mutation, secret-free settings representation, strict regular-file mode 0600, sanitized configuration failures. Custom-database/test factories do not load credentials unless explicitly opted in.
- `b3_connectivity.py`: bounded read-only authentication/socket probe; official five-equity mapping preparation; immutable content-addressed mapping records plus a current local pointer. Mapping expires after 24 hours and must be refreshed. No automatic forty-stock subscription.
- `upstox_v3/`: unmodified official `.proto`, SHA-256 `3e1c939dce2c83a3fef91405c5ca268dfa089aae973319f56685f12a5afcf612`, and generated Python bindings. The handwritten B2 wire projection was removed; its public `FeedResponse` import remains compatible.
- `b3_provider.py`: LTPC-only pilot, bounded queues/frames, TLS, validated Upstox-only redirects, heartbeat handling, new authorization per reconnect, subscription restoration, 1–30 second exponential backoff, 30-second rate-limit backoff and eight consecutive-failure limit. Authentication/permission failures stop. Library protocol/debug logs cannot render credentials or signed URLs.
- `b3_account.py`: distinct authorized SQLite ledger, immutable quote evidence for fills, common state/settlement lock, bounded 256 operational quote references per equity plus order-linked evidence. The original `engine.py` and migration are unchanged.
- Existing `/api/v2/stream`: one browser connection shared across the UI; source-separated latest snapshots approximately every three seconds. This display stream is not an exhaustive tick archive.

## Identity and quote integrity

Official NSE master archive SHA-256: `8333ad5c533726252fd0123eb49d2f4a354a8073b4100f15aba2598151587980`. [Versioned mapping](outputs/b3/v1/instrument_mapping.json) records acquisition time, source URL, symbol, ISIN, instrument key, segment, exchange, EQ classification, provider-native tick size and CAS eligibility. Tick size is retained in the master's original representation, not used as an assumed LTP execution increment.

Only the five pilot equities have current provider mapping. Other research-universe symbols remain unavailable in authorized mode. The legacy 2023 identity label remains explicitly historical; current mapping is separate.

Each quote distinguishes last-trade time, provider feed time and backend receipt time. Browser time is display-only. Prices convert through Decimal to integer paise. Previous-close changes come from provider fields. Missing bid/ask remain null; indicative prices are never ordinary trade references. No synthetic fallback occurs in authorized mode.

Session eligibility requires fresh authenticated provider status and an eligible actual trade. REST status is refreshed approximately every 15 seconds. Pre-open, CAS, closed, unknown, disconnected and stale references cannot fill. No weekday-only calendar inference is used. This is provider-based session eligibility, not independent NSE calendar certification.

## Retention and limits

Current-session charts use bounded in-memory observed-price buffers; no fabricated candles or historical interpolation. Provider history is not publicly redistributed. Optional `UPSTOX_AUDIT_RECORDING=1` **and** `UPSTOX_AUDIT_PERMISSION_CONFIRMED=1` enable a whitelisted local audit table capped at 2,000 rows and 24 hours, pruned on writes. Off by default. Operational ledger/fill evidence remains to support accounting and restart reconciliation. No separate long-term NAV time-series UI is implemented.

## Startup (Arch Linux, project root)

```bash
.venv/bin/python -m pip install -r paper_trading/requirements.txt
npm --prefix paper_trading/frontend ci
.venv/bin/python -m paper_trading.b3_connectivity --prepare
.venv/bin/python -m uvicorn paper_trading.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

In a second terminal:

```bash
npm --prefix paper_trading/frontend run dev
```

Default entry points remain backend `http://127.0.0.1:8000` and frontend `http://127.0.0.1:5173`. B3 actually tested isolated backend **8010** and frontend **5174**, using:

```bash
B2_API_TARGET=http://127.0.0.1:8010 npm --prefix paper_trading/frontend run dev -- --port 5174
.venv/bin/python -m paper_trading.verify_b3_browser UNIQUE-RUN-NAME
```

The browser runner owns and stops its isolated backend. Use a new simple run name; previous evidence and test databases are never overwritten. Do not run it against the user's account. Run a single backend worker to avoid duplicate upstream connections.

Existing private `.env` key names: `UPSTOX_ACCESS_TOKEN`, optional `UPSTOX_DATA_MODE=live` (default with a token). `synthetic` disables upstream startup. No frontend token setting exists. Configure secrets privately, never as command-line arguments. In Settings select **UPSTOX-QUOTE PAPER** or **Synthetic stream**; initialization of each virtual account requires a deliberate UI action.
