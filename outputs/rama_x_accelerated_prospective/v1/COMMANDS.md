# Safe reproduction commands

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B research/rama_accelerated/v1/review_cli.py rank-preview
PYTHONPATH=. .venv/bin/python -B research/rama_accelerated/v1/review_cli.py X-plan
PYTHONPATH=. .venv/bin/python -B research/rama_accelerated/v1/verify.py
mkdir -p outputs/rama_x_accelerated_prospective/v1/scratch
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_accelerated/v1/test_accelerated.py --basetemp=outputs/rama_x_accelerated_prospective/v1/scratch/operator_review_new
```

Use a fresh scratch/basetemp directory and do not write a new XML over sealed receipts. Previews and verifier are non-executing/read-only. The tests write only new synthetic scratch. Producer scripts use exclusive creation and must not be rerun into occupied versions. There is no registration, approval, activation, genuine capture, scheduler or broker command. Planned human workflow is in the two approval matrices.

Only four design-source downloads occurred: two primary papers and two policy pages. All raw documents and retrieval receipts are retained. No market recovery or new challenger backtest ran. The long and short runway calculators use explicit assumptions; their outputs are not statistical promises or new empirical evidence.
