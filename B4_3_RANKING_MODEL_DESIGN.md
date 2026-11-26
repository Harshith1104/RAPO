# B4.3 — frozen ranking design and reproduction

Implementation: [research/rama_rank](research/rama_rank). Immutable outputs: [v2](outputs/b4_3/v2/preregistration.json); failed v1 is retained. Fourteen primary target configurations, two internal XGB candidates and three Ridge penalties;15 supervised training fits plus6 HMM fits in v2. The first v1 fold fit5 supervised candidates before insufficient half-year calibration halted it; no comparative v1 score file was published. No post-result model search.

Decision t is pre-open. Every feature is stamped through admitted session t−1. Label = product(1+r) for t,…,t+19 minus1, a20-session analytical previous-close price return, **not a same-close executable trade**. All20 intervals must be admitted. Within-date average-tie percentiles use past-eligible stocks with valid outcome evidence; unknown outcomes remain missing, not zero. Predicted/Top10 membership never uses future-label availability. Minimum15 scored stocks/date and minimum126 distinct historical training/calibration dates are enforced.

Fifteen features: prior1/5/20-session returns;60-session log-return sum with at least50 observations (explicitly a partial-window statistic, not an uninterrupted60-day price return);20/60 volatility; downside risk;60-session beta; market-relative20 return; momentum/volatility cross-sectional ranks; basket20 trend/volatility; breadth and dispersion. No fabricated volume, fundamentals, US macro or retrospective adjusted-price levels. Long-window missingness is explicit; strict20 labels are never imputed.

Each outer2021/2022/2023 fold trains through y−3, validates on y−2, calibrates on y−1, then remains frozen for year y. Every label endpoint must precede the next boundary. Minimum training coverage is257 distinct dates. [Actual splits](outputs/b4_3/v2/walk_forward_splits.csv) record realized gaps and endpoint cutoffs, rather than assuming every calendar day is valid. 2024–2025 are exposed and excluded; pre-freeze2026 is not prospective evidence.

Ridge: median/missing-indicator imputation and scaling fit on training only; penalties1/10/100. XGBRegressor: squared-error percentile objective, CPU histogram trees, seed42/thread1, rate.03, row/column subsampling.8, child20, lambda10, alpha.1; candidates200/depth3 and300/depth4. Earlier validation date-average rank MSE selects parameters. All years selected Ridge100 and XGB200/depth3. No XGBRanker substitution. [Maintained CPU distribution](https://xgboost.readthedocs.io/en/stable/install.html) installed as `xgboost-cpu==3.2.0`; other package versions are recorded in [environment](outputs/b4_3/v2/environment.json).

Calibration uses held-out prior-year predictions: cross-sectional score percentiles centered on.5 → cross-sectionally demeaned20-session price labels, ridge denominator100, then90% shrinkage toward zero active return. Divide by20 as an explicitly approximate daily arithmetic active mean, cap at±.002. Do not interpret this as a full expected-total-return forecast. Rank residual SD and20-session return residual SD are descriptive calibration errors, not success probabilities or calibrated prediction intervals.

## Commands

```bash
cd /home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW
.venv/bin/python -m pip install xgboost-cpu==3.2.0
.venv/bin/python -m pytest tests research paper_trading/tests -q
npm --prefix paper_trading/frontend test
npm --prefix paper_trading/frontend run build
ctest --test-dir hft_engine/build-release --output-on-failure
.venv/bin/python -m uvicorn paper_trading.rama_rank_api:create_app --factory --host 127.0.0.1 --port 8000
# Separate terminal:
npm --prefix paper_trading/frontend run dev
```

Default frontend http://127.0.0.1:5173/strategy proxies to8000. Actual Firefox checks used backend8010 and frontend5174 with `B2_API_TARGET=http://127.0.0.1:8010 … run dev -- --port 5174`. The opt-in API composes the existing RAMA-X/trading application, adds only a GET evidence endpoint and uses existing secure settings; it does not replace B3 auth or execution code.

The executed research order was `sources`, `run`, `risk`, `publish`, `data_audit`, `diagnostics`, `action_sources` under `python -m research.rama_rank.<module>`. Existing outputs reject rerun/overwrite. For numerical reproduction, use an isolated project copy, preserve the sealed v1/v2 elsewhere, and direct the new run to a reviewed unused output version by changing **only the new package's OUT constant**; compare saved predictions/model configurations and package versions. Do not delete/reuse these evidence directories or rerun original HMM/MVO archives. Source capture is unnecessary if the pinned originals/receipt are copied and verified. Startup is not automatic strategy activation.
