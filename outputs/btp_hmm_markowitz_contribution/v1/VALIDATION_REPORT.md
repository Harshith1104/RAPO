# Validation PASS

41 Python tests pass:27 analysis/pairing tests and14 API tests,zero failures/errors/skips.93 frontend Node tests pass(90 retained plus3 new).15 real Firefox assertions pass;TypeScript and the additive production build pass.Independent full numerical reruns reproduce the JSON/CSV analysis exactly.Exact receipts,hashes and earlier development logs are retained;repeated runs are not summed into new evidence.

Checks cover strict decision/universe/stock ordering,shared means/constraints and control budgets,training/calibration cutoffs,causal HMM point alignment,probability validity,past-data covariance reconstruction,weight/cash/cap conservation,cross-evaluation under both common risk matrices,missing/malformed covariance,date failures without silent dropping,HHI/L1/cost arithmetic,derived-anchor differences,unavailable-benefit claims,deterministic output,chart scope/source labels,sealed-data hash refusal,GET-only APIs and protected runtime preservation.Model fit and new portfolio-target generation calls are deliberately prohibited in the focused replay test;minimum-variance references are reconstructed only to audit the existing objective.

Positive holdings use weight>1e−7;upper/lower binding uses tolerance1e−7.L1 uses the original saved floating weights without clipping,rounding or normalization.Cash is unchanged,so hypothetical one-way reallocation=.5 stock L1;costs at a one-way rate charge both buy/sell notional(stock L1),not a second cash trade.Stocks and covariance order are never silently realigned.

The initial deterministic unit test exposed dictionary-order-dependent CSV columns;explicit stable columns corrected it before the scientific seal.No numeric values changed.The first browser attempt exceeded the old BiDi helper's1MB limit for a full-page screenshot;viewport screenshots resolved the harness limit without altering the product or sealed helper.The earlier failures and later decisive receipts are retained.The existing Starlette/httpx test-client warning and normal dependency bundler warnings remain visible;no JavaScript runtime errors were observed.

The analysis was completed,tested and sealed before optional UI integration.The compact section is composed through a new entrypoint/API;the original five-view source,API,demo bundle/build and their completion seal remain byte-identical.The section appears in Comparison/HMM,loads only sealed generated artifacts,preserves historical-date controls and strict-provenance refusal,and issues no account/order/broker or fitting requests.

Executed from repository root:

```bash
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/btp_hmm_contribution/v1/test_analysis.py research/btp_hmm_contribution/v1/test_api.py --basetemp=outputs/btp_hmm_markowitz_contribution/v1/scratch/final_tests --junitxml=outputs/btp_hmm_markowitz_contribution/v1/tests_final.xml
PYTHONPATH=. .venv/bin/python -B research/btp_hmm_contribution/v1/analyze.py --verify-reproducibility
PYTHONPATH=. .venv/bin/python -B research/btp_hmm_contribution/v1/verify_browser.py
PYTHONPATH=. .venv/bin/python -B research/btp_hmm_contribution/v1/finalize.py --verify
```

Browser verification requires the read-only8037 server described in `VIEW_ANALYSIS.md`.From `paper_trading/frontend`: `npm test`, `./node_modules/.bin/tsc --noEmit`, `./node_modules/.bin/vite build --config vite.hmm-contribution.config.ts`.Use fresh output names for any future authorized rerun;do not overwrite sealed receipts.The validation-only server/browser were stopped after checks.No unattended jobs were installed.
