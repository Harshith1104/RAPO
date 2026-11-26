# H2 activity/liquidity-conditioned reversal

The primary H2 score is residual-3 restricted to the upper approximately half
of contemporaneous cross-sectional ranks of trailing source-price times source-
volume activity. The average eligible stock fraction is about 52.3% because the
fixed >=0.5 percentile rule includes the median rank. The lookback is 20 sessions,
lagged once. Volume shock compares observed volume with its prior 20-session
mean. Realized-volatility median and absolute-return 75th-percentile thresholds
are fitted from each fold's preceding training history only.

These are activity proxies. Historical price/share units have not been certified,
so source price times volume is not represented as independently verified rupee
turnover. Daily volume supplies no spread, intraday capacity, or fill guarantee.
The liquidity interpretation of cross-stock proxy comparisons is limited.

| Primary H2 | Mean IC | Block 95% interval | Positive folds | Expanded pooled q |
|---|---:|---:|---:|---:|
| One-session label | 0.02616 | [0.00629, 0.04575] | 3/3 | 0.0721 |
| Five-session label | 0.02289 | [-0.00806, 0.05212] | 3/3 | >0.05 |

The one-session high-activity partition has IC 0.02616 versus 0.01641 in the
lower-activity partition. This is not a significant verified liquidity premium.
H2 fails the prespecified multiple-testing screen and cannot be promoted.

Secondary one-session ICs are 0.03187 under low realized volatility and 0.02730
under non-extreme absolute returns. These diagnostics motivate questions, not
new tuned strategies. High-volume-shock partitions have only about 41% of IC
sessions; extreme-return partitions about 13%. Some lack complete ten-session
blocks in a year, so bootstrap intervals are explicitly unavailable rather
than fabricated. Such subsets provide weak evidence for generalization.

Excluding corporate-event windows changes H2's one-session IC to 0.02568.
Its top-ten churn proxy is about 31%, still not executed portfolio turnover.
The apparent evidence is not concentrated solely in the lower activity group,
but source-unit uncertainty prevents any conclusion about real tradability.
