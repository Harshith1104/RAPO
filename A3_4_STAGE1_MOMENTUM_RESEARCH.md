# H3 momentum and H4 defensive-composite research

H3 divides 126-session compounded adjusted return, or 12-minus-1-month return,
by trailing realized volatility. The 12-minus-1 window contains 231 returns
ending 21 admitted sessions before the signal date. All factors are ranked using
only observations available at the close. This is inspired by the official
description of volatility-adjusted 6-/12-month momentum; it is not a replication
of NIFTY200 Momentum 30, its constituents, weights, or complete methodology.
[NSE Indices](https://www.niftyindices.com/indices/equity/strategy-indices/nifty200-momentum-30)

| Candidate | One-session IC | Five-session IC | Interpretation |
|---|---:|---:|---|
| Ordinary 126-session momentum | -0.01585 | -0.03203 | Negative short-horizon association |
| Volatility-adjusted 126-session momentum | -0.01486 | -0.03492 | No incremental improvement |
| Ordinary 12-minus-1 momentum | 0.00388 | 0.00540 | Weak/inconclusive |
| Volatility-adjusted 12-minus-1 momentum | 0.00588 | 0.00770 | Weak/inconclusive |
| Equal defensive composite | 0.00818 | -0.01321 | Inconsistent across years/horizons |

All four matched volatility-adjusted-versus-ordinary momentum IC-difference
bootstrap intervals span zero. No primary momentum hypothesis passes the
predictive screen. Results concern one-/five-session forecasts, not the value
of longer-horizon momentum investing in general.

H4 combines residual-3, low-volatility-63 and volatility-adjusted momentum-126
using fixed equal ranks. Its one-session annual ICs are 0.01757, -0.01513,
and 0.02226. Its five-session annual ICs are 0.00461, -0.02083 and -0.02353.
The composite is not supported as a stable predictive signal. Learned weights
were not attempted.

Momentum rank stability is high (about 0.98–0.99 between adjacent dates) and
top-ten membership churn is roughly 6–8%. High persistence is not predictive
evidence. The composite's mean rank association with beta is approximately
-0.33 and with trailing volatility about -0.51, so its defensive character is
partly exposure to low-risk names rather than independent stock-selection alpha.
