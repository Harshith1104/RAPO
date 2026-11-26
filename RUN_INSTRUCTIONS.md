# Run Instructions (Arch Linux)

From the project directory:

```bash
source .venv/bin/activate
python -m unittest discover -s tests -v
python main.py
```

The default run uses `outputs/price_cache.csv` and does not access the network.
Outputs are written under `outputs/walk_forward/`.

Optional fixed experiment settings:

```bash
python main.py --initial-train-end 2017-12-31 --retrain-every 126 \
  --initializations 3 --max-iterations 250
```

Only refresh data when intended:

```bash
python main.py --data-source download
```

The download end date is exclusive under Yahoo Finance semantics. Review the
generated data audit before using refreshed results. The separate six-month
forecast remains available through `python future_6_month_forecast.py` and was
not changed by this phase.

