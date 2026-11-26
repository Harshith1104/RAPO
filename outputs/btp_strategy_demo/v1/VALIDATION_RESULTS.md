# Validation results

| Validation | Passed | Failed | Scope |
|---|---:|---:|---|
| New Python/API tests |32|0|Serialized ranks,dates/future-prefix invariance,HMM probabilities/fit boundaries,weights/caps/conditioning,infeasibility,matched controls,explicit unavailable metrics,read-only API,hash refusal and runtime preservation |
| Existing regressions |79|0|Existing optimizer,causal filtering and Rank tests;2 fit-oriented tests deliberately deselected;no market fit |
| Frontend Node tests |90|0|87 existing plus3 new source/label/interface tests |
| Real Firefox assertions |20|0|Five rendered views,date/sort/baseline controls,strict refusal,390/768/1500 widths,dark/light,source classes,GET-only traffic,no account/order/broker requests |

Python total:111 passed,0 failed.TypeScript `tsc --noEmit` and the additive Vite production build pass.The deterministic replay reproduces all33 dated payloads exactly,SHA256 `58586b2633a317b3d07bc27753f52ff5f97e05641dd897f728664c9e83dad55a`.No new real-market model fit,HMM fit,performance backtest or operational trade regression ran.

Exact result XMLs/logs/hashes are in `test_receipt.json`.Initial development failures and repeated runs are retained,not pooled into the final counts.The browser originally exposed unreliable native-select keyboard automation;explicit Previous/Next date and baseline controls were added and passed trusted pointer checks.Real browser screenshots and network events are retained under `browser/`.A harmless missing favicon404 and bundler warnings about dependency `use client` directives do not affect rendering;no JavaScript runtime error was observed.The existing Starlette/httpx test-client deprecation warning is recorded without changing dependencies.

Executed commands from repository root:

```bash
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/btp_strategy_demo/v1/test_demo.py --basetemp=outputs/btp_strategy_demo/v1/scratch/pytest_complete --junitxml=outputs/btp_strategy_demo/v1/python_tests_complete.xml
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/nse_mvo_stability/tests/test_optimizer.py research/nse_alpha_repair/tests/test_filtering.py research/rama_rank/tests/test_rank.py -k 'not refit_scaling_and_fit_are_training_only_and_deterministic and not training_only_imputation_and_deterministic_xgb' --basetemp=outputs/btp_strategy_demo/v1/scratch/regressions --junitxml=outputs/btp_strategy_demo/v1/regressions.xml
PYTHONPATH=. .venv/bin/python -B research/btp_strategy_demo/v1/build.py --verify-reproducibility
PYTHONPATH=. .venv/bin/python -B research/btp_strategy_demo/v1/verify_browser.py
```

Browser verification requires the guide's read-only server.The validation server was stopped afterward;no unattended process/job is needed.From `paper_trading/frontend`,run `npm test`, `./node_modules/.bin/tsc --noEmit` and `./node_modules/.bin/vite build --config vite.strategy-demo.config.ts`.For later reruns,use fresh scratch/result filenames;do not overwrite sealed receipts.
