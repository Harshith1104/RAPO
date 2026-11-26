# RAMA-X preregistration and red team

Registered before new evaluation outcomes; exact configuration and timestamped code/input hashes are frozen by the runner. Primary architecture: **H1 persistence-weighted residual-expert error shrinkage**, with H2 and H3 tested separately. Not a claim of global novelty.

## Exactly three hypotheses

| Item | H1: hazard | H2: entropy | H3: conditional experts |
|---|---|---|---|
| Mechanism | State instability may mark unreliable signals | Ambiguous states may mark unreliable forecasts | Relative momentum/reversal response may differ across states |
| Definition | h=1−p·diag(A), residualized on conventional controls | e=−sum(p log p)/log K, residualized on same controls | Ridge expert interactions with filtered probability contrasts |
| Prediction | Lower future residual-forecast error after reliability shrinkage | Lower errors/less unstable active targets | Better residual-return MSE/rank IC than matched risk-conditioned experts |
| Inputs | Screened returns, lagged market risk, training-only HMM | Same | Same plus leave-one-out basket betas and experts |
| Timing / horizon | At decision t use data through t−1; predict return t+1 | Same | Same |
| Null | No paired error reduction beyond conventional risk / state controls | Same | Interaction coefficients add no predictive value |
| Simpler explanation | Nonlinear volatility/trend filter | Volatility or low signal amplitude | Ordinary reversal, beta, selection bias |
| Matched control | Same experts/MVO with only conventional risk | Same | Fixed experts and volatility-adaptive experts |
| Failure modes | Hazard is affine in state probabilities, near-constant persistence, unstable A | High entropy need not mean high economic risk | Too many interactions, generated-regressor error, changing betas |
| Minimum sample | 500 HMM rows, 126 expert history rows, three development folds; daily observations not stock-independent replicates | Same | Same; two states primary, strong ridge |
| Costs | Shrinkage could cut target turnover; must not infer savings from target charts | Same | Switching experts could increase turnover |
| Falsification | Fails corrected paired MSE criterion or cannot beat conventional control | Same | Same; instability also disqualifies promotion |
| Prior art | Regime persistence and switching allocation established | Entropy and uncertainty-aware portfolio methods established | Conditional forecasts / mixture of experts established |

## Red team before implementation

1. **H1 is not an independent transition innovation.** Under fixed A it is a linear function of p. For two states, if diagonal entries coincide, h is constant; otherwise it is an affine function of p1. Its standalone novelty is a restricted economic weighting and a falsifiable conditioning mechanism, not extra information beyond the states. Include state-probability redundancy diagnostics.
2. Entropy is posterior ambiguity, not parameter uncertainty, predictive entropy rate, or a calibrated probability of loss. Test whether it actually predicts errors after volatility/trend controls.
3. The earlier B4 HMM added unconditional conditional-return moments; new residual experts address a different target. Removing market beta does not remove survivor bias or turn portfolio results into neutral alpha.
4. Choose H1 as a low-complexity primary mechanism **before** viewing new outcomes. H2 is a distinct reliability ablation; H3 is a bounded secondary interaction challenger, not the default winner. Reject a fourth hypothesis to keep the budget identifiable.
5. Separate HMM fitting (through y−2), reliability/expert calibration (y−1) and evaluation (y). This avoids fitting a regime representation on labels from its own calibration outcome year. Any within-year feature availability remains a declared delayed-vintage convention, not independent publication proof.
6. Missing action intervals remain excluded, never zero-filled. No valid execution panel means no financial performance, but forecast/risk tests and read-only UI must still be completed.

## Budget and decision

Thirteen main comparison configurations plus three explicitly labeled sensitivities: maximum sixteen. Ridge grid has two training-only settings; both losses retained, no new outer-fold search. Primary MSE tests H1/H2/H3 form one Holm family. A forecast-level finding requires corrected p<0.05, same-signed improvement in all three development years and improvement over the conventional risk control. Financial promotion requires additional evidence. Historical 2024–2025 is exposed and excluded; prospective count starts at zero.
