# DRISHTIQ viva guide

## A. Project understanding

1. **What did you build?** A local equity research and virtual paper-trading application. It connects hash-bound research outputs, a React interface and an account preview with strict data gates.
2. **What problem does it solve?** It makes it possible to inspect how stocks were ranked, how a portfolio was constructed and whether a dated decision has the evidence and permissions needed for a preview.
3. **What are the major components?** OHLCV ingestion, source and identity qualification, return panels, ranking and portfolio research, FastAPI, React/Vite and SQLite account bookkeeping. The C++ replay engine has a separate validation path.
4. **What is the engineering contribution?** Research output, time validity, quote eligibility, account valuation and execution approval are distinct conditions. An expired model result remains inspectable with its original evidence.
5. **Why have a virtual account?** It tests accounting and operational controls without financial exposure. Simulated fills have different execution and liquidity assumptions from an exchange.
6. **Can the evaluator start offline?** Yes. The evaluation launcher binds to loopback, serves compiled assets and uses disposable snapshots of the local account databases. Upstox credentials are unnecessary for the demonstrable path.
7. **What does deployment mean here?** A verified local application release. Current strategy qualification, prospective collection and trading approvals are distinct from shipping an interface.

## B. Quantitative finance

8. **What is a simple return?** For comparable prices, current close divided by previous close, minus one. Corporate actions can invalidate the comparability assumption.
9. **Why use log return?** Logs make compounding additive across periods. Summing log returns and exponentiating minus one recovers cumulative simple return.
10. **What is cross-sectional ranking?** It orders securities against one another on a date. The score can rank opportunities while conveying no absolute expected return.
11. **What is rank IC?** Spearman correlation between the score ranks and forward-return ranks across names on a decision date. We average the correlations across scored dates.
12. **How do you interpret 0.049566?** It is a small positive historical mean IC. The 95% descriptive block interval [−0.00743, +0.10761] crosses zero over 544 dates, so the sign is uncertain.
13. **What is momentum?** Recent cumulative return over a prescribed window. In the Ridge design, 20-session momentum uses 20 full comparable returns and is shifted before decision use.
14. **What is covariance?** Average comovement of centered returns. Positive covariance generally reduces the risk benefit of holding both stocks.
15. **What is portfolio volatility?** The square root of wᵀΣw for the given covariance Σ. Reporting it requires the correct frequency and return units.
16. **Why diversify?** Combining imperfectly correlated assets changes total variance. More names alone cannot guarantee diversification if their exposures are nearly identical.
17. **What is maximum drawdown?** The largest peak-to-trough loss along a wealth series. It requires a defensible valuation path, and we do not report a realized drawdown for the shadow decision.
18. **What is turnover?** Traded notional or weight change on a declared basis. Half the L1 distance including cash is one convention for one-way reallocation. Account-level distance and the S1/S2 target-to-target comparison are separate quantities.
19. **What is a basis point?** One hundredth of a percentage point. The S2 expected active return was about +0.02275 bp per day, an estimate too small and uncertain to infer positive net returns.

## C. Machine learning

20. **What is Ridge regression?** Squared-error regression with an L2 penalty on coefficients. The archived model fits a response based on within-date return percentiles.
21. **Why use regularization?** It reduces sensitivity to noisy or correlated features and can improve out-of-sample stability. The choice trades off bias and variance.
22. **What is overfitting?** Learning patterns that fit past noise and fail to generalize. Multiple exploratory variants increase the risk even if every train/test split is time-ordered.
23. **Why use chronological validation?** It mirrors what data would have been available at a decision. Train-only preprocessing prevents held-out rows from influencing model transformations.
24. **Why not random splits?** Adjacent samples may share underlying returns and corporate or market regimes. Random splits can make a future-related observation influence a model evaluated in the past.
25. **Define leakage.** Any information crossing the decision boundary, such as a future label endpoint, a scaler trained on test rows or a revised source version unavailable at decision time.
26. **How do overlapping labels matter?** Adjacent 20-session horizons share up to 19 daily returns. We require label endpoints inside their folds and use date-level dependence-aware diagnostics.
27. **What is XGBoost?** A tree-boosting implementation that adds regularized trees to improve the objective. Historical mean rank IC was about 0.015749 in the comparable archived study.
28. **Why can complexity lose?** Extra free parameters learn noise, sample size per regime can shrink, and nonlinear patterns may drift. A matched comparison against a simple baseline measures whether the extension helps.
29. **Are the 544 Ridge dates for the frozen file?** The statistic comes from chronological fold models in B4.3. The separate frozen B1 file powers the specific dated inference and is not the pooled historical fold ensemble.

## D. Markowitz and costs

30. **What is MVO?** Select weights by trading expected return against covariance risk under constraints. S2 also uses weight and target-distance regularization.
31. **What is an efficient frontier?** The boundary of portfolios delivering the highest expected return for a given risk, or the lowest risk for a given expected return, under the stated assumptions.
32. **Why shrink covariance?** Sample eigenvalues and correlations are noisy. Shrinking toward a structured target can stabilize estimates and weight selection.
33. **Why are expected returns hard to estimate?** Daily equity means are small compared with observed volatility and are sensitive to time period and universe selection. DRISHTIQ calibrates rank scores conservatively before using mean units.
34. **What constraints apply to the saved S2?** Long-only, 90% equity, 10% cash, 10% maximum stock weight. Fifteen names and 537 joint returns define the saved input basis.
35. **Why compare S1 and S2 on the same covariance?** It isolates the change in weights. S2 had 0.708320% versus 0.803210% S1 estimated daily risk, while its mean estimate was lower.
36. **How do costs change the choice?** Turnover creates fees, spread and possibly impact. Even a small estimated benefit can disappear. Rounded paise fees are an accounting calculation, not a complete execution model.
37. **What is the 20% guard?** A limit on account-to-target distance in the operating preview. Target-to-target distance of 25.332710% is a separate archived comparison. With current NAV unavailable the account cannot be requalified now.

## E. Gaussian HMM

38. **What is an HMM?** A model with a latent Markov state and observations conditional on the state. Here conditional emissions are Gaussian.
39. **What are transition probabilities?** A(i,j) is the probability of switching from state i to j in one step. Every row sums to one.
40. **What does Gaussian emission mean?** Each hidden state assigns a normal likelihood to the observation vector with its own parameters. Pattern shifts can change inferred states.
41. **What is a filtered probability?** P(state at t given observations through t). The forward update multiplies the predicted state probability by its likelihood and normalizes.
42. **Filtered versus smoothed?** Filtering uses observations up to t. Smoothing also uses observations after t, so it cannot be used at the original decision time.
43. **Why was S3 not promoted?** Only 15 of 30 required names met qualification and 374 of 537 risk dates lacked observation basis. Current S3 probabilities and weights are unavailable. Archived estimator sensitivity further limits generalization.
44. **Why need adequate per-state observations?** Few effectively weighted samples make state means and covariances unstable. A model can produce probabilities despite insufficient support for an allocation.

## F. Data and software engineering

45. **How does Upstox V3 connect?** The server requests authorization and uses a WebSocket with Protobuf decoding and instrument keys. Market, provider and receipt times are checked before a mark is eligible.
46. **How are credentials protected?** Provider settings remain server side, upstream logging is suppressed and the evaluation launcher uses disabled settings. The browser sees public status fields.
47. **What happens without fresh quotes?** A missing or stale quote fails eligibility. The account retains known cash, quantity and cost basis, while mark, NAV, unrealized P&L and the trade preview remain unavailable.
48. **How does SQLite isolate activity?** Modes use distinct accounts and ledgers. The evaluation launcher uses a temporary backed-up copy. Legacy order API and write routes are outside the permitted demo boundary.
49. **What is an ISIN?** A security identifier. The economic split may alter traded units on the ex date even if the raw ISIN switches on the record date. Use dated identity and action evidence together.
50. **Why preserve raw and adjusted values separately?** They can encode different share bases. Six HDFCBANK overlaps showed roughly half the official-format prices and double share volume in the provider series.
51. **How does React obtain evidence?** It requests structured JSON from FastAPI and renders status, charts and tables. The production build and API are served from the same local origin.
52. **How do you reproduce research?** Identify the experiment, code, inputs and model hashes. Reproduce with the documented version, chronology and scope. Compare output hashes or numerical tolerances from the receipt.
53. **What did the eight NSE archives resolve?** They restored all 128 missing content positions in the strict pilot. Historical release timing, corrections and cross-date units still need proof.
54. **How many orders exist?** The inspected authorized account has one pre-existing virtual order. The completion rehearsal creates zero new virtual or brokerage orders.

## G. Results and critical evaluation

55. **Did you prove profitable alpha?** No. We built a functional research system and conducted controlled comparisons. The ranking interval crosses zero, the challenger evidence is weak or blocked, and there are zero genuine prospective predictions or outcomes. A defensible inconclusive result prevents promotion on weak evidence.
56. **Why is estimated volatility different from performance?** It is calculated from weights and a covariance estimate. Actual realized risk needs a later observed return series with exposure, valuation and costs.
57. **What would a confidence interval excluding zero show?** Evidence about the specified estimand under its sampling assumptions. It would still require independent data, multiplicity judgment and economic evaluation.
58. **Did volume improve RAMA-X?** The separate exploratory paired result was −0.000420 with p ≈ 0.769 over 723 dates. Strict AX2 fitting stayed blocked before an estimator was called.
59. **What did the X4 replay prove?** A recovered calibration scalar reproduced 9,112 archived forecasts with maximum absolute error 9.49×10⁻²⁰. It did not provide an independent trial of prediction quality.
60. **What is the practical next experiment?** Qualify original source versions, actions and units for a fixed cohort, freeze a single matched comparison on a genuinely fresh period and preregister dependence and cost treatment.
61. **What is your strongest contribution?** A hash-bound decision workflow that shows credible historical work, makes uncertainty visible and withholds an operational result when current prerequisites fail.
62. **What is the biggest limitation?** Missing historical source-version and security/action coverage reduces external validity and blocks the stricter model comparisons. Prospective evidence is still absent.
63. **How do you respond to a Python suite failure?** Name the failing scope, preserve the stack and compare against prior evidence. Separate a diagnostic harness issue from an older candidate or active application issue. Cite the fresh receipt rather than summarizing the whole project as green.

64. **What does DRISHTIQ mean, and why did you choose this project?** Drishti means perspective and Q stands for quantitative research. Markets bring ranking, risk, data-quality and software problems together. We chose to build a platform that exposes those assumptions and withholds a decision when evidence is missing.
65. **Why FastAPI and React?** FastAPI exposes typed service boundaries and runtime validation. React renders reusable research views, while Vite builds static assets for an offline rehearsal backed by the local API.
66. **Why should an evaluator trust the result if older tests still fail?** The current release runs against the active implementation and preserves the older failed counterexamples as research evidence. The reports give exact node-level outcomes and distinguish old file snapshots from verified current state. A passing software gate is evidence about behavior, independent of statistical alpha.
