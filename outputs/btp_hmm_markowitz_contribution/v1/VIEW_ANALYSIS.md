# View the sealed contribution analysis

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B -m uvicorn paper_trading.hmm_contribution_api:create_app --factory --host 127.0.0.1 --port 8037 --no-proxy-headers
```

Open **http://127.0.0.1:8037/research/hmm-contribution?view=hmm** or choose Strategy comparison.The compact33-date section appears below the original view's research-source panel.Open “Full33-date table and labeled figures” for all dates and the two common-model figures.Faculty explanation,full CSV and complete verdict are linked.Original Rank,RAMA-X,HMM,Markowitz and Comparison functions remain available;the strict PIT checkbox hides unsupported exploratory displays.

Direct data: `http://127.0.0.1:8037/api/v1/research/hmm-contribution`.Standalone SVG/PNG figures and all required CSV/reports are under this directory.The server is local,read-only and credential-free;it never fits on page load or starts an account,provider,recorder or scheduler.Stop it with Ctrl-C.

Safe reproduction verification(no writes,no model fitting):

```bash
PYTHONPATH=. .venv/bin/python -B research/btp_hmm_contribution/v1/analyze.py --verify-reproducibility
PYTHONPATH=. .venv/bin/python -B research/btp_hmm_contribution/v1/finalize.py --verify
```

The original8036 demo is still separately reproducible with its original factory and seal.Nothing in this composition registers or activates either research project.
