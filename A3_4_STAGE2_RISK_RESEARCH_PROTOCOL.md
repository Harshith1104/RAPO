# Frozen risk forecasting protocol

Stage 2 / stage2-risk-v1. Predictive research only; no trades, investment P&L, portfolio, or alpha claim.

Frozen before target evaluation and all historical HMM fits in `outputs/nse_a3_4_stage2/v1/protocol_frozen.json`; SHA256 `fc761ded725d9eb1f40177aee2d2c6d0459031208721d58141bf1bc6774f2203`.

Only 2017–2023 is admitted. Expanding training 2017 through the preceding December; fixed annual refits for evaluation 2021, 2022, 2023. These are development folds, not an untouched external holdout. Exposed 2024–2025 is excluded. Seeds, features, thresholds, priors, iterations and comparisons are in the frozen JSON. No model selection on evaluation losses.

At information close t: variance_1 = r(t+1)^2; variance_5 = mean(r(t+1:t+5)^2); event_1 = r(t+1)<−1%; event_5 = product(1+r(t+1:t+5))−1<−2%. Strict inequalities; require every target return. Variance forecasts are squared decimal daily returns. Five-session variance is the mean of five squared returns; its annualized volatility proxy is sqrt(252×variance). This is NOT intraday realized variance, and NIFTY is a price index, not a total-return index.

Close-t market returns and trailing 21-session variance, plus one-session-lagged VIX, feed HMMs. No smoothed test posteriors. Training labels must finish before refit, evaluation labels before their fold ends. Five-session overlap remains within folds and is addressed with ten-session blocks and HAC(10). No same-year tuning, no alternative thresholds, no GARCH/H3 or optimization restarts.

Primary variance loss: QLIKE log(f)+y/f (valid for zero targets). Primary event loss: Brier. Gaussian zero-mean daily log score and Bernoulli log score are secondary; five-day Gaussian return-density assumptions are not imposed. MAE/RMSE include annualized five-day volatility units.

Exactly 36 paired HMM-minus-baseline tests, global BH adjustment of two-sided HAC p-values, year-stratified circular block percentile intervals (1,999 replicates, block 10; never across years). Variance relative improvement uses nonnegative QLIKE deviance on positive targets, event improvement uses Brier. Gate E requires one variance and one downside target for the SAME HMM, each beating EVERY applicable baseline by ≥1%, q<.05, upper 95% block CI<0 and improvement in ≥2/3 folds; ≥20 event observations pooled and ≥5 in each fold, no failed fit/fallback. This is a deliberately stringent development screen, not proof of tradability.

No report-refresh command refits models; completed runner calls read existing artifacts. Interrupted model runs fail closed at the saved registry. Validation and output hashes are versioned independently of old phases.
