# B3 authorized-quote virtual trading — v1

**LTP-reference simulated execution, never exchange-confirmed execution.** No broker order endpoint, automatic strategy or real-money account is enabled.

Synthetic balances, holdings, fills and ledger remain in the original database. Authorized quotes and account use a separate `*-authorized.sqlite3` database. Selecting a mode does not initialize an account, copy history or relabel old fills. B3 tests used only new isolated databases; the user's original demo account was not reset or traded.

## Settlement contract

The existing integer-paise engine still performs BEGIN IMMEDIATE settlement, fees rounded upward to paise, reservations, cash/holdings checks, idempotency and balanced ledger entries. B3 adds server-controlled mapped provider references and a distinct authorized acknowledgment. A synthetic acknowledgment cannot authorize provider fills, or vice versa.

Before a new fill, the server checks current connection/session status, instrument identity, connection generation, actual trade/feed age at most 30 seconds, original accepted price, current authoritative price and original quote evidence. It never accepts a client price as authoritative. A changed price requires renewed review. Previously committed identical instructions remain idempotent even when the price subsequently changes. Across restart, connection generations are unique.

The virtual model fills the full requested quantity at the accepted LTP, with the configured virtual fee. It does **not** model bid/ask spread, liquidity, queue priority, slippage or exchange execution. No depth was invented or subscribed. These diagnostics do not establish investment performance.

## Actual Firefox acceptance, isolated account

Evidence: [browser-v5 receipt](outputs/b3/v1/browser-v5/acceptance.json).

| Action | Result |
| --- | --- |
| Explicit initial virtual balance | ₹10,00,000.00 |
| BUY five RELIANCE at provider reference ₹1,165.40 | Fee ₹5.83; cash ₹9,94,167.17 |
| SELL two at provider reference ₹1,165.40 | Fee ₹2.34; cash ₹9,96,495.63 |
| Remaining position | Three shares |
| Reservations after settlement | Zero |
| Journal | Balanced per transaction |
| Real Upstox orders | None |
| Backend restart | Cash, holdings and ledger persisted |

These are virtual accounting acceptance amounts, not a strategy P&L evaluation. The SELL reused a still-fresh unchanged authoritative reference; no timestamp was refreshed to make it eligible.

Stale, auction, closed, disconnected and unsupported references are viewable with appropriate status but cannot initiate authorized paper fills. Missing marks withhold current NAV/unrealized values; synthetic marks cannot value the authorized account. Realized virtual results, unrealized marks and historical research remain separate.

## Browser-discovered repair

Keeping only two provider quote rows could delete a valid quote during the UI's three-second stream/review interval. The initial browser attempt correctly failed with no settlement. Retention is now bounded at 256 recent references per instrument plus all order-linked evidence. Regression tests verify frozen unchanged-price review, cash invariants and bounded retention. A missing reference clears uncertain-review state only on the server's definitive pre-settlement rejection; a truly uncertain response preserves its frozen idempotency key.

No live HMM signal or allocation-triggered trading is enabled. Existing negative HMM/MVO promotion findings and historical certification gates are unchanged.
