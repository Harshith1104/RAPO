# Allocation changes established;independent HMM benefit not established

All33 archived computational pairs pass;0 are fully source-qualified historical PIT pairs. Results are descriptive historical exploratory evidence over 2021-01-01–2023-11-01,not33 independent experiments.

| Quantity | Mean | Median | Sample SD | Range |
|---|---:|---:|---:|---|
| Stock L1 distance |0.212790|0.227270|0.076211|0.067858–0.354873|
| One-way reallocation,% total capital |10.640|11.363|3.811|3.393–17.744|
| Daily volatility Δ under conventional C,bp |+0.764838|+0.724656|0.465908|+0.054038–+1.869024|
| Daily volatility Δ under HMM H,bp |-0.672804|-0.679959|0.341082|-1.400910–-0.070375|

All differences are S3−S2. S3 changes allocations on33/33 dates. It has lower estimated risk on **0/33** dates under the common conventional covariance and **33/33** under the common HMM covariance. These comparisons evaluate both portfolios under each same matrix. Subtracting their separately optimized own-model risk would mix definitions and is not used.

Mean normalized stock HHI change is -0.001232;median -0.001245. Effective holdings change by mean +0.270,median +0.147. Direction varies across dates. Full holding overlap,Jaccard,top5 overlap,largest stock move,cash,binding constraints and per-stock differences are in the CSVs,not replaced by selected examples.

## Controls and economic scale

Against the conventional minimum-variance control,S3's average common-plain daily risk difference is +0.765177bp. Against equalweight it is -21.075402bp. Both are matched same-pool/date/budget controls. Lower risk than equalweight is not HMM-specific:the conventional optimizer already captures that diversification comparison. `CONTROL_COMPARISONS.csv` includes both risk matrices for every control/date.

Switching S2→S3 is a hypothetical matched-date reallocation,not the actual successive-date turnover of either strategy. For₹1m capital,mean one-way notional is₹106,395.10;gross buy+sell notional₹212,790.21. A one-way fee rate charges both traded sides on gross stock L1,cash unchanged:costs at10/25/50bps average 2.1279/5.3198/10.6395bp of total capital. These are material allocation changes and illustrative costs,not realized cost or profit.

The identical Ridge vector gives mean S3−S2 expected daily active return -0.003229bp,median -0.000247bp. On 0/33 dates the one-session model mean gain exceeds the one-off10bps illustrative switching cost. That arithmetic does not establish a holding-period economic result:duration,actual risk,fees,spread,impact,fills and source qualification are absent. Net economic improvement remains NOT_ESTABLISHED.

## State diagnostics and alternative explanation

Filtered lower-variance state dominates 21 dates and higher-variance state 12. At>95% confidence,lower dominates 19 dates and higher 8;at>99%,counts are 16/6. Thus27/33 monthly samples are highly concentrated,but the full set is not stuck in one state. This says nothing about daily dwell times or accuracy across changing annual parameters. The last date's≈99.94% lower-state probability is conditional model confidence,not guaranteed regime prediction accuracy.

Higher-state probability versus allocation L1:descriptive Pearson -0.723,Spearman -0.654. Entropy versus L1:Pearson -0.532,Spearman -0.296. Larger changes coincide more with lower-state confidence in this sample,not generically higher uncertainty. Correlations are descriptive,confounded by time,yearly parameter changes and universe composition;no causal,predictive or IID significance claim follows. Within-year diagnostics are retained to expose those differences rather than select a favorable subgroup.

Covariance also changes the solver's minimum-variance reference for regularization on every date. The anchor L1 closely tracks portfolio L1. The saved comparison therefore does not isolate a fixed-reference covariance term;this is documented,not repaired or re-optimized here.

## Reconciliation with prior tests

Prior HMM2-versus-plain Holm p=0.226810358;HMM2-versus-volatility Holm p=0.395176288. Neither passed the original promotion gate. Those tests concern multivariate daily Gaussian covariance loss over387 common observations,not this33-date portfolio-volatility difference. These descriptive allocations do not overturn the nonsignificant prior verdict. No new confidence interval or significance claim assumes33 independent experiments.

1. Allocation changes:DEMONSTRATED in the archived numerical targets.
2. Model-estimated risk differences:DEMONSTRATED,with opposite conclusions under different common risk models.
3. Independently verified realized risk reduction:NOT_ESTIMABLE.
4. Proven predictive,trading or net-return improvement:NOT_ESTABLISHED.

## Full33-date table

| Date | Assets | L1 | One-way % capital | Plain Δrisk bp | HMM Δrisk bp | High-state p | HHI Δ |
|---|---:|---:|---:|---:|---:|---:|---:|
|2021-01-01|34|0.277216|13.861|+0.8659|-0.8277|0.014426|-0.00874|
|2021-02-01|33|0.160899|8.045|+0.4417|-0.4954|0.931309|+0.00358|
|2021-03-01|32|0.142991|7.150|+0.4275|-0.6707|1.000000|+0.00675|
|2021-04-01|34|0.176183|8.809|+0.3510|-0.3887|0.852127|+0.00823|
|2021-05-03|34|0.186123|9.306|+0.5181|-0.5509|0.986473|+0.01052|
|2021-06-01|33|0.246536|12.327|+1.0555|-0.9464|0.000401|-0.00056|
|2021-07-01|28|0.242795|12.140|+0.7882|-0.5852|0.000166|-0.00297|
|2021-08-02|25|0.136825|6.841|+0.4260|-0.4081|0.104513|-0.00125|
|2021-09-01|25|0.227270|11.363|+1.0850|-0.7313|0.002387|-0.00419|
|2021-10-01|31|0.289863|14.493|+0.9711|-1.0498|0.000354|-0.00338|
|2021-11-01|31|0.230127|11.506|+0.7247|-0.8262|0.023541|+0.00263|
|2022-01-03|34|0.173918|8.696|+0.3168|-0.3392|0.992021|+0.01016|
|2022-02-01|33|0.177952|8.898|+0.3962|-0.4664|0.992953|+0.01155|
|2022-03-02|29|0.170058|8.503|+0.3220|-0.3224|1.000000|+0.00808|
|2022-04-01|36|0.111093|5.555|+0.1626|-0.2652|0.977620|+0.00748|
|2022-05-02|34|0.119407|5.970|+0.2036|-0.2543|0.923370|+0.00752|
|2022-06-01|31|0.107062|5.353|+0.1675|-0.1517|0.999994|+0.00245|
|2022-07-01|30|0.105226|5.261|+0.1723|-0.1602|0.998533|+0.00348|
|2022-08-01|26|0.325116|16.256|+1.6086|-1.2659|0.002374|-0.01308|
|2022-09-01|18|0.128832|6.442|+0.4944|-0.4530|0.110159|+0.00194|
|2022-10-03|35|0.067858|3.393|+0.0540|-0.0704|0.753262|+0.00468|
|2022-12-01|31|0.261242|13.062|+0.9701|-0.7805|0.000253|-0.00398|
|2023-01-02|36|0.307407|15.370|+1.2352|-1.0793|0.001201|-0.01027|
|2023-02-01|33|0.354873|17.744|+1.5234|-1.1716|0.010203|-0.01360|
|2023-03-01|29|0.249812|12.491|+1.0326|-0.7786|0.000413|-0.00249|
|2023-04-03|36|0.251431|12.572|+1.0350|-0.8218|0.000708|-0.00926|
|2023-05-02|34|0.252563|12.628|+1.1519|-0.8646|0.000218|-0.00860|
|2023-06-01|33|0.280631|14.032|+1.2677|-0.9773|0.000156|-0.01239|
|2023-07-03|27|0.209088|10.454|+0.7096|-0.4820|0.000248|-0.00475|
|2023-08-01|24|0.328288|16.414|+1.8690|-1.4009|0.000225|-0.01248|
|2023-09-01|21|0.143174|7.159|+0.5990|-0.6800|0.000257|-0.00016|
|2023-10-03|34|0.297471|14.874|+1.1845|-1.0174|0.000452|-0.00881|
|2023-11-01|33|0.282746|14.137|+1.1090|-0.9195|0.000577|-0.00877|

Largest changes: 2023-02-01, 2023-08-01, 2022-08-01. Smallest changes: 2022-10-03, 2022-07-01, 2022-06-01. The complete per-stock additions/removals and counts,not only these extremes,are retained.
