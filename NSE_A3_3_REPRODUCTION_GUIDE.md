# Phase A3.3 reproduction guide

## Environment

Run from the repository root with the existing virtual environment:

```bash
.venv/bin/python -m pip install -r requirements.txt -r requirements_research_data.txt -r requirements_research_alpha.txt
.venv/bin/python -m pytest -q
```

The data manifest must be `FREE_NSE_DATA_MANIFEST.json`, and its normalized
Parquet paths must remain accessible. The recorded manifest SHA-256 is
`61d987c61d278e03f32aec9f94d7da936c06a4efdee466b9635bee25664ae10b`.

## Research run

```bash
.venv/bin/python run_nse_a3_3.py
```

The frozen protocol is `research/nse_alpha/configs/frozen_v1.json`. If the final
receipt already exists and its checksum matches, the command reads the archived
final summary instead of claiming a new holdout experiment. To regenerate only
benchmark rows, allocations, and development reporting:

```bash
.venv/bin/python run_nse_a3_3.py --refresh-reports
```

## Main outputs

- `final_summary.csv`: final metrics and NIFTY price-index row.
- `final_portfolio_nav.parquet`, `final_strategy_returns.parquet`, and
  `final_gross_returns.parquet`: daily performance.
- `final_holdings.parquet` and `final_target_allocations.parquet`: realized and
  requested weights.
- `final_trade_cost_ledger.csv`: direction-specific trade and fee records.
- `regime_probabilities_hmm_{2,3}.csv`: causal next-session forecasts.
- `hmm_*_refit_log.csv`, state statistics, and transitions: model audit trail.
- signal Parquets: complete cross-sectional ranks.
- validation candidate tables and development walk-forward folds.
- final ablation, cost sensitivity, regime-return tables, and boundary chart.

Randomness uses seed `20250303`. This directory is not a Git worktree, so the
receipt records `not-a-git-worktree`; reproducibility instead relies on the
frozen configuration, manifest hash, source-file provenance hashes, and exported
artifacts. Exact library versions are archived in
`outputs/nse_a3_3/environment_versions.json`.

## Interpretation constraints

Do not redistribute the source dataset on a website. Its recorded permission is
personal, non-commercial, and educational research with attribution. Do not
claim point-in-time index membership, survivorship-free results, exact
historical fee reconstruction, guaranteed next-open fills, or HMM alpha. The
NIFTY benchmark is a price-index series and is not dividend-equivalent to the
adjusted equity portfolios.
