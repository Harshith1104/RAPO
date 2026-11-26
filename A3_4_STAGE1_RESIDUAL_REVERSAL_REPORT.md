# H1 residual mean-reversion results

Research period: 2021–2023 sequential development folds, with prior history
beginning in 2017. All metrics are non-executable predictive diagnostics.

At t, stock alpha/beta is fitted using observations ending t-1. The observed
stock return at t minus that intercept and beta times the market return forms
the residual. Negative 3- or 5-session residual sums are divided by lagged
idiosyncratic volatility times sqrt(h), then ranked across available stocks.
This residualization does not produce a market-neutral long-only portfolio.

## Pooled predictive evidence

| Signal | Forward horizon | Mean IC | Block 95% interval | Positive years | Expanded BH q |
|---|---:|---:|---:|---:|---:|
| Residual-3 | 1 | 0.02169 | [0.00623, 0.03798] | 2/3 | 0.0775 |
| Residual-3 | 5 | 0.01565 | [-0.00779, 0.04023] | 2/3 | >0.05 |
| Residual-5 | 1 | 0.01255 | [-0.00299, 0.02958] | 2/3 | 0.2603 |
| Residual-5 | 5 | 0.01983 | [-0.00898, 0.04662] | 2/3 | >0.05 |
| Original compounded reversal-3 | 1 | 0.03046 | [0.01399, 0.04718] | 3/3 | 0.0105 |
| Original compounded reversal-3 | 5 | 0.02742 | [0.00516, 0.05056] | 2/3 | 0.1328 |
| Original compounded reversal-5 | 1 | 0.01988 | [0.00369, 0.03643] | 3/3 | 0.0926 |
| Original compounded reversal-5 | 5 | 0.02674 | [-0.00001, 0.05580] | 2/3 | 0.1899 |

Here ordinary/raw-return reversal means no residual adjustment; it still uses
the admitted adjusted return observations, not purported raw execution prices.

## Does beta adjustment improve prediction?

No. Against the exact compounded reference, residual-3 has paired daily IC
differences of -0.00877 at one session and -0.01177 at five sessions. Their
bootstrap intervals are respectively [-0.01389,-0.00336] and
[-0.01930,-0.00350]; both expanded paired-family q values are 0.00946.
Residual-5 is also worse at one session (-0.00732, q=0.0124), while its
five-session difference is inconclusive. The initial summed-return controls
give the same qualitative result. Paired signal/control coverage matches exactly.

Residual-3's one-session IC by year is -0.00083, 0.00709, and 0.05926.
The favorable pooled estimate is concentrated in 2023. Excluding corporate-event
windows gives mean IC 0.02096 rather than 0.02169. Restricting to complete
40-name paired dates gives 0.02319; this is a descriptive missingness audit,
not an additional selected model.

Daily top-ten membership churn is about 43.6% for residual-3 and 34.3% for
residual-5. These are implementation-pressure proxies, not executed turnover.
The one-session residual-3 top-minus-bottom forward-return spread is negative
despite positive rank IC, underscoring that broad rank association does not
guarantee useful tail selection. No trading-cost or profitability inference is
drawn.

Decision: reject H1 as evidence of incremental value over ordinary reversal
under the present definitions. Retain the simpler three-day reversal control
as a tentative candidate for independently observed future predictive research.
