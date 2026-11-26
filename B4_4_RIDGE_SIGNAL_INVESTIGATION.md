# B4.4 — Ridge is modestly interesting, not established alpha

Independent average-tie ranks and centered-vector correlation reproduce all544 common scored dates. [SciPy's definition](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html) is used only as a mathematical reference; its per-cross-section IID p-values are not used for financial inference. The independent implementation is `audit.ic`, not production pandas rank/corr code.

Ridge mean IC.04956634, median.06785875, SD.22419529. Independent40-date circular-block95% interval[−.002480,.106538], HAC SE.028111, two-sided p=.077858. The interval differs from B4.3 because the audit uses a different fixed bootstrap seed; HAC reproduces. Approximately64 effective dates by variance/HAC-SE ratio, not544 independent observations; this is a diagnostic estimate, not a literal count. Approximate80%-power detectable mean IC at conservative four-test Bonferroni size is.09387, well above the observed mean. Power calculations are normal approximations under the observed dependence, not prospective guarantees.

Year ICs:2021−.005213,2022+.023132,2023+.140760. Much of the positive level is concentrated in2023.26 nonoverlap dates give mean.027359 versus XGB.010377; too few for strong inference.

| Paired Ridge minus | Mean IC difference | 95% block interval | HAC p | Audit Holm4 |
|---|---:|---|---:|---:|
| XGB | .033818 | [−.002615,.067770] | .059584 | .119167 |
| Momentum | .114275 | [.020728,.200965] | .014734 | .044202 |
| Reversal | .040293 | [−.009156,.090567] | .111852 | .119167 |
| Vol-adjusted momentum | .126820 | [.033007,.216383] | .005352 | .021409 |

Ridge wins descriptively against XGB in all years, but that advantage is not conventionally significant after these retrospective comparisons. It exceeds the negative momentum/vol-momentum controls, not convincingly reversal or XGB. Its own positive level remains uncertain. MDE for Ridge−XGB is approximately.05994 versus observed.03382. A large p-value does not prove zero information.

Leave-one-stock-out means span.037220–.066752; each date still needs≥15 stocks, so availability can also change. No single security eliminates the positive mean, but shared survivor/data biases are not addressed. Reliable point-in-time sectors were not established, so sector-removal sensitivity is NOT ESTIMABLE rather than guessed. Using a volatility threshold fixed from2020, low-vol415 dates mean.053960 and high-vol129 dates.035431; both intervals include zero. [Sensitivity artifacts](outputs/b4_4/v1/ic_summary.json).

Saved standardized coefficients show consistent negative ret1/ret5, momentum-rank and volatility-rank contributions; downside volatility is positive. Vol60, beta, intermediate momentum and relative-strength signs vary. Correlated volatility/downside terms can offset one another, so individual coefficients are not causal factor discoveries. Same-date market-only features cannot directly distinguish stocks in a linear ranker, though they can affect pooled fitting. Ridge is not simply ordinary positive momentum. Within-date residual rank association after controlling momentum/reversal/vol-momentum is.040619, interval[−.025122,.098985], p=.192136: incremental attribution remains unsupported. No new fixed-factor alpha was designed to win this audit; existing simple controls supply that comparison.

Three circular target-date shifts80/160/240 give means−.018152,+.001196,−.041875 with intervals crossing zero. They preserve within-date cross-sectional outcomes/security labels and much temporal structure, but change alignment, coverage and nonstationary subperiods; they are diagnostics, not exact null p-values. [Placebos](outputs/b4_4/v1/historical_placebos.json).

Conclusion: retain Ridge as a **weak exploratory candidate for further evidence collection**, not a reproducible historical or independently validated prospective signal. Do not infer executable portfolio value from IC.
