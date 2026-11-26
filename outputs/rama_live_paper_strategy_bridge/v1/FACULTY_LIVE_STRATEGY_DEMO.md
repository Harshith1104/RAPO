# Demonstrate the real strategy bridge without executing

Start the existing QuantLab composition with the command below, then open Live Strategies. Select S1 or S2 and review the exact saved inference time, 30 October cutoff, 2 November intended session, identity-bound target weights and 10% cash. The account selector exposes the separate authorized virtual account; the website's synthetic workspace is not a quote source for these strategies.

Click **Validate quotes and preview virtual trades**. This is an explicit calculation, not an order. If the intended session, account or authenticated provider observations are unavailable, show the exact reasons and absent trade effects. With independently admitted fresh quotes, the engine calculates whole shares, hypothetical SELL/BUY differences, fees, funds, residual cash and concentration/turnover warnings. Positive examples were tested with explicitly synthetic software fixtures only; no real-input proposal was fabricated for today's closed/non-intended session.

Compare S1/S2 under the same saved covariance and means. Daily estimated volatility is approximately 0.803210% versus 0.708320%; expected daily active price-return estimates are 0.046163 versus 0.022748 bp. These are model estimates, not realized alpha; S2 is not unconditionally superior. The 25.33% target-to-target reallocation is not an account trade or fee claim. Inspect each target against the same account/quote snapshot in the paired preview.

Select S3/S4 to show their distinct scientific prerequisites and null targets. Execution authority stays DISABLED; do not click old account/order actions to try to bypass it. This composition rejects order POSTs. There is no provider/background strategy startup, fit, recorder activation or recurring rebalance.

From the repository root:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.paper_strategy_bridge_api:create_app --factory --host 127.0.0.1 --port 8000 --no-proxy-headers
```

Page: **http://127.0.0.1:8000/live-strategies**. The production TypeScript/Vite build was validated into this mission's isolated `frontend_build/`; the application reuses the existing sealed website and serves the small new module directly. It is the existing QuantLab account/provider application, not a second demo. No server is left running by this mission.
