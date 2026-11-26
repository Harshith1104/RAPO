# Demonstrate actual observations and honest blocked operations

From the repository root:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.operational_readiness_api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open **http://127.0.0.1:8000/live-strategies**. This is the existing QuantLab FastAPI/React application, with the existing five strategy panels and the prior preview component reused. Startup starts no upstream provider loop. Reading the saved verification does not reconnect or acquire data. Its real observation timestamps and CLOSED connection label remain visible.

In **Signal Monitor**, distinguish SUCCESS authentication from 15 received LTPC references and zero eligible quotes. Inspect LTP/previous close, ISIN, last-trade and provider timestamps; the prior-session trades remain unavailable for order review. In **Strategy Monitoring**, show the read-only initialized actual account audit, cash, APOLLOHOSP holding, missing valuation and disabled execution. This saved audit is separate from any scratch account used in validation.

In **Portfolio Targets**, select S1/S2, inspect preserved dates/weights, select the isolated authorized account and explicitly request a preview. Missing inputs or the outside-universe holding must yield exact reasons and no orders. This action changes no balances/holdings. **Paired Comparison** uses the same saved covariance/mean vector and makes no realized-return claim. **HMM Regime** shows S3 and S4 research blockers and null targets. No fictional fills or returns appear.

Focused software verification (provider connections disabled; positive wire/quote cases synthetic only):

```bash
PYTHONPATH=. .venv/bin/python -B -m pytest --import-mode=importlib research/rama_live_paper_operational_readiness/v1/test_operational.py research/rama_live_paper_strategy_bridge/v1/test_bridge.py -q
```

Frontend checks from `paper_trading/frontend`: `npm test`. The isolated build command used was `npm run build -- --outDir ../../outputs/rama_live_paper_operational_readiness/v1/frontend_build`; TypeScript/Vite passed. JavaScript syntax: `node --check paper_trading/frontend/src/operational-readiness.js` from root.

To reproduce the browser checks against an isolated provider-disabled account, start `PYTHONPATH=. .venv/bin/python -B -m uvicorn research.rama_live_paper_operational_readiness.v1.serve_validation:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers`, then run `PYTHONPATH=. .venv/bin/python -B -m research.rama_live_paper_operational_readiness.v1.browser`. These checks write their validation artifacts; sealed mission artifacts should be copied to a new validation namespace before repeating. No server or browser was left running by this mission.
