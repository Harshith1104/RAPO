# B4 — Statistical validation of the predictive pilot

12 prespecified return estimators; 714 common decision dates, approximately 27,034 stock/date keys. Cross-sectional observations are not treated as independent repetitions: uncertainty is computed over date-level metrics. All history is development data; fixed surviving stocks, missing-label selection, retrospective adjustment screening and unverified vintage limit inference.

A moving circular block bootstrap uses seed 42, blocks of ten sessions, 1,000 replications; intervals are descriptive, unadjusted 95% intervals. Intercept-mean HAC uses Bartlett/Newey-West lag ten; two-sided normal-approximation p-values. Holm controls twelve rank-IC comparisons; the three risk tests form a separately disclosed family. These tests do not protect against all prior A3/A3.5 experimentation or researcher's choices of hypotheses.

Ordinary reversal: rank IC **0.0173466**, HAC SE **0.0075518**, unadjusted p **0.02162**, Holm p **0.25941**. Its descriptive bootstrap interval is **[0.002824, 0.032139]**. Reporting the positive unadjusted interval alone would conceal multiplicity; it is **not** confirmed alpha.

Matched HMM MSE differences:

| Pair | Mean HMM minus control MSE | Descriptive 95% block interval |
|---|---:|---|
| HMM2 shrinkage − pooled | +2.0213e−7 | [−8.5497e−7, +1.2341e−6] |
| HMM3 shrinkage − pooled | +2.9247e−7 | [−7.6490e−7, +1.3461e−6] |
| HMM2 momentum − momentum126 | +1.7792e−7 | [−8.7913e−7, +1.2119e−6] |
| HMM2 reversal − reversal3 | +2.0094e−7 | [−8.6032e−7, +1.2382e−6] |

All intervals include no difference. HMM2/HMM3 risk QLIKE is **worse than EWMA**, with positive loss differences whose separate-family Holm p≈0.00431. That is an adverse development finding, not incremental risk evidence for HMM. [HAC/Holm rank tests](outputs/b4/v1/rank_ic_hac_holm.json), [paired MSE intervals](outputs/b4/v1/paired_uncertainty.json), [risk tests](outputs/b4/v1/risk_paired_uncertainty.json).

No financial-return series was simulated; financial alpha t-tests, DSR, probability of backtest overfitting, market-neutral alpha, net profitability and prospective success probabilities are **not estimated**. No decorative statistic is substituted for absent portfolio evidence. Lower forecast MAE or numerical convergence is not a trading promotion criterion. Model-window, volume, crash, portfolio-cost and liquidity robustness tests remain pending.

