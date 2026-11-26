# B4 — Executed HMM predictive research

**Exploratory development diagnostics, not trading alpha.** New B4-only fits; archived/production HMM models are not overwritten.

Protocol frozen before comparisons: [protocol](outputs/b4/v1/frozen_protocol.json). Twelve return specifications, six annual HMM fits; seed 42, two and three Gaussian diagonal states, maximum 300 EM iterations, at least 500 complete training observations and 50 state soft mass. Prior negative HMM findings are not reclassified.

Features: admitted-stock market-proxy return, log trailing 20-session volatility, cross-sectional dispersion (at least 30 stocks). This is a survivor-universe proxy, not NIFTY. Training scaler and EM use only the preceding years; separate complete sequences avoid inventing transitions across missing training rows. Fits freeze within each 2021/2022/2023 development fold. Filtering is causal on the explicit calendar; missing emissions marginalize/propagate. No smoothed posterior is used for predictions.

At decision session t, information ends t−1; the predicted daily return is t+1. Posterior at t−1 is propagated **twice** through the transition matrix. Calibration labels end within training; the last two feature sessions are purged from completed-label calibration. State moments shrink toward pooled stock moments with 126 prior observations. States order by training volatility-feature mean, never automatic bull/bear naming. Retrospective publication uncertainty remains.

| Fold | States | Fit iterations | Minimum soft state mass | Status |
|---|---:|---:|---:|---|
| 2021 | 2 | 13 | 199.6 | Numerically converged |
| 2021 | 3 | 62 | 162.1 | Numerically converged |
| 2022 | 2 | 22 | 310.9 | Numerically converged |
| 2022 | 3 | 137 | 65.9 | Numerically converged |
| 2023 | 2 | 18 | 613.5 | Numerically converged |
| 2023 | 3 | 21 | 82.0 | Numerically converged |

Detailed means/covariances, transition matrices, scaling, sequence lengths, convergence histories, entropy and warnings: [HMM diagnostics](outputs/b4/v1/hmm_diagnostics.json). Six filtered-probability CSVs are retained under the same directory, one per state count/fold. Their parameter cutoff must be respected: a prior-year posterior recomputed under that fold's fit is a **training diagnostic**, not an earlier tradable forecast. Only the fold's out-of-training predictions are scored.

## Results on identical prediction observations

All twelve models share **714 decision dates**, 27,034 date/security keys, **324,408 matched model predictions**. Generated pre-intersection forecasts: 334,861. Ordinary reversal mean rank IC **0.01735**; pooled-shrinkage **−0.00157**; HMM2 shrinkage **−0.01387**; HMM3 shrinkage **−0.01437**. HMM2 momentum **−0.01443** versus matched non-HMM momentum **−0.00710**. HMM2 reversal **−0.00312** versus reversal **0.01735**.

The HMM return mixtures are experimental conditional-moment baselines, not proof that state probabilities can discover alpha. Incremental MSE differences are positive (worse) for each HMM pair but descriptive bootstrap intervals include zero. Three-state fits have lower minority support in some folds; numerical convergence alone does not imply stable economic states. No broad window/normalization search was conducted; these remain unperformed robustness checks, not hidden successes.

## Risk comparison

For 732 matched dates, mean QLIKE (lower is better): historical **−8.45170**, EWMA **−8.57606**, HMM2 **−8.47865**, HMM3 **−8.49920**. HMM2 minus EWMA: **+0.09741**, 95% block interval **[0.03275, 0.16466]**; HMM3 minus EWMA: **+0.07686**, interval **[0.02644, 0.12932]**. Both are worse than EWMA in this development sample; corrected risk-comparison p-values are approximately 0.00431. No HMM incremental-value promotion.

Squared returns are noisy variance proxies, not observed latent volatility. This is a simple survivor-basket risk test, not a portfolio drawdown-protection experiment. [Risk uncertainty](outputs/b4/v1/risk_paired_uncertainty.json).

