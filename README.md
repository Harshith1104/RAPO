# RAPO

Regime-Adaptive Portfolio Optimization monitors three independent, six-month paper portfolio studies. Each starts in standby with an empty append-only ledger. The capital proposals in [study.toml](ops/rapo/study.toml) appear separately from funded capital. Activation requires qualified evidence, a current cost and risk policy, and operator approval.

## Local development

With Python and Node installed, install the RAPO dependencies and build the site.

```bash
python -m venv .venv
.venv/bin/pip install -r ops/rapo/requirements.txt pytest
npm ci --prefix paper_trading/frontend
ops/rapo/build_frontend.sh --test
.venv/bin/python -m uvicorn paper_trading.rapo_app:create_app --factory --host 127.0.0.1 --port 8074
```

Open http://127.0.0.1:8074/. **RAPO Portfolios** shows S1, S2, and S3. **Portfolio** can show an existing paper account if `RAPO_SAVED_ACCOUNT_PATH` points to a clean, closed SQLite snapshot you are authorized to use. SQLite is the default when `RAPO_DATABASE_URL` is absent. The existing systemd wrapper `./START_RAPO.sh` and SQLite status, backup, and restore scripts remain available. Run `ops/rapo/build_frontend.sh --preview` and `ops/rapo/preview.sh` for a scratch review on port 8075.

```bash
.venv/bin/python -m pytest -q tests/test_rapo_standby.py tests/test_rapo_postgres.py
```

Set `RAPO_TEST_DATABASE_URL` to an empty, disposable PostgreSQL database to run the integration test, and set `RAPO_TEST_DATABASE_CA_PEM` to exercise verified TLS. The test intentionally writes sample events into the disposable database. Use a fresh test database for each run.

## Deploy to Render with Aiven

1. In Aiven, create a dedicated PostgreSQL database for RAPO. Use a database role that can create and own schemas in that database. Copy its direct service URI and obtain the Aiven project CA certificate. If the Aiven service has an IP allowlist, permit the outbound ranges displayed for **both** Render services.
2. In Render, select **New → Blueprint**, connect this repository, choose branch `deploy/aiven-render`, and use the root `render.yaml`. Review the Singapore region and compute plans for the web service and cron job before applying.
3. For **rapo-web** and **rapo-standby**, set `RAPO_DATABASE_URL` to the same Aiven database URI and `RAPO_DATABASE_CA_PEM` to the complete multiline CA certificate. The application verifies the database hostname and CA using `verify-full`. For **rapo-web**, also enter `RAPO_ARCHIVE_USERNAME`, `RAPO_ARCHIVE_PASSWORD`, and a current `RAPO_UPSTOX_ACCESS_TOKEN`; `RAPO_ARCHIVED_ACCOUNT_ENABLED=1` and `UPSTOX_DATA_MODE=live` are supplied by the Blueprint. Apply the Blueprint and wait for the web deploy to become healthy.
4. Open the web service URL and verify `/healthz` reports `PAPER_ONLY` and `recorder: OFF`. Open **RAPO Portfolios** and check all three proposals, their unfunded status, and the qualification gates. Use **Trigger Run** on the cron job and inspect its log. A daily history entry appears only when an observation runs after the completion barrier on a qualified session.

The web process uses the Dockerfile command to start Uvicorn on Render's `PORT`. The cron command is `python -m paper_trading.rapo_app observe`. The cron runs every 15 minutes during UTC hours 10 through 18, covering the NSE completion barrier and subsequent retries. Both processes apply versioned migrations under a PostgreSQL advisory lock and verify ledger identities. The web process serves the built frontend and API on one origin. The cron and web share durable PostgreSQL storage for study observations and authorized closing references. Use Aiven's backup and recovery controls for PostgreSQL.

The pinned calendar certifies sessions through December 2026. Extend it with verified evidence before scheduling later sessions. The job records an observation only for the session it actually observes and leaves missed sessions as gaps.

Public NSE price display is off by default. Use `RAPO_PUBLISH_NSE_CLOSES=1` for both services only if you have rights to retrieve and publish that data in this deployment. The chart shows verified observations as they become available. Existing workstation account state and private research archives are outside the production build. S1/S2/S3 have no funded capital, fills, or NAV to import into a fresh deployment.

[Aiven TLS documentation](https://aiven.io/docs/platform/concepts/tls-ssl-certificates) · [Render Blueprints](https://render.com/docs/infrastructure-as-code) · [Render cron jobs](https://render.com/docs/cronjobs) · [NSE data usage policy](https://www.nseindia.com/static/market-data/nse-data-policy)

## Private Upstox market data

The home dashboard requests read-only Upstox V3 snapshots for NIFTY 50, the selected chart stock, every saved open holding, and watchlist stocks through the RAPO backend. Equity quotes are validated against the checked-in NSE EQ identity list and fetched in bounded batches. The access token stays on the server. Upstox failures are returned as explicit states; archived NSE closes remain separately labeled and are never presented as live. The quote snapshot refreshes every 30 seconds.

Enable the PostgreSQL private archive with `RAPO_ARCHIVED_ACCOUNT_ENABLED=1` and configure `RAPO_ARCHIVE_USERNAME` plus `RAPO_ARCHIVE_PASSWORD`. The private archive login protects HTTP and WebSocket routes. Keep these credentials private: Upstox market data is for your own private use and must not be shown or redistributed to other users. Set `UPSTOX_DATA_MODE=live` and `RAPO_UPSTOX_ACCESS_TOKEN` on the web service. Upstox's current token flow requires user authorization and tokens expire; update the Render secret with a current token when it expires. The application does not store the token in Aiven or implement automatic OAuth renewal.

On the overview dashboard, `1m`, `5m`, `15m`, and `30m` use official Upstox V3 intraday candles as a seed and authenticated V3 feed observations for updates. `1M`, `3M`, `6M`, `1Y`, and `5Y` remain NSE archive history. Live candles are memory-only and are reseeded from official V3 market history after a Render restart; they are not written into the RAPO ledgers or to ephemeral disk. If the exchange is confirmed closed, the last actual candle and its market timestamp remain visible. Virtual equity is derived read-only from the saved account's exact ledger cash (including reserved cash), actual position quantities and cost basis, and identity-checked Upstox marks. Missing or stale holding quotes make the valuation explicitly incomplete.

The existing **Upstox paper-order preview** still requests a quote for an explicit instrument, side, and quantity. It leaves every ledger untouched. Current quotes do not generate live HMM classifications, satisfy portfolio qualification gates, fund portfolios, or create fills. S1, S2, and S3 remain blocked until their separate research and activation gates pass. The regime card remains labeled as historical HMM research until qualified current model inputs exist.

S1 still needs a fresh qualified Ridge rank and decision cutoff. S2 additionally needs qualified calibration and covariance. S3 needs the original qualified HMM cohort and matching causal risk history. Fresh Upstox prices alone cannot meet those gates. Follow the study approval process before considering paper activation.

[Mathematics for the defense](docs/rapo-mathematics.md) · [Upstox authentication](https://upstox.com/developer/api-documentation/authentication/)
