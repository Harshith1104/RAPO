# Stage 1 predictive validation

This is fixed-panel retrospective development research, not validated tradable
alpha. Initial history is 2017–2020; chronological evaluation years are 2021,
2022 and 2023. The 2024–2025 period is excluded and remains previously exposed.

## Principal finding

None of the six new primary signals passes the frozen screen. Ordinary
three-day reversal is the strongest simple control: the exact A3.3 compounded
reference has one-session mean IC **0.03046**, block 95% interval
**[0.01399,0.04718]**, positive IC in all three years, and expanded BH q=0.0105.
This is a small predictive association, not an executable return. Its initial
summed-return counterpart has nearly identical mean IC 0.03037.

Residual adjustment reduces ordinary reversal's predictive quality. Scaling
momentum by volatility does not add established predictive value. H2 is
suggestive but fails multiplicity; H4 is inconsistent. No learned factor weights
or new HMMs were fitted.

## Uncertainty and dependence

There are 738 evaluable one-session and 726 five-session signal dates across
the three folds after label-end purging. Each daily IC requires at least 15
valid stock/label pairs. IC standard deviation, mean/std IC information ratio
(not annualized), positive-day/month rates, monthly statistics, worst-fold IC,
rank persistence, stock autocorrelation, beta/volatility exposures, and top-ten
churn proxies are exported.

HAC uses ten session lags. Bootstrap intervals use 999 year-stratified draws of
ten-session blocks, with no block crossing an IC gap or year boundary. Missing
labels are not zeros. Sparse partitions without eligible blocks receive missing
intervals. The procedure is approximate; a three-year dependent sample is not
a fresh independent replication.

The original 60 pooled tests remain immutable. The exact-reference supplement
reports an expanded 64-test BH family. The twelve paired comparisons have their
own adjustment. Tests are highly correlated, and some activity comparisons
duplicate an existing primary definition. BH's dependence assumptions and
the small number of years limit a strong FDR interpretation. No significance
claim here is elevated to profitability or sustainable alpha.

## Coverage and robustness

The H1/control and H3/control comparisons have identical stock-date signal
coverage. Most H1 stock-day coverage exceeds 99.9%; momentum is about
98.4–99.2%; H2 intentionally uses about 52.3%. IC-date coverage can be 100%
despite fewer than 40 eligible names, because the minimum is 15.

Removing supplied corporate-event windows barely changes H1, H2 and H3 mean
ICs. Complete-40-name dates retain similar residual-3 IC (0.02319 versus
0.02169). Long-horizon momentum loses many complete-40 dates when individual
stock histories cross rejected events; the missingness export makes this
visible. That complete-case audit was derived after evaluation and did not
change the frozen screen.

## Limits

Modern fixed-panel membership is not point-in-time constituency. Vendor history
can be restated; there is no verified historical vintage. The NIFTY benchmark
is a price-return series, while equities use vendor adjusted returns. Six
uncertain rights/demerger observations and one >30% return were conservatively
excluded; these exclusions and metadata quality can affect conclusions.
Historical source-price/volume units remain unsuitable for claimed executions.

Exports are in `outputs/nse_a3_4_stage1/v1/`, with exact-reference results under
`original_reference_controls/v1/` and presentation audits under `reporting/v1/`.
No hypothetical strategy NAV, Sharpe, profits, or transaction costs are reported.
