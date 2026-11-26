# Pairing and provenance audit

Scope: all **33 archived decision dates, 2021-01-01–2023-11-01**. All33 pass archived computational pairing. None was silently substituted or discarded. `PER_DATE_COMPARISON.csv` includes every date; a failing date would retain its exact reason and be excluded from paired numerical summaries. The invalid-date test verifies that behavior.

There are **0 fully qualified historical PIT pairs**: original publication/version availability, complete historical membership, action/identity/unit scope and execution evidence remain unqualified. All numerical results below are explicitly historical exploratory. “Valid” here means internally matched and causal under the documented archived-session construction, not authenticated contemporaneous availability or independent financial validation.

## Exact mathematical definition

For each date d, both portfolios use the same ordered risk-eligible stocks, current model's archived Ridge scores and held-out calibration. Compute centred percentile ranks r on that exact pool and `mu=clip(r*slope_20/20,-.002,.002)`. These are daily model-estimated active price-return means, using the existing first-order20-session conversion. Both use long-only weights,Σstock weights=.9,cash=.1,stock cap=.1,γ=10,L2 coefficient=.02,initial all-cash previous target and maximum target distance=.9. The turnover coefficient is.0001. Uncertainty is not charged by `regularized_mvo`.

Let C2 be the saved conventional Ledoit-Wolf covariance and C3 the saved two-state HMM mixture. The existing solver applies its recorded numerical floor Cj+=Cj+ridge_j*I, reconstructs `aj=argmin a'Cj+a` subject to the same stock budget/caps, then maximizes:

`Uj(w)=mu'w -10*w'Cj+*w -.02*||w-aj||² -.0001*T(w,0)`.

T includes cash: `.5*(Σ|stock changes|+|cash change|)`. At fixed.9 stock exposure from all cash,T=.9 for both, so the initial turnover cap/penalty are constant,not evidence of active turnover control. Equality stock/cash constraints and the relevant upper/lower stock bounds are explicitly recorded per date,including affected stock names.

**Important derived dependency:** the only changed external model input is covariance,but covariance also changes the minimum-variance regularization anchor. The anchor rule and coefficient are identical;the anchor vectors are not. All33 dates have different anchors;mean anchor L1 is 0.212661,versus portfolio L1 0.212790. There are0 fixed-reference pure-covariance-term pairs. This is a comparison of the implemented risk constructors,not an experiment isolating only the quadratic covariance term. No repair or reoptimization of S2/S3 is performed.

Objective comparisons use a common definition within each model:both saved weight vectors are evaluated under C2+ and a2,then separately under C3+ and a3. Own-objective values across the two models are not treated as comparable performance. Intermediate anchors are reconstructed solely to audit that original objective,not emitted as new portfolio signals.

## Independent checks on every date

- Decision/cutoff equal;cutoff is the actual preceding source session. Asset ordering agrees across S2,S3,weight rows,covariance symbols and original NPZ.
- Past-only risk admission reconstructed from the archived complete-score pool and≥600 observations in the prior756 slots;≥126 synchronous history rows,all before d. No future-return label enters this reconstruction.
- Common mean vector independently rebuilt from Ridge scores/calibration and checked against displayed per-stock means and both portfolio mean dot products. Separate S2/S3 raw mean vectors were not persisted originally;the pinned shared builder,common inputs and independent scalar checks bind their equality. `PAIRED_INPUTS.json` retains both reconstructed identical vectors and hashes.
- Training,validation and calibration label endpoints precede the decision. Original Ridge/HMM source bindings remain exact;no model fitting or smoothing is called. Nominal year-end HMM cutoffs can be nontrading dates;the actual last training observation must be≤information-through<decision.
- Filtered state row,transition forecast and decision alignment checked. Covariance mixture independently reconstructed from past returns,archived filtered weights,state support and126-row pooling,including between-state-mean covariance;it matches the saved HMM matrix.
- Both matrices finite,symmetric,PSD and exactly matched to their own archived source. All weights finite,long-only,capped and conserved with cash. Equalweight and conventional minimum-variance controls pass the same stock/date/budget checks.

Saved covariance construction is causal in the archived trading-session sense. This does not manufacture historical release timestamps,actual original model-completion times or source entitlement. Future-return fields are not consumed. Frozen model/data/code hashes,selected sources and original demo seal are retained in `analysis_manifest.json`. No HMM/Ridge model,new trading target or signal is generated.

## Independent risk estimate

**NOT_ESTIMABLE.** No independently sourced,held-out admissible risk estimate for these holdings exists in this package. The stored volatility-scaled matrix uses the same return panel/plain estimate and cannot be relabeled independent. Neither model's self-assessed variance is independently realized risk. Earlier daily Gaussian-loss tests are separately evaluated evidence with a different statistic,not a replacement portfolio-return series for these33 allocations.
