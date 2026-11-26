# DRISHTIQ
## NSE Quantitative Research & Virtual Portfolio Platform

Bachelor of Technology • Final-year project report  
RV Harshith • S20240010203  
P Bharan Raj • S20240010176  
Hari Vamsi • S20240010008  
Department of Computer Science and Engineering • [Institution]  
Project guide • Dr. Jahnabi Chakravarty  
Academic year • [Official academic year]  
Evaluation • 26 November 2026

### Institutional front matter

[Insert the institution's official certificate and declaration only if required. Obtain the actual signatures and approved wording before submission.]

### Acknowledgement

[Replace this paragraph with acknowledgements approved by the student author(s) and verified by the project team.]

### Abstract

DRISHTIQ combines a local market research interface, chronological equity-ranking experiments, risk estimation, theoretical portfolio construction and a virtual account. It evaluates the quality of a decision separately from whether the underlying data and account state permit a preview. A frozen Ridge artifact supports archived RAMA-Rank inference. An earlier walk-forward Ridge study reported mean Spearman rank IC of 0.049566 over 544 scored dates, with a 95% block interval crossing zero. On a separate dated 15-stock shadow decision, a constrained mean–variance allocation had lower model-estimated daily volatility than the rank portfolio under the same covariance. The Gaussian regime-conditioned alternative remained blocked by observation coverage. Exploratory RAMA-X volume tests showed no clear increment. Subsequent recovery of 128 missing exchange-format rows closed the strict AX2 content gap, while point-in-time and unit qualification still prevented fitting. DRISHTIQ is the renamed project identity of the platform previously referred to as NSE QuantLab in earlier development and archived research records. The application presents these outcomes alongside explicit date, source, quote and approval status. The evaluation release runs locally from production assets and stored research, using a disposable account snapshot and a preview-only interface.

**Keywords** • NSE equities, Ridge regression, rank information coefficient, covariance shrinkage, Gaussian hidden Markov model, paper trading, provenance.

## Table of contents

1. Introduction • 2. Problem statement • 3. Objectives • 4. Literature review • 5. System requirements • 6. Methodology • 7. System architecture • 8. Data acquisition and preprocessing • 9. Quantitative model design • 10. Software implementation • 11. Experimental results • 12. Testing and validation • 13. Limitations • 14. Future scope • 15. Conclusion • References • Appendices

### List of figures

1. Architecture of the evaluation composition. 2. DRISHTIQ dashboard. 3. Strategy Lab. 4. Saved targets and allocation risk. 5. Portfolio preview and readiness. 6. Archived HMM probabilities. 7. Archived RAMA-X comparison.

### List of tables

1. Functional and quality requirements. 2. Layer responsibilities. 3. Experimental evidence and limitations. 4. Completion verification.

### Abbreviations and notation

NSE • National Stock Exchange of India. EQ • Common equity series. OHLCV • Open, high, low, close and volume. ISIN • International Securities Identification Number. PIT • Point in time. IC • Information coefficient. HAC • Heteroskedasticity and autocorrelation consistent. HMM • Hidden Markov model. MVO • Mean–variance optimization. NAV • Net asset value. HHI • Herfindahl–Hirschman Index. bp • 0.01 percentage point. P is price, r is simple return, w is equity weight, μ is expected daily active return and Σ is the covariance estimate.

# 1. Introduction

Predicting whether each stock will rise is a different question from ranking a day's eligible stocks by future performance. A ranking can have positive relative predictive quality while the market declines or the best-scoring stocks are too expensive to trade. The project therefore separates stock ordering, portfolio allocation and account operations. A useful research terminal has to make the source and date of an observation, the model's output unit and any missing execution prerequisite visible.

Equity data management is part of the scientific problem. A security can trade across special sessions, change its ISIN or undergo a split that changes raw price and share-count units. A dataset retrieved today can contain corrected versions unavailable to a historical decision. An apparently good backtest may reflect these issues, leakage across adjacent statistical folds or the use of a survivor universe.

Correlation, volatility and market states matter when a ranking is converted into weights. This work tests an ordinary covariance-based allocation and studies an HMM alternative. Its engineering objective is to build and verify a research and paper-account system whose claims are traceable to actual evidence.

# 2. Problem statement

DRISHTIQ addresses the reproducible transformation of time-stamped market facts into research signals, allocations and safely qualified portfolio previews. It needs to show what happened in a dated experiment even when there is no current tradable market observation. Its current demonstration uses the same application components and pinned sources as the research workspace.

# 3. Objectives

Quantify cross-sectional rank quality with chronological tests. Compare portfolio targets under shared assumptions. Show the same archived evidence through a usable terminal, and enforce explicit freshness, provenance and permission controls at preview time.

# 4. Literature review

Markowitz [1] formulates portfolio selection as a trade-off between expectation and variance. In estimated portfolios small input changes can dominate the optimum. Ledoit and Wolf [2] use shrinkage to improve conditioning of covariance estimates. DRISHTIQ applies these ideas to a restricted long-only equity budget and reports comparable risk for matched portfolios under one covariance.

Hoerl and Kennard [3] describe Ridge regularization, which penalizes the size of coefficients. Gu, Kelly and Xiu [4] compare machine-learning methods for asset pricing and motivate disciplined out-of-sample comparisons. Chen and Guestrin [5] present XGBoost, an efficient implementation of tree boosting. These methods inform the baseline and challenger designs. The local NSE equity research results are specific to the data, observations and experiment definitions in this project.

Rabiner [6] describes the forward recursion for hidden Markov models. The HMM research uses Gaussian emissions and filters the latent state using only available observations. Politis and Romano [7] address dependent observations through resampling. The runs here use their own recorded block-bootstrap and HAC settings. The exploratory paired comparison measures differences on matching dates, preserving a common sample. We distinguish those statistics from return after spread, trading fees, slippage, borrow requirements or market impact.

# 5. System requirements

| Requirement | Implementation criterion |
| --- | --- |
| Historical data and ranking | Preserve source, identity, date and basis. Screen returns and generate causal cross-sectional features |
| Portfolio and risk | Compare a rank target and a capped long-only optimizer on the same estimated risk basis |
| Regime research | Display genuine archived filtered probabilities with scope and qualify inputs before current inference |
| Account monitoring | Show cash and holdings independently of mark eligibility. Withhold NAV if any mark fails |
| Local security | Bind to loopback. Keep credentials server side. Require intended permission and session for actions |
| Repeatability | Match file hashes, freeze experiment specifications and record exact test commands and outcomes |

Table 1. Functional and quality requirements.

# 6. Methodology

### Returns and features

For a comparable admitted pair of closes, r(i,t) = P(i,t)/P(i,t−1) − 1. The corresponding log return is log(1 + r(i,t)). Cumulative simple return is the product of (1 + r) across the interval minus one. The feature set includes one-day and five-day returns, 20-day momentum, a 60-day log-return sum, 20- and 60-day volatility, downside risk, beta, relative momentum, percentile ranks, market momentum and volatility, market breadth and cross-sectional dispersion. Inputs are shifted one scheduled session. Eligibility uses past coverage only. A 20-session label needs all 20 consecutive admitted intervals and at least 15 eligible labels on the date. The fitted response is the within-date percentile of that return.

# 7. System architecture

![Figure 1. Architecture of the evaluation composition.](figures/architecture.png)

| Layer | Repository implementation | Responsibility |
| --- | --- | --- |
| Collection | paper_trading/upstox_v3 and research_data/free_sources | V3 provider integration and historical archive facts |
| Admission | research/nse_direct_a35 and research/rama_x_ax2 | Price basis, calendar, quality and PIT gates |
| Research | research/rama_rank and RAMA live qualification packages | Causal inputs, fitted reference, risk and challenger evaluation |
| Serving | paper_trading/strategy_terminal_api.py | Hash-checked targets, provider state, account marks, archived research |
| Account | paper_trading/engine.py and b3_account.py | Local SQLite cash, positions, order and journal state |
| Presentation | paper_trading/frontend/src | React dashboards, charts and explicit preview actions |

Table 2. Actual layer responsibilities.

Two data paths meet at the API. The historical path screens archived bars, builds features and binds exported results to sources. The market path authorizes an Upstox V3 WebSocket, decodes Protobuf and applies timestamp and identity checks before price eligibility. The saved strategy workspace uses an explicitly bounded provider check in its ordinary composition. The evaluation wrapper disables provider access and quote WebSockets, serves local production assets and permits only the dedicated preview POST. C++ replay is a verified research component with its own test suite and operates outside the web request path.

# 8. Data acquisition and preprocessing

The historical source store keeps raw exchange-derived EQ facts distinct from adjusted reference panels and admitted exploratory returns. Market date belongs to the observation. Publication or observation timestamp belongs to the version that a decision could have seen. Admission requires completion, supported historical availability, source integrity, identity, correction scope and price/volume conventions. A modern copy of a historical bhavcopy establishes the values it contains. It lacks the release and revision evidence needed for historical availability unless supported independently.

The strict AX2 pilot covers 16 predetermined survivor securities and 1,733 scheduled sessions in 2017–2023. Earlier annual files held 27,600 positions. Eight staged special-session archives contributed 128 positions to a separate 27,728-row fact panel. Twelve overlapping provider rows matched raw OHLC and volume. Six HDFCBANK rows showed roughly half the raw price and exactly double the raw volume in the provider record. Both sources are retained with explicit scope. The official-format volume is number of shares. Splices across inconsistent units or changed share classes are inadmissible.

Dated split notices distinguish economic ex dates from record dates and raw ISIN switches. BRITANNIA and HDFCBANK split 2-for-1. EICHERMOT, JSWSTEEL and TATASTEEL split 10-for-1 in the studied interval. The local corporate-action table contains useful positive facts, while 63 of its 150 pilot observations have action ISINs that differ from contemporaneous quote rows. Treating those action ISINs as the dated security master would conflate distinct evidence. Missing, broken-basis and excluded intervals remain unavailable. The fixed cohort limits generalization to the full historical exchange population.

# 9. Quantitative model design

### Ridge and comparative evaluation

With transformed feature matrix X, target vector y, intercept a and coefficient vector β, Ridge minimizes ||y − a1 − Xβ||² + λ||β||². Preprocessing is fitted on training rows and uses median imputation, missingness indicators and standardization in the documented pipeline. The fitted intercept is unpenalized. The prediction is an ordering score. A training date and its full label endpoint must precede the validation boundary. Chronological folds reserve later observations for evaluation. Archived checks include fold breakdowns, paired comparisons, HAC and block intervals to address dependence induced by overlapping labels.

For date t, IC(t) is Spearman correlation between forecast scores and forward returns across its eligible names. Ties receive average ranks. Mean IC averages date-level coefficients, giving each scored date equal weight. The B4.3 historical walk-forward result uses its fold models. The preserved B1 inference artifact is one frozen checkpoint. A separate bounded review accepted candidate 9’s snapshot and receipt semantics within its tested scope. Candidate 9 remains unregistered, unapproved and inactive.

### Covariance, calibration and optimization

Ledoit–Wolf operates on the matrix of joint finite returns. Its covariance has the form (1−δ)S + δT, with sample covariance S, scaled identity target T and estimated shrinkage δ. The Ridge-to-mean map was calibrated on held-out active-price-return pairs, shrunk, converted from 20 sessions to daily units using division by 20 and clipped. That conversion is first-order. Portfolio model volatility is sqrt(wᵀΣw). S2 minimizes 10·wᵀΣw − μᵀw + 0.02·||w − wₐ||² + 0.0001·T(w,w₀). The anchor wₐ is the retained capped minimum-variance portfolio. T is half the total absolute change including cash and w₀ is the all-cash research reference. The fixed 90% equity budget makes T equal to 0.9 for this all-cash reference. Earlier cost-aware simulations use prior theoretical targets, where turnover can vary. A separate account preview estimates actual hypothetical fees and applies admission guards. The solver retains 90% equity, 10% cash, nonnegative weights and a 10% stock cap. The S1 comparator divides 90% equally among the top ten.

The preview is another calculation. Gross orders would use whole shares, available cash and fee estimates only after eligible current marks and account checks. A fee in integer paise is rounded up from notional × fee-bp/10,000. Allocation distance and concentration are evaluated before a proposal. Target-to-target reallocation and an account-distance guard answer different questions. Neither represents actual fills.

### Gaussian HMM and RAMA-X

For state j and observation x(t), filtered p(t,j) is proportional to the Gaussian likelihood f(j,x(t)) times the sum of p(t−1,i)A(i,j) over previous states i. Normalize to sum to one. A is the state transition matrix. A smoothed probability additionally uses later observations and is inappropriate for a decision-time feature. For predicted regime weights q and component means μ(j), mixture covariance averages Σ(j) plus (μ(j)−μ)(μ(j)−μ)ᵀ within each component, where μ is the mixture mean. This produces an estimable proposal only if observation scope and model validation pass.

The exploratory volume study compares a matched Ridge baseline and volume extension. The strict AX2 version fixes a log-volume surprise as log(v(t)) minus the median of the prior 20 log volumes, shifts it for the next decision and requires 21 compatible slots. It produced no fits. X4 is a separate archived residual-expert and reliability-gate experiment with a different target and evidence contract. Its reconstructed historical outputs establish arithmetic reproducibility.

# 10. Software implementation

The native React UI exposes the dashboard, markets, Strategy Lab, Live Strategies, portfolio and virtual order history. The terminal joins trustworthy stored research and a local virtual account projection. Dates and source warnings accompany the target. Cached evidence or a provider snapshot cannot turn an expired target into a new decision. When a holding lacks an eligible quote, current marked NAV and P&L are unavailable even with known cost basis. The evaluation build applies DRISHTIQ branding and the historical-mode fix in a temporary source tree. It plots the archived rank-IC means and their reported block intervals from the existing research API. Historical mode skips requests for a transactional account and activity, eliminating an irrelevant error banner while preserving the API guard and archived source pins.

![Figure 2. Main dashboard in historical research mode.](figures/dashboard.png)

![Figure 3. Strategy Lab in the evaluation build.](figures/strategy-lab.png)

![Figure 4. Live Strategies displays the dated S1/S2 targets and allocation estimates.](figures/strategy-allocations.png)

![Figure 5. Rebalance preview with no qualified trade quantities.](figures/rebalance-preview.png)

![Figure 6. Archived HMM probabilities with the current-data gate.](figures/hmm-research.png)

![Figure 7. RAMA-X archived forecast comparison and readiness.](figures/rama-x-research.png)

# 11. Experimental results

| Evidence | Measured result | Interpretation |
| --- | --- | --- |
| B4.3 historical Ridge | Mean IC +0.049566, 544 dates, 95% block interval [−0.00743, +0.10761] | Promising direction, inconclusive uncertainty |
| Same-date model comparison | XGBoost +0.015749, reversal +0.009273 mean IC | Historical comparisons. Ridge−XGBoost retrospective Holm p ≈ 0.119 |
| Frozen Ridge inference | Data cutoff 30 Oct 2026, intended 2 Nov 2026 | Dated inference expired |
| S2 vs S1 shadow target | 0.708320% vs 0.803210% estimated daily volatility, 15 stocks and 537 joint rows | Lower modeled risk for S2 with matched covariance. S2 mean estimate +0.022748 bp/day |
| S3 HMM | 15/30 qualified names and 374/537 risk dates lack basis | Current probabilities, covariance and allocation unavailable |
| Exploratory volume | V1−B2 IC −0.000420, p ≈ 0.769 over 723 paired dates | No convincing incremental support |
| X4 stored prediction replay | 9,112 forecasts over 238 dates, max error 9.49×10⁻²⁰ | Historical arithmetic reproduction |
| Strict AX2 | 128 content gaps recovered. 0/16 historically qualified. 0 B2 and 0 V1 fits | Source-version, action and share-unit gate remains |
| Virtual operations | ₹613,889.27 cash, 50 APOLLOHOSP and NAV withheld | Local snapshot. One pre-existing virtual order in account history. Zero new orders in completion |

Table 3. Experimental evidence and limitations. See the evidence register for source paths.

In the earlier B4.3 common-risk-set comparison, 387 subsequent daily observations supported a mean per-dimension covariance loss difference of −0.030956 for HMM2 versus plain covariance. The retrospective Holm-adjusted p-value was 0.226810. HMM2 versus the simple volatility-scaled alternative had Holm p = 0.395176 and reversed direction in 2022. The separate 33-date allocation comparison also found that estimated risk changed direction with the choice of common evaluation matrix. These diagnostics do not support a robust HMM advantage.

Repeated comparisons exposed the 2023 archive. Rank IC measures predictive ordering. Estimated volatility describes modeled risk. Realized return requires execution, valuation and cost evidence.

# 12. Testing and validation

| Scope | Fresh verification | Interpretation |
| --- | --- | --- |
| Current Python release gate | 354 passes across four isolated runs | 327 application, API and numerical checks, 15 candidate-9 acceptance tests and 12 historical-counterexample replays against candidate 9 |
| Archived recorder checks | 7 strict expected failures reproduced separately | The 24 November suite remains archived with its original 924 passes, 19 failures and seven expected failures |
| Frontend | 110 tests passed, TypeScript and Vite production build exited zero | DRISHTIQ staged release tested on the same origin as FastAPI |
| C++ Release | 5/5 CTest targets passed | Separate replay/microstructure validation |
| Firefox and local HTTP | 36 checks passed at 1366 × 768 and 390 × 844 | Production release, no critical script errors and one non-mutating preview request |
| Genuine state | 47 ledger events, recorder OFF, 0 predictions/outcomes | Runtime, frozen model and account state checked before and after |

Table 4. DRISHTIQ closure verification on 25 November 2026. Full commands, exact result classifications and earlier exceptions are in the technical evidence folder. The evaluation does not use an order submission or upstream market credential. The database file set and hashes, frozen model, ledger chain and artifact seals are checked independently before and after.

# 13. Limitations

Point-in-time universe membership, complete corporate-action cuts, exchange source version history and raw share-unit continuity remain material limitations. Sample selection is survivor-biased. Adjacent labels overlap. Effective precision is lower than the nominal number of scored dates, and previously exposed periods do not provide a fresh independent validation. Exploratory costs approximate hypothetical conditions. Actual spreads, market impact and execution would require separate evidence. The S2 estimates are conditional on the covariance and mean map. HMM results depend on state separability and adequate effective observations by state.

# 14. Future scope

Prospective validation would need a fresh preregistration, defensible causal source receipt and separately reviewed permissions. First qualify report versions and corporate-action scope, then study a declared challenger on a genuinely untouched period. A virtual account can validate bookkeeping, timestamp gating and preview behaviour. Its fills cannot establish market execution quality. Current market-data access was not reverified for this offline evaluation.

# 15. Conclusion

DRISHTIQ delivers a local research terminal with auditable source facts, historical ranking, theoretical allocation, archived regime diagnostics and a virtual-account preview. The system can display earlier qualified research, identify what is missing for a current decision and keep account and trading boundaries explicit. No prospective observations or convincing incremental challenger result establish a deployable alpha claim.

# References

1. Markowitz, H. (1952). Portfolio Selection. The Journal of Finance, 7(1), 77–91. https://doi.org/10.1111/j.1540-6261.1952.tb01525.x
2. Ledoit, O., and Wolf, M. (2004). A well-conditioned estimator for large-dimensional covariance matrices. Journal of Multivariate Analysis, 88(2), 365–411. https://doi.org/10.1016/S0047-259X(03)00096-4
3. Hoerl, A. E., and Kennard, R. W. (1970). Ridge Regression: Biased Estimation for Nonorthogonal Problems. Technometrics, 12(1), 55–67. https://doi.org/10.1080/00401706.1970.10488634
4. Gu, S., Kelly, B., and Xiu, D. (2020). Empirical Asset Pricing via Machine Learning. Review of Financial Studies, 33(5), 2223–2273. https://doi.org/10.1093/rfs/hhaa009
5. Chen, T., and Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. KDD. https://arxiv.org/abs/1603.02754
6. Rabiner, L. R. (1989). A tutorial on hidden Markov models and selected applications in speech recognition. Proceedings of the IEEE, 77(2), 257–286. https://doi.org/10.1109/5.18626
7. Politis, D. N., and Romano, J. P. (1994). The Stationary Bootstrap. Journal of the American Statistical Association, 89(428), 1303–1313. https://doi.org/10.1080/01621459.1994.10476870
8. Upstox Developer API. Market Data Feed V3. https://upstox.com/developer/api-documentation/v3/get-market-data-feed/
9. National Stock Exchange of India. Historical and current market reports. https://www.nseindia.com/all-reports
10. scikit-learn. Ridge API reference. https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.Ridge.html

# Appendices

### A. Data flow and reproducibility

The diagram in figures/data-flow.mmd is the source description of the two application input paths. Use the launch script from the repository and the reproduction guide to inspect the risk, ranking, archive and validation evidence. The evaluation package depends on the original workspace for hash-bound data and account snapshots. Provide approved source access through the repository environment when reproducing the build elsewhere.

### B. Evidence anchors

Ridge statistics • outputs/b4_3/v2/ranking_summary.json and outputs/b4_4/v1/ic_summary.json. S2 • outputs/rama_live_s2_final_qualification/v1/CURRENT_S2_FINAL_VERDICT.md. HMM and X4 • outputs/rama_live_completion/v1/. AX2 • outputs/rama_x_ax2_official_recovery/v1/. The dated manifest and cross-checks record exact hashes and constraints. The evidence register is indexed by individual claim and distinguishes implementation tests from scientific results.
