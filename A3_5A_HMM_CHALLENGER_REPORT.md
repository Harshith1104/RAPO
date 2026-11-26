# Stage D not started; HMM not promoted

A3.5A / Stage A v1. **Historical input gate BLOCKED.** Numerical unit-test components only; no NSE forecasting experiment, covariance evaluation, allocation or trading result.

Existing Stage2 Gate E FAIL remains in force. No new HMM fit, state covariance, HMM-conditioned allocation, filtered/smoothed comparison experiment or challenger integration was run. No production HMM retraining or promotion.

Only after qualified Stage A/B/C inputs and correctness gates could a later research-only challenger use repaired filtered posteriors, new-model terminal refilter, transition forecasts, regularized state moments and same-date matched baselines. Existing repaired filtering regression tests continue to run, but that is NOT validation of a new covariance challenger.
