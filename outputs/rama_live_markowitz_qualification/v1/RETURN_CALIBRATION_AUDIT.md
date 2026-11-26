# Current expected-return admission: BLOCKED

A real frozen calibration candidate exists. It is mathematically deployable without refitting and without future current-session labels. Being associated with the 2023 outer fold does not itself expire it. This audit does not replace it with score normalization or a guessed mean vector.

The exact archived S2 chain in `research/rama_rank/run.py`, `core.py`, `risk.py` and `research/btp_strategy_demo/v1/core.py` is:

```text
cs = rank(Ridge score, pct=True) - 0.5
raw slope = dot(cs, centered forward20 price return) / (dot(cs, cs) + 100)
frozen slope_20 = raw slope * 0.1
mu = clip(cs * frozen slope_20 / 20, -0.002, 0.002)
```

At inference, percentile ranks are computed on the exact S2 risk-eligible pool. The calibration target subtracts the same-date calibration cross-section mean. Thus mu is a daily decimal **active price return**, using the existing first-order division by20; it is not an absolute return, annualized rate or compounded wealth forecast. Fixed 90% exposure makes the common cross-sectional offset irrelevant to allocation ordering, but an active-return estimate must still be labeled correctly. No expected total portfolio return is claimed.

The selected Ridge2023 row in `outputs/b4_3/v2/calibration.json` has slope20 **0.0005129248351150667**, residual SD20 **0.0678742266585428**, horizon20 and shrinkage0.1. It was calibrated on **4,400 pairs /162 dates**, beginning3January2022, with labels ending30December2022. Model training decisions end19October2020 and training labels end13November2020; validation begins1January2021 and its labels end3November2021. Outer evaluation starts2January2023. These chronological splits precede the current cutoff; outer evaluation labels are not needed at deployment. The archived residual statistic is descriptive, not a current uncertainty certificate.

Artifact SHA256: `70cdd360cb11e2e5545507b603f6ca034ce322fee0abb9b73ca9f59b12dd6475`. Selected-row SHA256 (sorted compact JSON): `a96c2992f16885d33004bc5ef68c3fc557158a968512eb514c15135cf353838e`. Frozen Ridge file SHA256: `e4e785284479ef8774b148ab28450286f63fe098a9bbc35e3af38fddb2b8adc1`; canonical feature/model artifact hash: `60575d38a59b9146f96250800518c58138e07c2ab3c904a11396a8c7f976ece4`. Input manifests bind the exact code, calibration and splits. Original source publication times remain unknown: the saved artifact is known to be available by this audit, not retrospectively asserted to have been available at its data endpoint.

The same frozen Ridge family and feature contract are confirmed. Current Rank admission supports ranking on the bounded B48 event-screened raw-close input basis. It does **not** establish that held-out2022 cross-sectional return magnitudes transport to the current15-name source/masking basis. Historical calibration membership is determined by available20-session labels, whereas deployment percentiles must use the independently admitted current risk pool. Current risk eligibility yields **zero stocks**, so that pool cannot yet be formed. No current calibration pairs, current mean vector or out-of-sample calibration accuracy are established by the15 saved scores.

The precise outstanding review is therefore the applicability of this selected frozen mean map to the current source/label convention and eventual risk cohort: comparable action/identity masks, price-return target, cross-sectional selection and scale. The existing current Rank review does not cover these mean-magnitude claims, and the present insufficient history cannot support a current risk-cohort assessment. This is a scientific evidence gap, not a request for a new personal approval or a mandatory model refit. A justified read-only compatibility assessment may admit the existing map; a review JSON alone supplies no evidence. If it cannot justify transport, a separately specified research mission would be needed. Current `mu` remains **null**.
