"""Faculty explanation of the independent paired allocation/risk audit."""
from research.btp_hmm_contribution.v1.analyze import *
def report(name,text):
 with (OUT/name).open('x') as f:f.write(text.strip()+'\n')
def main():
 result=read(OUT/'analysis_payload.json');s=result['summary'];rows=result['per_date']
 m=s['metrics'];L=m['l1_weight_distance'];plain=m['plain_risk_delta_bp'];hmm=m['hmm_risk_delta_bp'];states=s['states']
 report('PAIRING_AND_PROVENANCE_AUDIT.md',f'''
# Pairing and provenance audit

Scope: all **33 archived decision dates, {s['date_range'][0]}–{s['date_range'][1]}**. All33 pass archived computational pairing. None was silently substituted or discarded. `PER_DATE_COMPARISON.csv` includes every date; a failing date would retain its exact reason and be excluded from paired numerical summaries. The invalid-date test verifies that behavior.

There are **0 fully qualified historical PIT pairs**: original publication/version availability, complete historical membership, action/identity/unit scope and execution evidence remain unqualified. All numerical results below are explicitly historical exploratory. “Valid” here means internally matched and causal under the documented archived-session construction, not authenticated contemporaneous availability or independent financial validation.

## Exact mathematical definition

For each date d, both portfolios use the same ordered risk-eligible stocks, current model's archived Ridge scores and held-out calibration. Compute centred percentile ranks r on that exact pool and `mu=clip(r*slope_20/20,-.002,.002)`. These are daily model-estimated active price-return means, using the existing first-order20-session conversion. Both use long-only weights,Σstock weights=.9,cash=.1,stock cap=.1,γ=10,L2 coefficient=.02,initial all-cash previous target and maximum target distance=.9. The turnover coefficient is.0001. Uncertainty is not charged by `regularized_mvo`.

Let C2 be the saved conventional Ledoit-Wolf covariance and C3 the saved two-state HMM mixture. The existing solver applies its recorded numerical floor Cj+=Cj+ridge_j*I, reconstructs `aj=argmin a'Cj+a` subject to the same stock budget/caps, then maximizes:

`Uj(w)=mu'w -10*w'Cj+*w -.02*||w-aj||² -.0001*T(w,0)`.

T includes cash: `.5*(Σ|stock changes|+|cash change|)`. At fixed.9 stock exposure from all cash,T=.9 for both, so the initial turnover cap/penalty are constant,not evidence of active turnover control. Equality stock/cash constraints and the relevant upper/lower stock bounds are explicitly recorded per date,including affected stock names.

**Important derived dependency:** the only changed external model input is covariance,but covariance also changes the minimum-variance regularization anchor. The anchor rule and coefficient are identical;the anchor vectors are not. All33 dates have different anchors;mean anchor L1 is {m['anchor_l1_distance']['mean']:.6f},versus portfolio L1 {L['mean']:.6f}. There are0 fixed-reference pure-covariance-term pairs. This is a comparison of the implemented risk constructors,not an experiment isolating only the quadratic covariance term. No repair or reoptimization of S2/S3 is performed.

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
''')
 def fmt(value,dec=4):return f'{value:.{dec}f}'
 table='| Date | Assets | L1 | One-way % capital | Plain Δrisk bp | HMM Δrisk bp | High-state p | HHI Δ |\n|---|---:|---:|---:|---:|---:|---:|---:|\n'
 for r in rows:
  if r['status']=='VALID_ARCHIVED_COMPUTATIONAL_PAIR':table+=f"|{r['date']}|{r['assets']}|{r['l1_weight_distance']:.6f}|{r['half_l1_hypothetical_one_way']*100:.3f}|{r['plain_risk_delta_bp']:+.4f}|{r['hmm_risk_delta_bp']:+.4f}|{r['filtered_higher_probability']:.6f}|{r['hhi3']-r['hhi2']:+.5f}|\n"
  else:table+=f"|{r['date']}|INVALID|{r['reason']}||||||\n"
 report('HMM_CONTRIBUTION_VERDICT.md',f'''
# Allocation changes established;independent HMM benefit not established

All33 archived computational pairs pass;0 are fully source-qualified historical PIT pairs. Results are descriptive historical exploratory evidence over {s['date_range'][0]}–{s['date_range'][1]},not33 independent experiments.

| Quantity | Mean | Median | Sample SD | Range |
|---|---:|---:|---:|---|
| Stock L1 distance |{L['mean']:.6f}|{L['median']:.6f}|{L['sample_sd']:.6f}|{L['minimum']:.6f}–{L['maximum']:.6f}|
| One-way reallocation,% total capital |{L['mean']*50:.3f}|{L['median']*50:.3f}|{L['sample_sd']*50:.3f}|{L['minimum']*50:.3f}–{L['maximum']*50:.3f}|
| Daily volatility Δ under conventional C,bp |{plain['mean']:+.6f}|{plain['median']:+.6f}|{plain['sample_sd']:.6f}|{plain['minimum']:+.6f}–{plain['maximum']:+.6f}|
| Daily volatility Δ under HMM H,bp |{hmm['mean']:+.6f}|{hmm['median']:+.6f}|{hmm['sample_sd']:.6f}|{hmm['minimum']:+.6f}–{hmm['maximum']:+.6f}|

All differences are S3−S2. S3 changes allocations on33/33 dates. It has lower estimated risk on **0/33** dates under the common conventional covariance and **33/33** under the common HMM covariance. These comparisons evaluate both portfolios under each same matrix. Subtracting their separately optimized own-model risk would mix definitions and is not used.

Mean normalized stock HHI change is {s['concentration']['hhi3_minus_hhi2']['mean']:+.6f};median {s['concentration']['hhi3_minus_hhi2']['median']:+.6f}. Effective holdings change by mean {s['concentration']['effective_holdings3_minus2']['mean']:+.3f},median {s['concentration']['effective_holdings3_minus2']['median']:+.3f}. Direction varies across dates. Full holding overlap,Jaccard,top5 overlap,largest stock move,cash,binding constraints and per-stock differences are in the CSVs,not replaced by selected examples.

## Controls and economic scale

Against the conventional minimum-variance control,S3's average common-plain daily risk difference is {s['baseline_comparisons']['C_MINVAR']['mean_s3_minus_control_plain_bp']:+.6f}bp. Against equalweight it is {s['baseline_comparisons']['C_EW']['mean_s3_minus_control_plain_bp']:+.6f}bp. Both are matched same-pool/date/budget controls. Lower risk than equalweight is not HMM-specific:the conventional optimizer already captures that diversification comparison. `CONTROL_COMPARISONS.csv` includes both risk matrices for every control/date.

Switching S2→S3 is a hypothetical matched-date reallocation,not the actual successive-date turnover of either strategy. For₹1m capital,mean one-way notional is₹{L['mean']/2*1000000:,.2f};gross buy+sell notional₹{L['mean']*1000000:,.2f}. A one-way fee rate charges both traded sides on gross stock L1,cash unchanged:costs at10/25/50bps average {s['illustrative_costs']['10']['mean']:.4f}/{s['illustrative_costs']['25']['mean']:.4f}/{s['illustrative_costs']['50']['mean']:.4f}bp of total capital. These are material allocation changes and illustrative costs,not realized cost or profit.

The identical Ridge vector gives mean S3−S2 expected daily active return {m['expected_daily_active_return_delta_bp']['mean']:+.6f}bp,median {m['expected_daily_active_return_delta_bp']['median']:+.6f}bp. On {s['one_session_model_gain_exceeds_illustrative_cost10bp_dates']}/33 dates the one-session model mean gain exceeds the one-off10bps illustrative switching cost. That arithmetic does not establish a holding-period economic result:duration,actual risk,fees,spread,impact,fills and source qualification are absent. Net economic improvement remains NOT_ESTABLISHED.

## State diagnostics and alternative explanation

Filtered lower-variance state dominates {states['dominant_lower_dates']} dates and higher-variance state {states['dominant_higher_dates']}. At>95% confidence,lower dominates {states['filtered_low_gt95']} dates and higher {states['filtered_high_gt95']};at>99%,counts are {states['filtered_low_gt99']}/{states['filtered_high_gt99']}. Thus27/33 monthly samples are highly concentrated,but the full set is not stuck in one state. This says nothing about daily dwell times or accuracy across changing annual parameters. The last date's≈99.94% lower-state probability is conditional model confidence,not guaranteed regime prediction accuracy.

Higher-state probability versus allocation L1:descriptive Pearson {s['associations']['filtered_higher_probability_vs_l1_weight_distance']['pearson']:.3f},Spearman {s['associations']['filtered_higher_probability_vs_l1_weight_distance']['spearman']:.3f}. Entropy versus L1:Pearson {s['associations']['filtered_normalized_entropy_vs_l1_weight_distance']['pearson']:.3f},Spearman {s['associations']['filtered_normalized_entropy_vs_l1_weight_distance']['spearman']:.3f}. Larger changes coincide more with lower-state confidence in this sample,not generically higher uncertainty. Correlations are descriptive,confounded by time,yearly parameter changes and universe composition;no causal,predictive or IID significance claim follows. Within-year diagnostics are retained to expose those differences rather than select a favorable subgroup.

Covariance also changes the solver's minimum-variance reference for regularization on every date. The anchor L1 closely tracks portfolio L1. The saved comparison therefore does not isolate a fixed-reference covariance term;this is documented,not repaired or re-optimized here.

## Reconciliation with prior tests

Prior HMM2-versus-plain Holm p={s['prior_HMM_tests'][0]['holm_p']:.9f};HMM2-versus-volatility Holm p={s['prior_HMM_tests'][1]['holm_p']:.9f}. Neither passed the original promotion gate. Those tests concern multivariate daily Gaussian covariance loss over387 common observations,not this33-date portfolio-volatility difference. These descriptive allocations do not overturn the nonsignificant prior verdict. No new confidence interval or significance claim assumes33 independent experiments.

1. Allocation changes:DEMONSTRATED in the archived numerical targets.
2. Model-estimated risk differences:DEMONSTRATED,with opposite conclusions under different common risk models.
3. Independently verified realized risk reduction:NOT_ESTIMABLE.
4. Proven predictive,trading or net-return improvement:NOT_ESTABLISHED.

## Full33-date table

{table}
Largest changes: {', '.join(r['date'] for r in s['largest_three'])}. Smallest changes: {', '.join(r['date'] for r in s['smallest_three'])}. The complete per-stock additions/removals and counts,not only these extremes,are retained.
''')
 report('FACULTY_EXPLANATION.md','''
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
''')
 # Freeze numerical/scientific evidence before the optional UI can consume it.
 paths=[OUT/name for name in ['SUMMARY_METRICS.json','PER_DATE_COMPARISON.csv','ALLOCATION_DIFFERENCES.csv','HMM_STATE_DIAGNOSTICS.csv',
  'CONTROL_COMPARISONS.csv','PAIRED_INPUTS.json','analysis_payload.json','chart_manifest.json','PAIRING_AND_PROVENANCE_AUDIT.md','HMM_CONTRIBUTION_VERDICT.md','FACULTY_EXPLANATION.md']]
 paths+=sorted((OUT/'charts').glob('*'))
 sources=[ROOT/'research/btp_hmm_contribution/v1'/name for name in ['analyze.py','charts.py','reports.py']]
 manifest=dict(schema='SEALED_HMM_CONTRIBUTION_ANALYSIS_V1',source_label='HISTORICAL_EXPLORATORY',
  sha256={str(p.relative_to(ROOT)):digest(p) for p in paths+sources},
  predecessor_completion=dict(file='outputs/btp_strategy_demo/v1/completion_receipt.json',sha256=digest(DEMO/'completion_receipt.json')),
  predecessor_inputs=read(DEMO/'strategy_manifest.json')['inputs_sha256'],registered=False,approved=False,new_alpha_evidence=False)
 with (OUT/'analysis_manifest.json').open('x') as f:json.dump(manifest,f,indent=2);f.write('\n')
 print(canonical(dict(science_sealed=True,valid_pairs=s['valid_archived_computational_pairs'],verdict=s['verdict'])))
if __name__=='__main__':main()
