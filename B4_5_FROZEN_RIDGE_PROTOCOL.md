# B4.5 — frozen Ridge protocol

**No model was fit, retuned or promoted.** The saved B4.3 `ridge_2023.json` is reused as an explicitly stale exploratory baseline. Its original file is unchanged.

Final freeze: **2026-10-23T16:34:50.704328Z**. Ledger commitment: `4541d37982d2e8771160c277fb43f3300015a61abc8b7d57d3533b226090774b`.

[Final freeze manifest](outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json), [model/processing hashes](outputs/b4_5/v1/snapshots/final-v1/model_hashes.json). Earlier development freezes remain append-only, OFF, with no issued predictions; only the latest frozen commitment may issue new observations. They are not additional performance trials.

- Candidate: existing Ridge, regularization parameter100, historical fitted coefficients, intercept, imputation and scale preserved.
- Training dates: 2017-07-21 through2020-11-13; training label-end boundary precedes2021. Prior validation/selection history remains retrospective and exploratory.
- Frozen feature schema: the existing15 `research.rama_rank.core.FEATURES`, unchanged causal one-session shift and126-return minimum. Missing-indicator positions are reconstructed from the original training-only panel, not newly fitted.
- Comparator: fixed20-session momentum from the identical feature matrix and eligible cross-section. Optional XGBoost omitted to keep one predeclared paired comparison; no new XGB configuration.
- Population: original40 stocks; four unresolved ISIN chains excluded, leaving36 frozen candidates. Minimum15 eligible stocks; no ranking claim from the two-stock pilot.
- Basis: consistent unadjusted **price** returns on supported action-free intervals. No dividend-inclusive total-return claim. Historical model training is not newly independently certified.
- Current missing/nonfinite features, unsupported identities/actions, excessive discontinuities, changed artifacts/code and insufficient calendars cause abstention.
- Cadence: explicit operator invocation after stable completed cutoff data, strictly before the next signal session opens. No retrospective prediction backfill.
- Horizon:20 explicitly enumerated qualified sessions; no calendar-day approximation.

A read-only arithmetic check reconstructs20 existing archived2023 scores from the saved parameters and original feature rows: **maximum absolute error0.0**. See [receipt](outputs/b4_5/v1/frozen_arithmetic_check.json). This is reproduction of stored arithmetic, not a new historical experiment. Synthetic fixtures separately exercise the production feature builder and frozen inference; no historical strategy backtest or profitability calculation ran.

B4.4's historical Ridge IC0.0495663359691228 remains exploratory. Ridge-minus-XGB HAC p≈.05958, retrospective Holm p≈.11917 and an interval including zero do not establish superiority or financial alpha. B4.5 does not reinterpret those findings, reuse exposed2024–2025 as a fresh holdout, or retrain HMM/MVO.

Prediction fields bind experiment/model/universe hashes, data event hashes, feature cutoff/availability, input matrix hash, source revisions, exact scores, exclusions and anchor bars. Replay uses those original references, never mutable latest bars. Every feature availability instant must precede generation, and generation precedes the first outcome session's opening. Snapshot-head validation prevents source/identity/calendar updates racing a commit.
