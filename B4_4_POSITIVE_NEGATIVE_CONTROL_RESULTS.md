# B4.4 — can the apparatus detect signal?

Executed [synthetic controls](research/forensic_b44/controls.py), isolated from historical data:24 securities,820 dates, AR(.6) features,20-session overlapping noise sums and a common cross-sectional shock. Target = strength×known current feature + independent future-window noise. Ridge fits the existing simple regression family on400 dates;20-date gap;400 later test dates. This tests regression/held-out alignment/IC/inference mechanics, **not exact replication of every B4.3 percentile-training or data-ingress component**. No historical alpha fit, new selected model or production parameter change.

| Known strength | Mean observed IC across12 seeds | Detections /12 |
|---:|---:|---:|
| 0 (null) | .011185 | 1 |
| .03 | .038666 | 6 |
| .10 | .102230 | 12 |
| .30 | .271873 | 12 |
| 1.00 | .668990 | 12 |

Detection requires positive lower40-date-block interval and two-sided HAC p<.05. Every replicate's interval, noise/signal setting and ground-truth own-feature population correlation are saved in [control_replicates.csv](outputs/b4_4/v1/control_replicates.csv). The common shock does not alter cross-sectional ranks; reported ground-truth correlation is for idiosyncratic relative outcomes. Confidence intervals and model-selection behavior need not match historical market conditions.

Strong relationships are detected; weak ones are not guaranteed. Null data yielded **one false positive**, not zero. With only12 replicates the rejection-rate resolution is8.33 percentage points; this is compatible with sampling variation and cannot establish calibrated5% size. The correct conclusion is that the controls do not show systematic inability to detect information or ubiquitous null significance—not that all errors have been ruled out. Wider null calibration would require a separately bounded audit extension, not automatic additional model search.

Historical circular/block-style target-date placebos preserve whole stock cross-sections rather than independently shuffling rows. Their limitations and nonsignificant associations are in [Ridge investigation](B4_4_RIDGE_SIGNAL_INVESTIGATION.md). Independent manually checkable ties and rank correlation examples, including rho=.8 for[1,2,3,4] versus[1,3,2,4], pass. Unavailable same-session/future timestamps are explicitly rejected by auditor invariants. Prefix perturbation and purged endpoint checks execute against actual saved inputs. These controls are not certificates for vendor vintage or survivor membership.
