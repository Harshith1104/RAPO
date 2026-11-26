# B4.3 — paper-method audit and NSE adaptation

This is an independent, reduced-input methodological adaptation, **not a numerical US replication**. SSRN returned HTTP403; the full primary paper was unavailable. No claim of reading that full text is made. The authors' README and relevant source files were inspected at commit `5dd7ab2889efdf646c573acf97d62e242b4f6818`, with original bytes and SHA-256 receipts retained in [source review](outputs/b4_3/v1/source_review/receipts.json). Author code was not executed or imported. No repository license was identified; our implementation is separate, and public accessibility is not a grant to redistribute Bloomberg inputs.

## Directly verified methods

The primary [author repository](https://github.com/carlospascualmiralles/Market-Regimes-Machine-Learning) supplies the following. “Code” is distinguished from unavailable paper text; code behavior is not proof that the paper's experiments were executed exactly this way.

| Item | Author code / README | B4.3 classification |
|---|---|---|
| Universe | Fixed literal list of206 large US stocks; historical selection rule not demonstrated | Adapted:36 of40 fixed surviving NSE stocks |
| Period | 2005–2025 | Adapted:2017–2023 only |
| Splits | Train2005–2018, validation2019–2020, test2021–2025 | Adapted: three purged chronological development folds |
| Historical eligibility | Existing files and complete feature/forward-label rows | Not independently verifiable; future labels never determine our predicted universe |
| Price convention | README requires adjusted OHLCV | Adapted: hash-screened analytical price-return intervals; not certified total returns |
| Stock features | Returns1/2/5/10/20/60/120/252, moving-average relatives, volatility, ATR, MACD, RSI, stochastic, WilliamsR, volume | Adapted:15 return/risk/cross-sectional features |
| Market features | SPY returns/volatility, VIX changes, stock beta/correlation/relative strength | Adapted: eligible-stock basket proxy, not an investable NSE index |
| Cross assets | Bond, dollar, gold, oil return features | Omitted: qualified inputs unavailable |
| Fundamentals | Market cap, PE, PB, ROE, debt/equity; backward date joins, forward fill and same-date median imputation | Omitted: publication-lag/vintage evidence unavailable |
| Target | Close(t+20)/Close(t)−1 | Reproduced20-session compounding; previous-close analytical anchor with one-session feature delay |
| Percentile | Within-date average-tie percentile ranks | Faithfully reproduced |
| Objective | XGBRegressor `reg:squarederror`, not XGBRanker | Faithfully reproduced |
| Parameters | 600trees, depth4, rate.03, row/column sampling.8, minimum child10, lambda2 | Adapted:200/300trees, depth3/4, child20, lambda10, alpha.1, one CPU thread |
| Seeds | Seven models, seeds1/10/42/123/500/999/2025, averaged predictions | Adapted: fixed42; no ensemble search |
| Selection | Baseline fits seven seeds; validation predictions calculated; no baseline hyperparameter search shown | Adapted: two XGB and three Ridge candidates, earlier validation only |
| Missingness | Nonfinite replaced; complete model/forward-label rows required | Adapted: training-only Ridge imputation, XGB native missing handling; strict labels remain missing |
| Formation | First available trading date monthly | Reproduced calendar rule; skip unsupported dates, no later replacement execution |
| Portfolio | Equal-weight highest10, bottom20 comparison | Adapted:.09 per top stock/.10 cash; bottom10 diagnostic for smaller universe |
| Execution | Baseline averages20-day forward closes, rather than verified subsequent share fills | Not reproduced as executable P&L |
| Costs | Separate script uses turnover and0/5/10/25/50bp scenarios | Adapted: theoretical turnover penalty only; actual financial metrics unavailable |
| Benchmark | Adjusted SPY; periodic risk-free.04,12 annual periods | Omitted financial benchmark; same-basis ranking controls and universe targets retained |
| Inference | Monthly spread/IC t-tests; code also pooled Pearson and mismatched score/return R² | Adapted: date-level dependence-aware comparisons; no pooled IID stock-date tests |
| HMM features | Six market variables including VIX/yield spread | Adapted: market return, log volatility, dispersion |
| HMM specification | Expanding four-state full-Gaussian, refit every20, minimum500; endpoint Viterbi decoding | Adapted: annual2/3-state diagonal Gaussian, causal filtering, support checks |
| Regime variants | README describes direct extensions; separate complete regime-specific forecasting scripts not present in inspected tree | Unavailable details, not invented |
| Optimization | Historical regime covariance, diagonal shrinkage; standardized score scaled.02;25% cap; equal-weight solver fallback | Adapted: training-calibrated returns,10% cap, pooled mixture covariance; failures emit no target |

The README reports that regime/optimization additions did not beat simple Top10. Exact causal reasons cannot be established without full paper/data; a plausible failure mode is estimation error, not a demonstrated explanation. The task-provided34.24% CAGR/1.279 Sharpe/13.55% alpha were **not independently reproduced or verified**. Fixed membership, unpublished input vintages, forward-label deletion, unpurged boundaries and close-to-close pseudo-execution are important audit concerns in the public workflow, not accusations about unavailable paper text.

## Supporting methods

The [RFS article](https://academic.oup.com/rfs/article/39/10/3035/8524346) was accessible through web-rendered main-method sections, although local HTTP capture returned403. It develops dynamic, friction-aware allocation and an implementable frontier; signal persistence, inherited positions, investor size and market impact matter. Its multiperiod and direct portfolio-learning methods are substantially more elaborate than an L1 target-distance penalty. We adopt only that smaller motivation, **not its complete method or net performance claims**.

The full14-page [publisher MVF PDF](https://jurnal.uinsu.ac.id/index.php/zero/article/download/29447/12976) was inspected. It uses40 persistent LQ45 stocks, weekly2014–2025 prices, training through2021/test2022–2025; RF500/depth20 with5/10/15/20 lag trials; rolling235-week two-state HMM, next-state transition probabilities and60% switching; weekly long-only allocation,400-week covariance,0.15% one-way costs and1,000 return resamples. Equation2 rewards a signed error, while section2.6 describes absolute errors. Test-window selection, unverified adjusted-price/dividend semantics, IID resampling and omitted impact limit inference. Tables disagree on95/5 versus96/5 and some returns. Its291.96% claim is not our target. We omit RF and use only a separately labeled conservative forecast-uncertainty penalty.

| Component | US code | Indonesian paper | Our measured experiment |
|---|---|---|---|
| Prediction | Percentile regression | Weekly RF | NSE percentile regression + simple controls |
| Allocation | Monthly equal Top10 | Weekly MVF/regime exposure | Monthly targets; explicit cash/caps |
| HMM | No improvement reported | Improvement claimed | Two matched covariance gates both fail |
| Financial evidence | Authors' backtest | Authors' backtest | **Not estimable**; no historical fills |

New project contribution: strict contiguous labels, independent prediction/label/execution masks, purging, held-out score-to-return calibration, pooled within-plus-between-state risk, matched controls, immutable outputs and read-only browser evidence. No claim of globally novel finance theory.
