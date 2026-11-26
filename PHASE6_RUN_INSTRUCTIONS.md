# Phase 6 Reproduction Instructions

On Arch Linux, from the project directory:

```bash
source .venv/bin/activate
python -m unittest discover -s tests -v
python phase6_main.py
```

The default command uses the unchanged local cache and performs the full nested
run with three HMM initializations and 250 EM iterations. It may take about a
minute depending on the CPU.

For an explicit identical invocation:

```bash
python phase6_main.py \
  --data-source cache \
  --initial-train-end 2017-12-31 \
  --retrain-every 126 \
  --initializations 3 \
  --max-iterations 250
```

Outputs are written to `outputs/phase6/`. `PHASE6_RESULTS.csv` contains only
outer-test performance. `inner_candidate_scores.csv` is a training-only
diagnostic and must not be presented as independent performance.

The Phase 5 entry point remains `python main.py`; the six-month forecasting
script remains unchanged. Do not compare runs made with different caches or
cost assumptions without labeling the difference.

