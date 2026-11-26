# RAMA-X — mathematical design and limits

Primary: H1 persistence-weighted residual-alpha reliability. H2 entropy and H3 conditional experts remain separate hypotheses. [Preregistered sheet](B4_2_RAMA_X_HYPOTHESIS_REGISTER.md), [frozen protocol/code hashes](outputs/b4_2/v2/preregistration.json).

## Information and residual targets

For information session s, each stock's market proxy m_i,s is the mean of other admitted stocks (at least thirty original basket observations), not an externally qualified NIFTY series. Estimate beta_i,s from trailing 126 observations with at least fifty paired rows **ending s−1**, clipped to [0,3]. Residual e_i,s = r_i,s − beta_i,s m_i,s.

Momentum is the mean of lagged residuals in the 58-slot window ending s−5 (minimum fifty observations), scaled by trailing residual volatility. Reversal is negative three-session residual sum with all three required. Cross-sectional percentile ranks form two experts S_M,S_R. Partial momentum windows are explicitly screened-return proxies, not compounded complete-price momentum. Strict complete windows are a separate sensitivity. Missing returns are never zero-filled.

Decision t uses information s=t−1. Its scored target is r_i,s+2 − beta_i,s m_i,s+2: one future close-to-close residual daily return, not an open-to-close execution return. Future market outcomes enter only scoring. Last two information sessions are purged when calibration labels would exceed its year. No same-close fill is inferred.

## HMM and identifiability

Three lagged market-proxy features: basket return, log twenty-session volatility, dispersion. For evaluation year y, fit Gaussian diagonal HMM and scaler through y−2; calibrate experts/reliability on y−1; evaluate y. Two states primary; three states sensitivity. Missing training sequences split; causal filtering marginalizes/propagates missing emissions. State order follows training volatility-feature mean, not bull/bear naming.

h_s = 1 − sum_k p_s,k A_kk is the **one-step probability of a change at the next hidden transition**, not the probability of at least one change over two sessions. Multi-step no-change probability would use sum_k p_k A_kk^horizon; ending in a different state uses 1−sum_k p_k(A^horizon)_kk, a different event. We do not relabel h_s as a two-step event.

Normalized entropy E_s=−sum p log p / log K is posterior ambiguity, not parameter uncertainty, entropy rate or investment confidence. For K=2, h_s=(1−A00)+(A00−A11)p1. Affine reconstruction errors are approximately **2.3e−16 to 3.0e−16**. Equal persistence makes hazard constant. Thus a hazard rule cannot add information beyond a sufficiently flexible full-state rule.

## Experts and reliability

Pooled ridge fits residual targets to two expert ranks. Penalty is selected from {10,1000} using first-half to second-half calibration-year chronology, with boundary purge; both trials retained. Alpha=0.1×fitted expert forecast, bounded to ±0.005 daily. H3 adds strongly regularized expert×state-contrast interactions, shrunk toward unconditional coefficients. This is a linear conditional-expert model, **not** a constrained convex expert-weight interpretation.

Conventional controls C: volatility20, volatility change, trend63, drawdown126 proxy. Standardize on calibration year only. Project hazard/entropy on [1,C], scale the residuals, then fit log daily mean squared expert error on C plus residualized H/E. Gates are positive g(z)=1/(1+max(0,z)); H1/H2 isolate each component, full X4 includes both and conventional reliability. Intercept is penalized in this pilot ridge, and reliability is calibrated on fitted calibration-year expert errors, not cross-fitted errors. These choices can miscalibrate reliability; **do not retune them after seeing outcomes**. A future preregistered cross-fitted/unpenalized-intercept test is warranted, not a claim this negative result invalidates every HMM.

Positive uniform gates preserve cross-sectional ordering; absent forecast-bound-induced ties they preserve ranks exactly, as observed in the main results. IC cannot establish H1/H2 effectiveness. Paired MSE is their primary metric. In-sample generated-regressor uncertainty and estimation uncertainty are not magically removed by a Bayesian label.

## Allocation

Reuse existing PSD-validated Ledoit-Wolf covariance and constrained optimizer: maximize mu'w−gamma w'Cw−L2 anchor penalty−tau target-distance−uncertainty term. Daily decimal returns, daily squared covariance, gamma=10, L2=.02; tau=.0001 except B7=0. Long only, max stock .1, explicit .1 cash/.9 equity; after initial deployment target turnover ≤.2 including cash and disappearing assets. Cold-start .9 deployment is exempt and disclosed. X4 raises uncertainty charge by 1+E; X1 only scales covariance by a bounded predicted-error ratio. **No regime covariance mixture is implemented**; no between-regime mean-dispersion term is silently dropped from a claimed mixture. Sensitivity models do not participate in winner selection.

Previous targets are hypothetical, not drifted executable holdings. Exposure is matched; realized/ex-ante volatility is not exactly normalized across alternatives. Therefore a lower ex-ante variance is not HMM return alpha or realized drawdown protection.

