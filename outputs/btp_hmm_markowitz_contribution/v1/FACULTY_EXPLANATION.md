# Faculty explanation — 6 November 2026

**The HMM changes the allocations,but this analysis does not establish an independent benefit.**

**Why use a Gaussian HMM?** It is a way to describe persistent,unobserved market conditions using a small number of statistical states. Here the observed features are market mean return,log rolling20 volatility and cross-stock dispersion. Gaussian emission distributions describe how those features vary within each state;the Markov transition matrix models persistence and changes between states. The existing fitted models are reused,no model is fitted for this analysis.

**What do the states mean?** States are ordered by their training volatility feature,so “lower training variance” and “higher training variance” are justified descriptions. They are not guaranteed bull/bear labels. A filtered probability uses information through its timestamp. A smoothed probability can use later observations and is excluded. A99.94% lower-state probability on one date is confidence under a model,not a99.94% demonstrated accuracy rate.

**Why can covariance differ by state?** Stock variances and co-movement can differ across statistical conditions. The saved conditional matrices use past state-weighted stock returns,shrinkage toward the conventional covariance and a mixture that includes between-state means. The same current transition probabilities combine those state estimates. This analysis reconstructs that arithmetic from past data and stored probabilities without refitting.

**How does Markowitz use covariance?** It balances the same calibrated expected-return vector against the covariance risk penalty,stock bounds,budget and regularization. S2 uses conventional covariance;S3 uses HMM covariance. Both keep90% equities,10% cash and a10% stock cap. The existing optimizer also derives its minimum-variance regularization reference from whichever covariance it receives. Therefore the change affects that reference too;this is not an isolated fixed-anchor covariance experiment.

**Why did stock weights change?** Changing estimated stock risk and co-movement changes the optimizer's preferred diversification and its reference allocation. All33 dates change. Mean one-way hypothetical reallocation is10.64% of total capital,median11.36%. This is a difference between two alternative targets on the same date,not executed turnover or an actual switch that occurred.

**Did HMM reduce independently measured risk?** No independent reduction is established. Under the conventional matrix,S3's estimated daily risk is higher on all33 dates,by0.765bp on average. Under the HMM matrix,it is lower on all33,by0.673bp on average. Each model prefers different holdings. No independent,admissible risk estimate or realized-risk series for these targets establishes which judge is correct.

**Did it improve returns?** Actual returns,profit,Sharpe,CAGR and drawdown are not estimable here. The common Ridge model's daily active-return increment averages−0.00323bp for S3. Illustrative switching costs average2.13/5.32/10.64bp of capital at10/25/50bps per traded side. These estimates do not establish net economic value over a holding period or prove an actual loss;there were no trades or measured fills/costs.

**Do confident states explain the changes?** Both states appear in the33 monthly samples,though27 samples have>95% confidence in one state. Larger changes coincide more with lower-state probability in this sample. Confidence,entropy and allocation distance correlations are descriptive,not proof that regime information caused a better prediction. Yearly refits,changing universes and dependence prevent treating these dates as independent trials.

**Why is a non-promotional result scientifically useful?** It separates an observable engineering/model effect from a financial benefit. We can verify that covariance changes alter weights and that the implementation is causal under its archived-session assumptions. We can also show that model-relative risk reduction is not independent validation. Earlier Holm-adjusted HMM p-values(.2268 and.3952) did not support promotion,and this exploratory33-date exercise does not overturn them.

**Faculty verdict:** “The archived HMM materially changes portfolio weights,but its estimated risk advantage depends on using its own covariance model. Independent risk reduction and improved returns have not been established.”

For the full date table,formulas,all weight differences,plots and limitations,see `HMM_CONTRIBUTION_VERDICT.md`,`PAIRING_AND_PROVENANCE_AUDIT.md` and the CSVs. All33 are valid archived computational pairs;none has fully qualified historical PIT source provenance. The recorder remains OFF and no signal,registration,approval,collection,trade or model fit occurred.
