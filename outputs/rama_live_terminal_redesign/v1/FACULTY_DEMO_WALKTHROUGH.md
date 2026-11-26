# Open the integrated native terminal

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.strategy_terminal_api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open **http://127.0.0.1:8000/live-strategies**. This composition serves the new native React build with the existing QuantLab provider/account/API application. Use this startup target rather than a previous composition that intentionally serves an older sealed UI. No server is left running by the mission.

1. Start in Portfolio overview. Inspect authorized cash, 50 APOLLOHOSP shares, saved identity scope, cost and outside-target warning. NAV/current P&L remain unavailable because qualified marks are absent. Hover/focus target legend items. Switch S2 to S1: the target chart and risk metric change immediately.
2. Open Strategy allocations. Toggle series, inspect exact allocation differences, filter the constituent table and enable positive weights only. Compare common-matrix risk estimates and 25.332710% target distance against the 20% operational guard. These are saved model estimates, not realized performance or account turnover.
3. Open Rebalance preview and explicitly Validate & preview. Current blocked inputs yield exact account/session/source reasons with no fabricated quantity, fee or projected cash. The execution button remains disabled. No order POST is possible through the new UI.
4. Inspect HMM and RAMA-X research. Charts are actual archived data, dated and labeled historical. Current regime/targets remain unavailable. The archived estimator selector and chart legends/keyboard inspection work without computing a new signal.
5. Change global market display mode: strategy cash and holdings stay in AUTHORIZED_LIVE. The account Portfolio and Order history links intentionally select the existing authorized account views. Markets/Orders/Portfolio and stock routes keep their existing navigation and services.

Validation commands:

```bash
PYTHONPATH=. .venv/bin/python -B -m pytest --import-mode=importlib research/rama_live_terminal_redesign/v1/test_api.py research/rama_live_paper_operational_readiness/v1/test_operational.py research/rama_live_paper_strategy_bridge/v1/test_bridge.py -q
```

From `paper_trading/frontend`: `npm test`; build with `npm run build -- --base /terminal-assets/ --outDir ../../outputs/rama_live_terminal_redesign/v1/web`. To preserve this sealed run, use a fresh validation output path for repeated builds/screenshots. No execution authority, token refresh or new quote acquisition is implied by opening the page.
