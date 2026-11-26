# Phase A3.3 frozen research protocol

## Research question

Does daily HMM conditioning improve out-of-sample risk-adjusted performance
after costs relative to the identical underlying stock strategy?

## Chronology

| Interval | Permitted use |
|---|---|
| 2017-01-02 to 2022-12-31 | Development and expanding historical training |
| 2023-01-01 to 2023-12-31 | One development-validation interval |
| 2024-01-01 to 2025-12-31 | Final untouched holdout, evaluated once |

The candidate grid was limited in advance: momentum `{21,63,126,12-1}`;
reversal `{3,5,10}`; volatility `{21,63}`; factor mixes `{equal,
(0.50,0.25,0.25)}`; HMM state counts `{2,3}`. Selection used only 2023.
The final-selected settings were 12-minus-1 momentum, 3-day reversal, 21-day
volatility, factor weights `(0.50,0.25,0.25)`, and a two-state HMM.

The final receipt prevents a second experiment under a changed checksum.
Reporting refreshes do not evaluate new holdout specifications.

## Information timing

- Signals are computed after close `t` using data timestamped no later than `t`.
- Orders execute no earlier than raw open `t+1`.
- The HMM inputs are conservatively lagged one session.
- Each annual HMM refit uses rows strictly before that calendar year.
- Scalers, state labels, transition matrices, volatility thresholds, expected
  returns, and covariance estimates are training-only.
- Test filtering is a forward recursion; `predict_proba` smoothing is not used.
- Missing prices and VIX values are not backward-filled.

## Portfolio and execution rules

- Long only, no leverage, cash allowed.
- Target single-name cap 10%; top-ranked portfolios target 10 names.
- Monthly rebalance; 50% maximum one-way rebalance turnover.
- 1% maximum participation against trailing 20-session dollar ADV, using only
  information available before execution.
- INR 5 million minimum ADV for buys and INR 1,000 minimum trade.
- Initial capital INR 10 million.
- Trades are partially filled or cash-scaled when constraints bind.

Realized weights may drift above 10% between rebalances; the observed maximum
was 12.04%. The 10% rule is a target/trade constraint, not a forced daily close
liquidation rule.

## Statistical protocol

Annualization uses 252 sessions and a disclosed 6% annual risk-free rate.
Alpha and beta are daily OLS estimates versus the NIFTY 50 price-return series.
Alpha confidence intervals use a deterministic 10-session moving-block
bootstrap. Matched ablations use paired moving blocks and Benjamini-Hochberg
adjustment. A high historical Sharpe is not interpreted as sustainable alpha.

## Fixed-panel warning

The 40 stocks are a retrospective modern panel without verified point-in-time
constituency. Results are not survivorship-bias-free and must not be represented
as an investable historical NSE 50/500 portfolio.
