# Input gate and chronology status

A3.5A / Stage A v1. **Historical input gate BLOCKED.** Numerical unit-test components only; no NSE forecasting experiment, covariance evaluation, allocation or trading result.

Stage A audit references/hash values and exact loader error are in data_capability_audit.json. Independently certified adjusted returns: zero. Verified-return product rows: zero. Historical forecasts: zero. Historical fold metrics/paired comparisons: NOT_RUN. This is a capability failure, not evidence that a forecaster won/lost.

Numerical chronology tests mutate all observations from decision-session onward and require unchanged outputs, verify previous-session availability and next-session target, completed calibration ends, no nonexistent future session, no duplicate timestamps, daily-unit consistency and deterministic model outputs. These prove selected mechanics on fixtures, not point-in-time integrity of the underlying vendor data.

No training/tuning used 2024–2025. Prior exposed evaluation not renamed a holdout. Planned 2017–2023 model comparisons were NOT launched. No overlap/dependence-adjusted inference is claimed. Registry lists seven unselected numerical definitions, zero historical trials/fits and explicit B/C/D NOT_STARTED states.

Reproduce: `.venv/bin/python run_nse_a35_stageA.py` (completed output returns read-only status); `.venv/bin/python -m pytest research/nse_forecast_a35/tests -q`. Do not invoke old research runners or refresh old trial results. New input qualification requires explicit evidence review and a NEW protocol/output version, not a flag to resume the frozen blocked study.
