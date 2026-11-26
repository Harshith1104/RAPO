# AX1 — Reproduction and scope

Use the existing environment, no dependency upgrade needed:
```sh
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
.venv/bin/python -m pytest -q tests/test_rama_x_ax1.py research/rama_rank/tests/test_rank.py research/rama_x/tests/test_rama.py research/nse_direct_a35/tests/test_direct.py research/nse_mvo_stability/tests/test_optimizer.py research/nse_exploratory_a352/tests/test_exploratory.py -k 'not research_api_is_readonly_and_account_isolated'
.venv/bin/python -m research.rama_x_ax1.report verify
```

The first command runs isolated synthetic/data/research tests and reads hash-bound existing data; no order tests are selected. The second checks the completed package and old protected state read-only. To inspect qualification in memory, use `research.rama_x_ax1.qualification.inspect_data`; it does not fit or acquire data. Archived metric reproduction is also read-only. Do not rerun `integrity`,`protocol`,`run`or publication writers into this occupied output namespace; they are intentionally one-shot. A distinct reviewed output version is required for changed inputs/experiments. Never redirect a new run over sealed logs or old results.

No market-trained model is supplied because qualification failed. Numerical test fits are recreated from deterministic synthetic seeds. There are no account/recorder/startup commands, automatic tasks or activation instructions in AX1.
