# BTP — removal of look-ahead bias from historical evaluation

## What was wrong

The original `main.py` called `train_hmm(features, ...)` and estimated all
regime-specific Markowitz portfolios on the **complete historical sample**.
`predict_proba` also smoothed probabilities over that sample. The previous
`outputs/performance_metrics.csv` and `outputs/strategy_comparison.png` are
**exploratory, in-sample artifacts**, not out-of-sample evidence. A one-day
weight shift did **not** remove the future information already in the weights.

## What was changed

- `main.py` is now the **genuine out-of-sample walk-forward** entry point.
- The original script is preserved as `legacy_in_sample_main.py` for comparison.
- `src/walk_forward.py` implements strictly chronological rolling validation:
  1. Training begins in 2015 and stops at the most recent training cutoff.
  2. A StandardScaler and separate 2-state/3-state Gaussian HMMs are fitted
     using *training-only* features.
  3. Regime labels, conditional means and covariance, and constrained
     Markowitz portfolios use *training-only* samples.
  4. For each unseen day, regime probabilities use the **forward filter**
     `P(z_t | observations <= t)`; they never use forward-backward smoothing
     on held-out data.
  5. A weight decision made at close `t` is invested over the `t` to `t+1`
     return. A 5% no-trade band and 0.1% turnover costs are applied.
  6. The system trains again after each 126 unseen trading days by default.
  7. The benchmark portfolio starting with 50% of each asset is treated as
     **buy-and-hold** and is compared over the *same* unseen dates.
- `src/hmm_model.py` accepts optional speed settings; other original scripts
  continue working with the previous defaults.
- `tests/test_walk_forward.py` checks chronology and invariance to changes
  in subsequent prices, using a synthetic HMM double.
- There is **no full-sample quantile clipping** in the new backtest pipeline.
  Importantly, extreme test-day returns are not dropped because of their
  realized magnitude.

## Run on your Windows PC (VS Code terminal)

Use the Python environment that already runs your HMM project:

```powershell
# If needed, install packages in your environment
pip install -r requirements.txt

# No network needed: uses your included price_cache.csv (through 29 May 2026)
python main.py

# Optional: more frequent retraining (slower)
python main.py --retrain-every 63 --initializations 3 --max-iterations 250

# Optional: refresh prices using Yahoo Finance, bounded by src/config.py
python main.py --data-source download

# Run chronology/unit tests
python -m unittest discover -s tests -v
```

**Normal configuration:** training through 31 Dec 2017, first unseen test
trading day in Jan 2018, then expanding training with roughly six-month
(126-trading-day) OOS windows. The newest cached observation is 29 May 2026.
All retraining, including fold boundary decisions, uses only information
available up to the close when that decision was made.

## New files after running

`outputs/walk_forward/` will contain:

- `oos_performance_metrics.csv`
- `oos_growth_comparison.png`
- `oos_growth_curves.csv`
- `oos_daily_log_returns.csv`
- `oos_weights_2_state.csv` and `oos_weights_3_state.csv`
- `oos_filtered_probs_2_state.csv` and `oos_filtered_probs_3_state.csv`
- `walk_forward_folds.csv`: documented train/test boundaries for audit.

**DO NOT** copy numbers from the old
`outputs/performance_metrics.csv` into the walk-forward results slide.
The old graph and spreadsheet have not been recalculated. Replace them
only with the new `outputs/walk_forward/` results from a completed real run.

## PPT change (page 9)

Replace the previous 2015–2026 in-sample table with the genuine OOS table.
Use the new chart and specify the exact OOS evaluation dates from the run.

Suggested methodology box:

> **Bias mitigation:** An expanding-window walk-forward backtest trains each
> HMM, scaler, and regime-specific Markowitz optimizer only on data available
> before each test block. Predictions for unseen dates use filtered regime
> probabilities and lagged execution weights, with transaction costs.

Suggested remaining limitations box:

> **Limitations:** Results are historical out-of-sample simulations, not
> guaranteed future returns. They depend on data quality, model assumptions,
> execution costs and chosen retraining settings. Comparing/selecting models
> after inspecting the same OOS results may introduce model-selection bias;
> live or a separate untouched final test is still needed.

## What was NOT changed

- `future_6_month_forecast.py` and your June–Dec 2026 simulation charts.
  Training through May 2026 to forecast June onward is a different task
  and is not inherently historical look-ahead, provided June onward prices
  are never included in training.
- Old exploratory results are retained to prevent data loss, but they must
  never be relabeled as genuine OOS performance.

## Verification note

The Python modules were syntax-checked, and the three supplied automated
chronology tests passed in the authoring environment using a controlled HMM
stub. The authoring environment does not have a working `hmmlearn` package
and cannot reach package repositories, so it could **not** run the real HMM
fits/recalculate new OOS metrics. Run `python main.py` in your installed
Windows environment and use **only** its generated CSV/PNG for your PPT.
