# B3.1 — Final gate decision

Version 1 · 23 October 2026.

**Application hotfix: VERIFIED for the bounded private-localhost scope tested.** All 40 current research equities have official mappings and genuine observed/browser-verified quotes. RELIANCE and WIPRO desktop/mobile virtual BUY/SELL, expiry, fresh reconnect, persistence and reduced-motion workflows passed. The complete UI audit combines explicitly identified coverage run 4 and final workflow run 7; see [browser QA](B3_1_BROWSER_QA.md).

**Strict all-tests-green preservation gate: still FAILED for the one documented pre-existing `.gitignore` mismatch.** No exception was hidden, baseline regenerated or security rule reverted. Python: 619 passed/1 known failure; frontend: 69 passed; production build passed; C++ Release: 5/5.

## Preservation

[Final integrity audit](outputs/b3_1/v1/integrity_final.json): 1,259/1,260 original protected files match; the sole difference predates B3.1. All 177 prior B2.5 archived reports/output files match their seal. No unexpected changes against the pre-hotfix inventory; original test files unchanged. Twelve existing source files were intentionally modified, plus generated frontend build outputs. New mapping, diagnostics, tests, QA scripts and these reports are versioned separately.

`.env` metadata (including exact nanosecond modification timestamp) is identical; mode remains 0600. The audit neither opens nor hashes its contents. Only the existing backend configuration loader uses the credential. Historical HMM/MVO/data/certification artifacts and C++ behavior are unchanged. No historical experiment, HMM production fit, strategy optimization or brokerage order was run.

## Operational limits

- Coverage is an observed open-session result, not perpetual availability. Entitlement, authorization, provider limits, quiet trading, reconnect and market hours can still block individual quotes honestly.
- Mapping expires after 24 hours, including in an already-running provider's paper-eligibility checks. Refresh the official master and restart the backend to activate a fresh projection. Refresh failure must not be hidden by guessed identities.
- Four changed current ISINs are not a certificate of historical continuity; see [coverage](B3_1_INSTRUMENT_COVERAGE.md).
- LTPC paper fills are approximations: no bid/ask spread, queue, liquidity or actual exchange execution is modeled. No public market-data redistribution or historical-price certification is granted.
- Intended deployment remains a single local backend worker with private configuration. No production deployment, load test, formal WCAG audit or sustained-60fps guarantee is claimed.
- Library deprecation/build warnings remain documented. Market-closed behavior is adversarially tested; today's actual browser observations were during the open session.

## Startup / reproduction

From the project root, with the existing virtual environment/dependencies:

```bash
.venv/bin/python -m paper_trading.b3_universe --prepare
.venv/bin/python -m uvicorn paper_trading.api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

In another terminal:

```bash
npm --prefix paper_trading/frontend run dev
```

Standard app URLs are backend `http://127.0.0.1:8000` and frontend `http://127.0.0.1:5173`. The command uses existing normal account state; it does not reset it. Do not print or paste credentials into the frontend.

Acceptance actually used the isolated **8010/5174** port pair. To reproduce that pattern without touching default accounts, start a fresh runtime basename (or deliberately reuse only your own dedicated demo ledger):

```bash
.venv/bin/python -c 'from paper_trading.api import create_app; from paper_trading.b3_config import load_settings; import uvicorn; uvicorn.run(create_app("paper_trading/runtime/b3_1-demo.sqlite3", provider_settings=load_settings()), host="127.0.0.1", port=8010, proxy_headers=False)'
```

Separate terminal:

```bash
B2_API_TARGET=http://127.0.0.1:8010 npm --prefix paper_trading/frontend run dev -- --port 5174
```

Select **Upstox-quote paper** in Settings; inspect per-symbol source/identity/freshness. Account initialization and every trade still require explicit UI action. Synthetic mode remains separately labeled and separately accounted.

Regression commands:

```bash
.venv/bin/python -m pytest -q
npm --prefix paper_trading/frontend test
npm --prefix paper_trading/frontend run build
ctest --test-dir hft_engine/build-release --output-on-failure
.venv/bin/python -m paper_trading.verify_b3_1_integrity
```

The first command is expected to retain the documented strict `.gitignore` failure until a separately authorized preservation-policy decision; do not edit the archive to make it green. The classified audit exits successfully only when that is the sole original mismatch and all B3.1-specific checks hold.

Full browser reproduction, with isolated ports free and Vite 5174 running: `.venv/bin/python -m paper_trading.verify_b3_1_browser <new-run-name>`. It creates a new test account/ledger and requires genuine authorized observations; it may honestly fail bounded movement sampling in quiet/closed markets. Never reuse an existing evidence-run name. The `--workflow-only` option explicitly references the retained run-4 coverage evidence instead of claiming new coverage or price movement.

**STOP: B3.1 only.** No B4, broker trading, new research or HMM retraining is authorized or started.

