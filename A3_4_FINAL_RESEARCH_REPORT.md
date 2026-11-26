# A3.4 staged research report

Date: 2026-10-21. Completed scope: **Stage 0 forensic diagnosis**.
Decision: **STOP before Stage 1 under the brief's explicit correctness gate**.

The archive explains an economically plausible failure: the HMM took less equity
risk and missed rebounds without improving the underlying rankings. On the
exposed 2024–2025 archive, momentum's HMM overlay loses 5.276 percentage points
of summed daily arithmetic return versus its base. Average market exposure and
market timing explain 4.056 points; fees explain 0.091 points. These are
descriptive, exactly reconciled contributions, not new causal alpha estimates.

Four finding groups block further strategy evaluation: HMM transition/refit
state handling; report-refresh bypass of the final-run guard; split-adjusted
source OHLC described as raw execution prices; and missing held prices treated
as zero return. Four strict expected-failure fixtures reproduce mechanical
defects. The historical price evidence is exported separately.

The previous assertion that final performance executed exactly once cannot be
supported: the archived reporting-refresh path executes final backtests again.
This audit leaves every A3.3 result and report untouched and records the
qualification in this new phase. No evidence of new parameter selection from
those repeats is claimed.

All new research is labeled historical exploratory. Stage 1 has zero trials
and no initial signal performance is claimed. Stages 2–4 have not started. The
eleven report files distinguish completed diagnostics from planned/deferred
work; their existence does not imply completion of those stages.

Recommended next stage: a versioned correctness repair with tests for HMM
initialization and missing emissions, read-only report regeneration, execution
price/corporate-action provenance, and missing-price policy. Reassess the gate,
then freeze and run the six H1–H4 historical signal candidates using 2017–2023.
The strongest future model may be a simple reversion or volatility baseline.
