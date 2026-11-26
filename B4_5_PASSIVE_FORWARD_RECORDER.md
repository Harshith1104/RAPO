# B4.5 — passive forward recorder

**Current mode OFF. Genuine predictions0; genuine scored outcomes0.** No scheduling, account reservation, broker order or automatic virtual order was added.

The separate mode0600 SQLite ledger is `paper_trading/runtime/prospective-b45.sqlite3`. `Ledger` uses unique commitment keys, `BEGIN IMMEDIATE`, monotonic clock-generated instants, append-only triggers and a SHA-256 previous-record chain. It rejects a mistaken existing account-database path before schema changes. Prediction retries return the original record; concurrent attempts cannot create duplicates. Changed snapshots fail closed. Updates/deletions and backdated inserts fail. Source corrections append revisions/invalidation events; old predictions remain intact.

This is **local tamper evidence**, not externally notarized WORM storage. A privileged administrator can alter the clock, replace the database or rebuild its chain. Backups and independent timestamp anchoring would strengthen later evidence; neither is claimed here. All scans currently verify the full ledger, so scaling beyond this bounded pilot needs performance work, not relaxed validation.

## Explicit local workflow

Run from the project root with the existing environment. These commands do not fit models:

```bash
.venv/bin/python -m research.prospective_b45.operator status
.venv/bin/python -m research.prospective_b45.operator verify
.venv/bin/python -m research.prospective_b45.operator history --limit 20
.venv/bin/python -m research.prospective_b45.operator preview 2026-10-26
```

The executed preview returns `ABSTAIN / INSUFFICIENT_CALENDAR_LOOKBACK`, with no prediction. The versioned projection records a readiness abstention, not a forward forecast.

The following are operator actions, **not commands to run automatically**:

```bash
# Bounded authorized collection: default two pilots, last10 calendar days.
.venv/bin/python -m research.prospective_b45.operator collect
# Register actual reviewed, attributed evidence; never fabricate coverage.
.venv/bin/python -m research.prospective_b45.operator register CALENDAR /absolute/path/reviewed-calendar.json
.venv/bin/python -m research.prospective_b45.operator register IDENTITY /absolute/path/reviewed-identity.json
.venv/bin/python -m research.prospective_b45.operator register ACTIONS /absolute/path/reviewed-actions.json
```

Use an evidence version and source for every registration. Identity requires key/ISIN/exchange and supported effective intervals; action coverage requires explicit coverage evidence, interval, price basis and normalized event dates. Registering unsupported assertions is not certification. The bounded collector does not automatically backfill126 observations or expand to all stocks; larger authorized acquisition/calendar coverage requires a reviewed follow-up plan.

Only after source, history, identity, actions, calendar, frozen hashes and cross-section pass:

```bash
.venv/bin/python -m research.prospective_b45.operator freeze
.venv/bin/python -m research.prospective_b45.operator preview YYYY-MM-DD
.venv/bin/python -m research.prospective_b45.operator enable-passive
.venv/bin/python -m research.prospective_b45.operator record YYYY-MM-DD
.venv/bin/python -m research.prospective_b45.operator off
# Later, not immediately:
.venv/bin/python -m research.prospective_b45.operator score PREDICTION_RECORD_HASH
.venv/bin/python -m research.prospective_b45.operator evaluate
```

Activation checks currently fail; **PASSIVE was not enabled**. A new freeze forces OFF and starts a distinct experiment; do not refreeze repeatedly to combine favorable results. No job runs while a laptop is inactive.

Fixture workflow: `python -m research.prospective_b45.fixture_demo` requires an unused `outputs/b4_5/v1/dry-run-v1` directory and deliberately refuses overwrite. Its already executed [receipt](outputs/b4_5/v1/dry-run-v1/acceptance.json) and separate database are labeled DRY_RUN/SYNTHETIC. They demonstrate inference, restart, duplicate handling, premature-score rejection and20 clock-simulated outcome sessions. Genuine evidence remains0. `--dry-run --db NEW_TEST_PATH` isolates other fixture ledgers; such ledgers cannot enable PASSIVE or fetch genuine provider data.

The GET-only `paper_trading.prospective_api` composition adds `/api/v1/research/prospective/status` and `/events?after=0&limit=20` (limit1–100). Reads use SQLite read-only mode, verify integrity, never create the research store, and expose no raw credentials/provider payloads/model coefficients. Existing authentication, CORS and trading routes remain unchanged; research adds no order route.
