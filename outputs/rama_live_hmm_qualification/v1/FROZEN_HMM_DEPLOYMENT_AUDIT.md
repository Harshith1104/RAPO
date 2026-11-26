# Frozen two-state HMM audited; current deployment input gate BLOCKED

The selected archived artifact is the **2023fold,2state** row of `outputs/b4_3/v2/hmm_diagnostics.json`, file SHA256 `55ddfd8410bb8c2f4fd6ffc1be5df0aac75f921866f39bc9735aa4243d75a430`, canonical selected-row SHA256 `e520a871db142b81352b313f4b895fe48a39b6289ed752d805792acc10932889`. Parameter cutoff is **31December2022**;1312complete training observations in8contiguous runs,23iterations, no smoothing. Minimum500training rows describes the existing fit; this mission did not fit or change the model/scaler.

Transition matrix, in saved training-log-volatility state order:

```text
[[0.9842940909524373,  0.015705909047562746],
 [0.01895076647619726, 0.9810492335238027]]
```

Stored initial prior is `[0.6235706927614997,0.3764293072385004]`, used at the original first training session without a preceding transition. It is **not a current probability**. The saved emission means,2x3x3diagonal covariance matrices, initial prior, transition, state order and training-only scaler are complete in `frozen_HMM_requirements.json`; dimension/finiteness/probability/positive-covariance checks pass. Stored arrays are already reordered; a second permutation would break their meaning.

Exact observation order from `research/b4/pilot.py::features`:

1. `market_return`: equal-weight mean of qualified daily price returns across the **original36-name universe**, only when>=30valid names.
2. `log_vol20`: natural log of sample SD(ddof1) of20consecutive finite market means; no shortened window or zero-volatility logarithm.
3. `dispersion`: sample cross-sectional SD(ddof1), also requiring>=30valid names.

Frozen center `[0.0008042757944093983,-4.740728651149041,0.015699218555980818]`; scale `[0.011532966607710563,0.42768050006800495,0.005810098828405261]`. No current normalization fit is allowed. Raw-close corporate-action/identity masks must match the existing source convention. The15-stock S2investment pool is distinct from this36-name regime-observation population; choosing a convenient best30subset would change the feature definition.

The original complete-run EM fit separated missing training sequences. **Subsequent inference behaves differently:** `research/nse_alpha_repair/filtering.py::forward_filter` follows every admitted session, marginalizes observed Gaussian dimensions, and applies transition-only propagation for genuinely known absent emissions. It does **not reset** after a gap. Holidays outside the explicit clock consume no transition. Unavailable/unqualified market history must not be relabeled as a genuine missing emission to manufacture a posterior. This corrects any generic earlier description implying a reset rule.

The saved same-model filtered file extends through29December2023 and can be identified by source/model binding. It supplies a historical terminal candidate, not a current state. A qualified full clock and observation continuation to30October2026, or an independently justified full same-model replay, is absent. In particular,1January–1May2024lies before the admitted621-session suffix, and the broader historical path is not source-qualified. A fresh stationary/start-prior restart in2026is not the frozen continuation rule.

S3uses one next-session transition `filtered_cutoff @ transition`. The pilot's two-transition outcome moments are a different diagnostic horizon and must not be substituted. The conditional covariance needs causal state weights on the exact537S2risk dates,>=126matched finite rows, per-state probability mass and effective support>=50, and126-row pooling toward the global covariance. No current parameters, probabilities or conditional support were inferred from archived2023states.
