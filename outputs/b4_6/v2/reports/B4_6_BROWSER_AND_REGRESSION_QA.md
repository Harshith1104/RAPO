# B4.6 — completed engineering acceptance

Executed validation (final receipt carries the final rerun timing):

| Check | Result |
|---|---|
| Full Python suite |754 passed;1 known pre-B0 `.gitignore` failure |
| New continuation tests |19 passed; plus3 earlier B4.6 tests retained |
| Frontend |81 passed,0 failed |
| TypeScript/Vite production build |Passed; existing motion-library directive warnings |
| C++ Release |5/5 targets passed |
| Actual headless Firefox |B4.6 evidence/filter/UI and synthetic trading regression passed |

The known failure is not hidden by rewriting its baseline or removing `.env` ignore protection. No old test was removed or weakened. New cases cover official calendar facts, special sessions,127-close boundaries, missing-close non-bridging, interval-local dividends/splits/bonuses/rights/demergers, unknown dates, constant-versus-changing price scales, exact frozen feature order/shift, real-data funnel checks, source/projection tampering, read-only API/account isolation and frozen hash binding. Existing B4.5 concurrency/tamper/maturity tests execute in the full suite.

Actual Firefox tested40/7,920 displayed counts, symbol filtering and empty recovery, per-stock blockers, calendar warnings, frozen ABSTAIN, OFF/zero evidence, no performance chart, dark/light layouts,375/768/1440px and landscape900×500 without document overflow. Screenshots were inspected. Trusted UI clicks also exercised existing WIPRO synthetic BUY5, SELL2 and mobile SELL1; fees, cash, holdings and balanced journals were checked in new isolated databases. No genuine account was initialized. Intentional disconnection/expiry blocked further review.

New API mutation was rejected; existing CORS denied an untrusted origin. Exact B4.6 evidence and B4.5 status survived backend restart. Final expected console errors are WebSocket failures during deliberate stop/restart/expiry, not component failures. One intermediate harness-generation indentation error occurred before service startup and was fixed; the final receipt is not that failed attempt.

The sealed B4.3/B4.5 UI modules remain unchanged. A new entry composes the added view through a portal; only the unsealed HTML entry is redirected. The frontend-design and UI/UX skills guided retention of the existing Manrope, semantic Midnight Glass palette, responsive scrollable tables, explicit statuses and accessible filtering. No redesign or new decorative animation.

Verified local URLs: API127.0.0.1:8010; frontend127.0.0.1:5174/strategy. Startup:

```bash
.venv/bin/python -m uvicorn paper_trading.coverage_api:create_app --factory --host 127.0.0.1 --port 8010
B2_API_TARGET=http://127.0.0.1:8010 npm --prefix paper_trading/frontend run dev -- --port 5174
```

For fresh isolated Firefox acceptance, keep Vite running and use `python -m paper_trading.verify_coverage_browser --run v4`; existing output/database names are refused. Normal application startup can open normal accounts; acceptance explicitly uses fresh databases and disabled provider settings. Reproduce regressions with `python -m pytest -q --disable-warnings`, frontend `npm test`/`npm run build`, and `ctest --test-dir hft_engine/build-release --output-on-failure`. Final handoff stops all owned QA services; unrelated user services are untouched.
