# A3.4 Stage 0 — HMM failure diagnosis

Date: 2026-10-21. Status: **STOP — correctness and research-integrity findings**.
Stage 1 has not run. This follows the brief's instruction to stop if Stage 0
finds integrity or point-in-time correctness problems.

## Evidence and preservation

This audit reads the A3.3 archive, qualified 2017–2025 panels, and legacy source.
It does not rerun historical portfolio experiments or fit new HMMs. SHA-256
checks confirm that all 69 inventoried A3.3 files remain unchanged. Archived
negative results remain the record of that methodology. Every 2024–2025 audit
observation is labeled `NON_PRISTINE_PREVIOUSLY_EXAMINED_2024_2025`.

## Findings that block new research

1. **HMM state propagation and refit initialization.** In
   `research/nse_alpha/regimes.py:112`, each annual test filter starts from
   `startprob_`; it does not carry the historical training-terminal filtered
   posterior into the segment. At line 116, missing feature rows skip both the
   emission update and the Markov transition. Forecasts therefore freeze on
   missing sessions. All 32 missing rows in each archived model have unchanged
   forecasts. A synthetic asymmetric-transition fixture reproduces the error;
   a second fixture exposes the refit initialization mismatch. Missing emissions
   should still advance the hidden-state distribution once per elapsed modeled
   session. The impact of corrected propagation on trading results is unknown.

2. **The final-run guard does not cover report refresh.**
   `research/nse_alpha/experiment.py:500` includes the final period in the refresh
   loop; line 509 invokes `_backtest_set`, and lines 510–511 overwrite its summary.
   This path bypasses the final receipt guard. A mocked test intercepts this
   exact call without running an NSE backtest. The previous conversation also
   records execution of `--refresh-reports` after the first final run. Therefore
   the earlier claim that final performance was evaluated exactly once is not
   supported. Repeating the same frozen configuration is not evidence of new
   hyperparameter tuning, but it invalidates the execution-count claim. An
   append-only run log is absent, so the complete historical run count is unknown.

3. **Execution-price provenance is insufficient.** The panel maps supplier
   `open` to `raw_open`, but documented split dates already have continuous
   source OHLC: TATASTEEL's 10:1 split on 2022-07-28 has source open/previous close
   ratio 1.0225; NESTLEIND's 10:1 split on 2024-01-05 has ratio 1.0156; WIPRO's
   2:1 event on 2024-12-03 has ratio 1.0105. These are evidence of split-adjusted
   source prices, not verified contemporaneous raw quotes. Adjusted return
   research may still be useful, but actual share quantities, rupee minimums,
   dividend handling, and historical quote execution cannot be certified from
   the labels alone. Export: `stage0_split_price_evidence.csv`.

4. **Missing held-price accounting continues with assumed zero returns.**
   `research/nse_alpha/backtest.py:72` logs a missing held overnight price, then
   line 78 fills it with zero return. Intraday missing returns receive the same
   treatment. The synthetic test shows the run continues rather than rejecting
   the affected interval or enforcing a documented stale-mark/no-trade policy.
   This is a latent correctness defect; archived final constraint logs do not
   demonstrate that it affected the reported final results.

These are four finding groups with five symptoms. Four strict expected-failure
tests demonstrate the two HMM symptoms, refresh bypass, and missing-price
behavior. Price provenance is separately supported by the historical data export.
Expected failures are unresolved defects, not successful correctness checks.

## Reconciled P&L decomposition

The audit reconstructs prior-close holdings from archived weights and NAV,
applies overnight returns, inserts archived signed open trades, applies
intraday returns, and subtracts archived fees. Maximum daily reconciliation
error is **5.97e-16** across validation and final archives.

The following values are **percentage points of summed daily arithmetic return**
over the exposed 2024–2025 period. They are not compounded returns or annualized
alpha. Each row is HMM minus its identical base strategy.

| Matched strategy | Net difference | Average exposure level | Exposure timing | Stock-selection residual | Fees |
|---|---:|---:|---:|---:|---:|
| Momentum | -5.276 | -1.906 | -2.150 | -1.129 | -0.091 |
| Multi-factor | -3.052 | -1.941 | -0.601 | -0.509 | -0.002 |
| Robust MVO | -5.701 | -1.707 | -1.593 | -2.300 | -0.101 |

Exposure level uses ex-post average sleeve exposure only for descriptive
attribution. Timing is the deviation from that mean multiplied by market
overnight/intraday returns. The remaining stock-sleeve contribution is a
selection residual: it includes stock-specific timing, execution constraints,
and drift. It is not a causal factor alpha estimate. All market legs are
available for the archived final interval.

Momentum's exposure level plus market timing explain about 77% of the shortfall;
fees explain about 2%. No changed ranking rule was introduced by the HMM: it
scaled the same target stocks. Realized holdings differ because turnover limits,
cash funding, and target changes affect execution paths.

## Fifteen diagnostic questions

| Question | Evidence and interpretation |
|---|---|
| Posterior stability | Inverted archived next-state forecasts through each saved transition matrix to recover filtered posteriors; inversion error below 9e-16. This is algebraic archive recovery, not smoothing or refitting. Hard forecast states switch 1–10 times/year for the two-state model. |
| Transition calibration | True hidden states are unobserved. Transition probabilities cannot be calibrated against Viterbi labels as observed truth. No observable event-probability model was exported, so Brier/log-score calibration is not established. |
| Persistence/duration | Two-state geometric implied durations range 11.6–90.9 modeled sessions; three-state durations 14.6–91.4. Descriptive runs are exported; duration misspecification is not established. |
| Future volatility | In 2024, two-state risk rank correlates 0.727 with current 21-session volatility but -0.316 with next-five-session RMS volatility. In 2025 those correlations are 0.738 and 0.388. Predictive stability is weak. |
| Future stock returns | In the exposed period, defensive-state rows precede +1.12% average five-session equal-stock returns versus +0.057% in calm-state rows. This is a descriptive rebound/opportunity-cost association, not a tested tradable effect. |
| Expected-return error | Annual trailing shrunk means show 19–36 percentage-point RMSE versus following-year arithmetic means; rank IC changes sign. These are estimation diagnostics, not HMM conditional means, because the old overlay did not estimate those. |
| Covariance stability | Annual Ledoit-Wolf estimates change materially; relative covariance changes reach 2.98 in 2021. Regularization reduces numerical problems but does not remove economic estimation error. |
| Turnover from regimes | Momentum annual turnover rises 5.03 to 5.31; MVO 4.58 to 4.91; multi-factor remains about 6.10. Extra fees are smaller than lost exposure contributions. |
| Confidence/entropy | Two-state average inferred filtered entropy is 0.123 in 2024 and 0.020 in 2025; maximum probability averages 0.965 and 0.995. High posterior confidence did not establish predictive usefulness. |
| Cash | Average momentum exposure falls 97.62% to 88.17%; multi-factor 95.43% to 85.81%; MVO 97.82% to 89.36%. Cash earns zero in the old simulator. |
| Beta | Momentum beta falls 1.153 to 1.062; multi-factor 0.988 to 0.898; MVO 0.842 to 0.777. This is consistent with less market risk. |
| Risk-return tradeoff | Momentum volatility falls 17.44% to 16.25%, while CAGR falls 4.33% to 1.77%; multi-factor 14.23% to 13.06% with CAGR 9.43% to 7.92%; MVO 12.49% to 11.61% with CAGR 8.77% to 5.77%. |
| Rediscovering volatility | Strong contemporaneous volatility associations and weaker/unstable forward associations support this concern. No incremental risk forecast win over EWMA has been demonstrated. |
| Annual refits | Annual initialization discards training-terminal posterior; state training allocations and transition durations change. Separate initialization effects from genuine model drift before increasing complexity. |
| Semantic labels | Sorting a training risk score is not proof that states are economically identical across refits. Defensive training mean returns are positive in every two-state fit from 2022 onward. Defensive cannot be assumed to mean negative expected return. |

Five-session labels overlap. The audit purges labels crossing the 2023/2024
research boundary and the incomplete dataset tail. Correlations and conditional
means remain descriptive; no independence-based significance test is reported.

## Decision

Stop before Stage 1. First implement a versioned correction layer with explicit
HMM clock/initialization, a read-only report path, verified execution-price and
corporate-action conventions, and missing-price policies. Preserve the A3.3
archive and label any corrected historical rerun as a new exploratory experiment.
Then run the prespecified 2017–2023 Stage 1 candidates. Stages 2–4 require later
gate decisions; no fresh holdout has been acquired or evaluated.
