# B0 — local synthetic paper-trading foundation

Status: verified local demonstration only. No production brokerage, market-data authorization, independent return certification, or research-model promotion is implied.

## Recovered architecture

The interrupted implementation was retained, not replaced. This checkout contains no Git repository: `git status` and `git diff` cannot provide a worktree comparison. Preservation instead uses the original `outputs/b0/v1/protected_before.json` SHA-256 inventory. No suitable pre-existing web application or virtual-account database was present before B0.

```text
React + TypeScript / Vite, 127.0.0.1:5173
    /api proxy → FastAPI, 127.0.0.1:8000
      ├─ ResearchAdapter → allowlisted hash-checked archived outputs (read only)
      └─ Engine → SQLite virtual account / integer-paise journal

Existing C++20 demo binary ← separate isolated CLI verification boundary
                              NOT the B0 paper-fill accounting engine
```

## Components

| Component | Responsibility |
| --- | --- |
| `paper_trading/frontend/` | Overview, markets/history, research diagnostics, allocation preview, manual order terminal, activity and journal |
| `paper_trading/api.py`, `schemas.py` | Versioned `/api/v1` API, closed typed mutation requests, response schemas, structured domain/validation errors |
| `paper_trading/research_adapter.py` | Reuses `FreeSourceStore` qualification and covariance validation; projects saved Stage A/direct-v2 and A3.5C-v2 evidence without model fitting or optimization |
| `paper_trading/engine.py` | Single local account, deterministic synthetic quotes, immediate virtual fills, fees, inventory, persistence, epoch resets |
| `paper_trading/migrations/001_initial.sql` | Schema version 1; account, quotes, positions, orders, order events, balanced journal and reset snapshots |
| `paper_trading/engine_boundary.py` | Runs the unchanged C++ synthetic demo in a temporary directory, preventing overwrite of the archived root event log |
| `paper_trading/tests/test_b0.py` | 44 B0 test cases including adversarial and randomized accounting checks |
| `paper_trading/verify_b0.py`, `verify_browser.py` | Resumed process-restart/API acceptance and Firefox rendering/navigation evidence |

The actual reusable optimizer is `research.nse_mvo_stability.optimizer.allocate(..., method=...)`. B0 deliberately does **not** invoke it to render the dashboard. It validates and displays existing stored target weights and solver diagnostics. Minimum variance is the conditional default; regularized MVO is visibly experimental and unpromoted. Preview-to-order conversion is disabled.

## Accounting contract

All ledger money is integer INR paise. Fees are configurable nonnegative basis points, rounded upward with `(notional*bps+9999)//10000`. Buys require notional plus fees; sells require existing shares. Inventory cost excludes fees; fees are immediately expensed. Partial sells release integer average cost proportionally, with the remaining paise retained until later sale. `realized_net_fees_paise` means realized gross gains minus **all fees charged in the epoch**, including buy fees, rather than realized-position-only fee attribution.

Each posted transaction balances to zero across CASH, CAPITAL, INVENTORY, FEES and REALIZED_GAIN. SQLite `BEGIN IMMEDIATE` serializes writers across processes. Reservation, fill, journal, position and balance updates are one transaction; any exception rolls everything back. Reservations are not externally pending orders: B0 immediately fills in full or rejects. `order_events` retains the reserve/release trail. Unique `(epoch,idempotency_key)` plus request fingerprint prevents duplicate instructions and rejects conflicting key reuse.

Reset requires the current epoch and explicit confirmation. It restores initial cash and clears active positions while retaining earlier orders, journals and position snapshots. Stale pre-reset submissions cannot execute. State resides in `paper_trading/runtime/b0.sqlite3`; verification uses a separate `acceptance-v2/account.sqlite3`.

## Source and execution separation

Five source classifications are declared: HISTORICAL_EXPLORATORY, HISTORICAL_OFFICIAL_REFERENCE, LIVE_OR_DELAYED_AUTHORIZED, DEMO_SYNTHETIC, MANUAL_TEST_QUOTE. Only DEMO_SYNTHETIC fills are active. There is no live/delayed feed, manual-price ingestion API or official historical-fill permission.

Historical prices retain session dates and unresolved publication availability; missing receive timestamps are not invented. Synthetic quotes include source, symbol, historical-reference ISIN/series, generation/receive timestamps, integer price, sequence, quality and freshness. The generator's symbol-and-sequence formula is unrelated to current exchange prices. Both timestamps must be within 30 seconds and identity must match. Stale/missing marks produce unavailable valuation/P&L, not fabricated prices. Demo P&L is explicitly synthetic, never research strategy performance.

Archived forecasts retain horizon, units, uncertainty and information cutoffs. Realized future-target columns are omitted from API forecast projections. HMM visualization is withheld because this adapter has not verified archived display semantics; no automatic HMM signals are generated.

## Security boundary and limitations

Bind only to loopback and keep Uvicorn proxy headers disabled. One unauthenticated local workstation account is intentional; there is no multi-user/public deployment support. Host checks, client-loopback checks, explicit mutation headers, and exact local-origin checks restrict browser writes. CORS permits only localhost/127.0.0.1 on ports 5173 and 8000, not arbitrary origins. CORS is not authentication. No client-supplied file paths, broker orders, unattended strategies or arbitrary C++ subprocess arguments exist.

The Sites skill was used in local-only mode for verification: no hosting registration, source upload or publication. See `B0_IMPLEMENTATION_REPORT.md` for commands and `B0_TEST_REPORT.md` for actual evidence.
