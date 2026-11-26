# B4 — Final disposition — PARTIAL, execution-data blocked

23 October 2026. **B4 Level A is NOT complete. Level B alpha is NOT demonstrated.** This handoff records a completed bounded predictive/data pilot, not the full requested alpha-discovery platform.

## Actually implemented and executed

- New additive `research/b4/` workspace and `outputs/b4/v1/`, exclusive versioned outputs. Existing quantitative stack reused; no old research, paper-account logic or B3.1 frontend replaced.
- Ten bounded official authorized GET requests: nine received originals (four daily candle files; five action responses), one RELIANCE history transport failure, no retries. Real OHLC/schema/calendar and official-NSE comparisons identify a new empirical execution blocker.
- Existing screened 2017–2023 panel: 1,733 sessions, 40 stocks, 67,336 admitted exploratory returns.
- Frozen twelve-model chronological return experiment, six two-/three-state new research HMM fits, 334,861 generated forecasts; **324,408 matched predictions across 714 dates**. Causal filtering, training-only fitting/scaling/calibration, two-session prediction alignment.
- **732 risk-comparison dates**; HMM2/HMM3 worse than the EWMA control on the fixed QLIKE test.
- **140 constrained numerical allocation snapshots**, all numerically successful, original optimizer reused; no portfolio equity or trades inferred.
- Date-block bootstrap, HAC and explicitly separated Holm families; all positive/negative attempts retained.

Ordinary reversal is the strongest positive ranking signal (IC 0.01735), but fails twelve-way multiplicity adjustment (p 0.2594). HMM additions do not demonstrate incremental benefit. No strongest profitable HMM-MVO strategy is claimed.

## Critical blocker / stages not completed

HDFCBANK acquired historical candles are scaled approximately 0.5 relative to authentic NSE units; the acquired action API replies contain **no development-period events**. Others' few exact sample matches do not certify continuous unadjusted history. Forecast-return capability cannot grant fills or correct action-aware historical holdings.

Therefore B4's historical execution-aware backtester, costs/trade/equity logs, gross/net strategy and benchmark leaderboard, drawdown protection/portfolio stress studies, prospective candidate freeze/recorder, and Strategy Lab UI integration are **not implemented or tested**. No browser strategy-dashboard acceptance was run, because no B4 dashboard was added. These are explicit remaining deliverables, not passed gates. The pipeline stopped after valid predictive/numerical experiments rather than fabricating trading results. No candidate was promoted to shadow trading.

Next work requires the exact authentic-price/action/identity/publication evidence in [data audit](B4_ALPHA_DATA_AUDIT.md), followed by an independently reviewed bounded execution dataset and effective-date cost schedule. Independent exchange-level certification of every analytical return is not being demanded for useful exploratory forecasts; it is the **unresolved price-unit/action chain for share-accounting** that blocks execution. No existing capability was renamed or bypassed.

## Tests actually executed

- **Python: 640 passed, one known pre-existing `.gitignore` preservation failure**, 31 dependency warnings. Twenty-one new B4 adversarial tests include future mutation, calibration purge, train-only HMM parameters/reproducibility, causal/permuted filtering, missing data, candle schema/envelopes/duplicates, capability escalation, optimizer constraints/PSD, bootstrap and Holm checks. No prior test edited or removed.
- **Frontend: 69 passed; TypeScript and production build passed.** No UI source changes; nonfatal Motion build directives remain.
- **C++ Release: 5/5 passed.** No C++ changes.
- **Original protection: 1,259/1,260 identical**, only the previously documented security `.gitignore` mismatch. **B3.1 completion seal: 238/238 identical**, including rebuilt frontend outputs. No baseline rebasing or ignored failure.

Logs: [Python](outputs/b4/v1/python_tests.log), [frontend](outputs/b4/v1/frontend_tests.log), [build](outputs/b4/v1/frontend_build.log), [C++](outputs/b4/v1/cpp_release.log), [archive audit](outputs/b4/v1/archive_integrity.json), [post-build seal](outputs/b4/v1/post_build_preservation.json). Existing backend loader alone uses the token; no credential value or signed URL enters reports. No app services, user accounts or live broker API were started by B4. Historical 2024–2025 remains exposed and unused.

## Reproduction

`research/b4/protocol.json` and [environment/code hashes](outputs/b4/v1/environment.json) bind this pilot. From the project root:

```bash
.venv/bin/python -m pytest research/b4/tests -q
.venv/bin/python -m pytest -q
npm --prefix paper_trading/frontend test
npm --prefix paper_trading/frontend run build
ctest --test-dir hft_engine/build-release --output-on-failure
```

Research commands were executed once, in this order: `python -m research.b4.acquire`, `python -m research.b4.pilot`, `python -m research.b4.audit`, `python -m research.b4.validation`, using the existing virtual environment. Completed artifacts intentionally refuse overwrites. Reproduction needs a separately reviewed version/output directory; do **not** delete or overwrite v1. Source provider snapshots are private, not redistributed by an API.

No B5, brokerage order calls, paid subscription or production HMM retraining. Stop at this evidenced partial B4 handoff; do not call the requested end-to-end phase complete.

