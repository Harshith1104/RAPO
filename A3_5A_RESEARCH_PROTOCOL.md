# Stage A protocol and stopping rule

A3.5A / Stage A v1. **Historical input gate BLOCKED.** Numerical unit-test components only; no NSE forecasting experiment, covariance evaluation, allocation or trading result.

The user requires independently verified adjusted analytical returns and explicitly says to stop after Stage A if inputs are not qualified. Stage 2.5's unchanged CertifiedStore rejects analytical_return; independently verified return count is zero and Stage 2.5D's verified analytical-return product is empty. Internal vendor consistency used in earlier research is a WEAKER capability and is not relabelled verified for this request. No raw_* or adjusted_close fallback. Two isolated official price dates do not establish a qualified return chain.

Frozen config: research/nse_forecast_a35/protocol.json, copied with SHA into frozen_protocol.json before the audit/fixture demonstration. Potential development folds are 2021/22/23 after initial 2017–2020 training; NONE ran. 2024–2025 remains exposed and excluded. No seeds, bounds, ridge or signal windows selected against market results.

Seven numerical definitions: historical mean, pooled shrinkage, compounded three-session reversal, low-vol63, vol-adjusted momentum126, residual reversal3 negative comparison, fixed 50/50 robust combination of pooled shrinkage and calibrated reversal. Baselines are not assumed profitable; prior Stage1 failures and Stage2 HMM Gate E failure remain preserved.

Daily simple decimal returns; one-session forecast horizon after decision-close d. Conservative availability permits data through previous canonical session d−1 only. Forecast target is d+1, so signal at s=d−1 uses calibration label r(s+2). Historical labels must be completed through d−1; no same-day release assumptions or live receipt timestamps. Unknown historical revision/publication vintages remain a separate blocker.

126 minimum nonmissing observations, trailing 252 session slots, missing not zero-filled. Bound expected returns at ±.02 per session; flag clipping. Ridge denominator penalty10 is fixed, not tuned. Chronological/capability mechanics are tested on clearly synthetic fixtures, not used to infer market performance. Stages B/C/D are NOT STARTED.
