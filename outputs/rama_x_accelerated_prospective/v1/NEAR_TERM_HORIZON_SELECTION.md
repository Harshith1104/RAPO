# Selected horizon: five actual sessions

The new mechanism is weekly reversal after temporary liquidity demand or price pressure, controlled for an older continuation score. [Lehmann's primary weekly-reversal study](https://www.nber.org/system/files/working_papers/w2533/w2533.pdf) motivates the timescale. [Lo and MacKinlay](https://www.nber.org/papers/w2977.pdf) show why cross-security lead–lag can also generate contrarian profits. Neither paper establishes NSE profitability, uniquely identifies overreaction or guarantees results net of costs. Raw papers and hashes are retained.

| Design possibility | Mechanism, dependence and cost tradeoff | Decision |
| --- | --- | --- |
| 5 sessions | Fits weekly transient pressure; d-2 reduces last-close exposure but may let reversal decay; high relative costs; daily labels still overlap | Sole primary |
| 10 sessions | Could capture slower effects but dilutes this specific mechanism and increases overlap | Design alternative only |
| 20 sessions | Better aligned with longer persistence and lower relative turnover, but poorly matched to weekly reversal | Preserve old study separately |

No horizon was backtested here. The old 12–2 momentum feature is not simply attached to a shorter label. New baseline: older 20-session log total return ending five sessions before the information session. New challenger: a fixed equal blend of its cross-sectional rank and negative recent five-session return rank. Twenty-six total-return levels suffice for features, but 60-session liquidity dominates warmup.

Both arms use identical qualification, cohort and observed labels. There is no fitting or coefficient search. This sacrifices a learned baseline and asks a narrower question. Removing long lookback/training/split reservations drives the acceleration; shortening a label alone would barely alter the old seven-year design. Costs, risk exposure and lead–lag remain competing explanations. Negative or near-zero IC remains reportable.
