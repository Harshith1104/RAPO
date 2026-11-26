PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS account (
 id INTEGER PRIMARY KEY CHECK(id=1), epoch INTEGER NOT NULL,
 initial_paise INTEGER NOT NULL CHECK(initial_paise BETWEEN 100 AND 100000000000),
 cash_paise INTEGER NOT NULL CHECK(cash_paise>=0),
 reserved_paise INTEGER NOT NULL DEFAULT 0 CHECK(reserved_paise>=0 AND reserved_paise<=cash_paise),
 fee_bps INTEGER NOT NULL CHECK(fee_bps BETWEEN 0 AND 1000), created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS quotes (
 id TEXT PRIMARY KEY, symbol TEXT NOT NULL, isin TEXT NOT NULL, series TEXT NOT NULL,
 source_type TEXT NOT NULL, source_name TEXT NOT NULL,
 market_timestamp TEXT NOT NULL, receive_timestamp TEXT NOT NULL,
 price_paise INTEGER NOT NULL CHECK(price_paise>0), sequence INTEGER NOT NULL,
 quality TEXT NOT NULL, UNIQUE(symbol,sequence)
);
CREATE TABLE IF NOT EXISTS positions (
 symbol TEXT PRIMARY KEY, quantity INTEGER NOT NULL CHECK(quantity>0),
 cost_paise INTEGER NOT NULL CHECK(cost_paise>=0)
);
CREATE TABLE IF NOT EXISTS orders (
 id TEXT PRIMARY KEY, epoch INTEGER NOT NULL, idempotency_key TEXT NOT NULL,
 fingerprint TEXT NOT NULL, symbol TEXT NOT NULL, side TEXT NOT NULL,
 quantity INTEGER NOT NULL CHECK(quantity>0), quote_id TEXT NOT NULL REFERENCES quotes(id),
 status TEXT NOT NULL CHECK(status IN ('SUBMITTED','FILLED','REJECTED')),
 reason TEXT, price_paise INTEGER, fee_paise INTEGER, gross_realized_paise INTEGER,
 created_at TEXT NOT NULL, filled_at TEXT,
 source_type TEXT NOT NULL, fill_assumption TEXT NOT NULL,
 UNIQUE(epoch,idempotency_key)
);
CREATE TABLE IF NOT EXISTS order_events (
 id INTEGER PRIMARY KEY, order_id TEXT NOT NULL REFERENCES orders(id),
 event TEXT NOT NULL, reserved_paise INTEGER NOT NULL, timestamp TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS journal (
 id INTEGER PRIMARY KEY, epoch INTEGER NOT NULL, transaction_id TEXT NOT NULL,
 order_id TEXT REFERENCES orders(id), bucket TEXT NOT NULL,
 amount_paise INTEGER NOT NULL, timestamp TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS resets (
 id INTEGER PRIMARY KEY, old_epoch INTEGER NOT NULL UNIQUE, new_epoch INTEGER NOT NULL,
 old_cash_paise INTEGER NOT NULL, old_positions_json TEXT NOT NULL, timestamp TEXT NOT NULL
);
PRAGMA user_version=1;
