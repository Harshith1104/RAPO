# NSE alpha research (Phase A3.3)

This package is isolated from the preserved Phase 5/6 implementation. It loads
only qualified A3.2B Parquet data, builds close-time cross-sectional signals,
executes at the next available raw open, and evaluates expanding HMM forecasts
without full-sample smoothing.

Run from the repository root:

```bash
.venv/bin/python -m pip install -r requirements.txt -r requirements_research_data.txt -r requirements_research_alpha.txt
.venv/bin/python -m pytest -q
.venv/bin/python run_nse_a3_3.py
```

`run_nse_a3_3.py` reuses an existing final receipt if the frozen checksum
matches. `--refresh-reports` regenerates non-performance reporting artifacts and
does not create a second holdout experiment.

Important: this is retrospective fixed-panel research, not a
survivorship-bias-free or historically investable NSE index simulation.
