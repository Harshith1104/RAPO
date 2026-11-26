# B4.4 — arithmetic reproduced; historical information quality unresolved

[Executed leakage/model-reload checks](outputs/b4_4/v1/leakage.json) independently multiply all20 future intervals for30,682 supported labels, check endpoint index difference19, enforce information date<decision, and verify train-label-end<validation-start<calibration-start<outer-start with complete label purging. No additional embargo is needed for a pure forward chronological split once the entire20-session training label is purged; this does not address source vintage. Saved training-only imputation/scaling and both saved model predictions reproduce to1e−9 tolerance, without refits. Same-day/future timestamp attacks are rejected; future-return perturbations leave prior production features unchanged.

Feature inventory (all end at decision−1 on the admitted NSE session clock):

| Features | Inputs/window and missingness |
|---|---|
| ret1/ret5/momentum20 | Prior screened return;5/20 full intervals, compounding |
| logsum60 | Sum of log returns over60 slots,≥50; not a complete60-day holding return |
| vol20/vol60 | Sample SD,≥15/20 and≥50/60 |
| downside20 | RMS negative return,≥15/20 |
| beta60 | Trailing stock/basket covariance and basket variance,≥50/60; basket includes stock |
| relative20 | Complete stock20 return minus basket20 return |
| momentum_rank/volatility_rank | Same-information-date cross-sectional ranks |
| market20/market_vol20 | Eligible-count-qualified basket,20 complete observations |
| breadth/dispersion | Same-information-date screened cross-section |

Eligibility requires≥126 observations within189 historical slots, latest return/momentum/risk present. Ridge imputation/scaling is training-only; XGB uses native missing handling. Labels use a separately outcome-qualified cross-section; missing outcomes never remove already saved forecasts. A positive mean IC is equal-date aggregation, not pooled stock-date correlation; alternative observation-weighted mean is exported, not substituted.

Important unresolved limitations: the universe is selected from surviving stocks; cross-sectional transforms use that retrospective fixed panel, not a reconstructed historical membership list. Action masks and source snapshots are retrospective; delayed bars do not authenticate actual publication timestamps or revisions. The arithmetic prefix test cannot detect those data-generation biases. Consequently **no claim of fully point-in-time data or universal absence of leakage** is made. One calendar session of delay is a convention, not independently established historical availability. Source screening excludes invalid/action intervals rather than creating dividend-inclusive total returns.

[Data blocker matrix](outputs/b4_4/v1/data_blockers.json) distinguishes four excluded ISIN chains, HDFCBANK approximate half-scale2023 prices, RELIANCE bonus/rights/demerger, and missing2017-10-19/2018-11-07 provider sessions. No deterministic inverse-price or symbol-only splice is justified. Zero execution observations are certified/recovered; original price/reference hashes stay fixed.

Clean-subset attempt was predeclared as ICICIBANK/INFY/TCS,2023-01-02 through2023-03-31, not selected on returns. Each has62 calendar slots and no missing recorded close. ICICIBANK/INFY have no screened invalid interval or known metadata action in that window; TCS has a January16 dividend and invalid January16/17 returns. The two apparently clean securities are **internally plausible execution candidates**, but provider units/complete absence of omitted actions and vintage remain unverified. The audit cannot conclude they are fit for a defensible share/entitlement simulation solely from clean OHLC. Require provider adjustment policy plus independent interval action coverage and execution/publication convention; no portfolio P&L is invented. [Exact checks](outputs/b4_4/v1/clean_subset_checks.json).

[Independent HMM filtering](outputs/b4_4/v1/hmm_independent_filter.json), using saved emissions/transitions/scalers and explicit Gaussian recursion, matches six saved models within3.22e−15. Reconstructed within-plus-between covariance mixtures match≤8.68e−19. State probabilities and transition rows normalize; annual parameters end before outer decisions; sparse-state support is enforced. No new HMM fit occurred. HMM risk, return and residual-error forecasts remain different targets.

All438 accepted target snapshots reproduce their plain-covariance risk within9.89e−17; cash/caps/PSD hold. The20-session active mean divided by20 and residual SD divided by20 are approximations—not established daily return innovations. Fixed90% minimum exposure prevents uncertainty from sending the portfolio to cash. A .9 primary turnover bound is practically nonbinding at90% stock exposure; the.2 sensitivity is distinct. Requiring three-state support for the common risk sample unnecessarily discards some usable two-state dates; this narrows evidence, not evidence of wrong loss arithmetic. No new risk strategy search or financial superiority claim is warranted.

Fidelity: source inspection confirms XGBRegressor/squared-error percentile target, not XGBRanker. [Pinned author code](https://github.com/carlospascualmiralles/Market-Regimes-Machine-Learning) uses different market/features/years/seeds, adjusted Bloomberg data, monthly Top10. Our source-input/regularization/delay/cash adaptations are intentional; exact US performance and unavailable primary full text are not verifiable. Monthly actual targets respect the first admitted session; the UI's first available scored date may be later and is a historical ranking view, not an executed rebalance. Verdict: feasible core mechanisms reproduced, substantial adaptation, exact numerical replication incomplete—not falsely identical.
