# Faculty demo and startup

The new entrypoint runs the **existing QuantLab application**, including its original account/provider/research API chain and React terminal. The built frontend is served by the same backend, so no second frontend process is needed. The original startup entrypoints and builds remain unchanged.

Normal private-provider startup from the repository root:

```bash
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.live_strategy_api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Open **http://127.0.0.1:8000/live-strategies**. This factory uses the existing application's private settings and authorized-provider connection path. It does not change credentials or entitlements. A connected quote feed still leaves model decisions blocked until history and compatibility requirements are met. No strategy evaluation runs at startup. Existing manually operated paper controls retain their separate contracts.

For the same credential-free, disconnected demonstration used in validation:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn research.rama_live_paper_integration.v1.serve_validation:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Use one server at a time. This second command deliberately disables provider settings and uses isolated account databases; NOT_CONFIGURED there is not a diagnosis of the private `.env`. Open the same URL. Backend and frontend both use the existing permitted localhost port 8000. The prebuilt frontend files are under this output's `web/`; original frontend assets remain intact. Stop with Ctrl-C. Neither command starts a strategy scheduler or enables strategy execution.

Suggested review: open Live Strategies; identify SHADOW_ONLY and the authorized-source status separately from the market-mode banner. Click **Evaluate shadow now** once. Inspect four blocked decisions and exact history/model reasons. Visit HMM Regime (no current probabilities), Portfolio Targets (no invented allocation), Paper Trade Preview (no instructions), and Strategy Monitoring (memory-only diagnostic). Show source timestamps/current identities and the pinned model hashes. Navigate to Markets/Portfolio/Orders/Quant Lab to demonstrate the original workspace remains present. Initializing a virtual account is unnecessary for this blocked demonstration.

Explain that the 33-date historical experiment established allocation changes, with opposite estimated-risk conclusions under the two common covariance models. It established no independent risk reduction or improved returns. Neither a current quote nor a high archived HMM probability upgrades that result.

Before supervised virtual trading: provide a reviewed read-only history-admission adapter; qualified completed bars/calendar/availability/revisions/action/unit/identity evidence; supported frozen universe/feature basis; applicable return calibration and risk inputs; a continuous same-model HMM path or an explicitly separately reviewed model plan; and a complete RAMA-X deployment bundle where used. Resolve the 90%-deployment/20%-turnover feasibility issue without an automatic exemption. Then separately approve a supervised virtual-execution bridge preserving the existing consent/revalidation/idempotency controls. Recorder activation, model fitting and real brokerage execution are not prerequisites implicitly authorized by this package.
