# Stage 2 research gate decision

Stage 2 / stage2-risk-v1. Predictive research only; no trades, investment P&L, portfolio, or alpha claim.

| gate | result |
| --- | --- |
| A | PASS_CONDITIONAL_DAILY_VENDOR_RESEARCH |
| B | PASS |
| C | PASS |
| D | PASS |
| E | FAIL |

| model | target | passes_all_baselines | sufficient_events | all_fits_healthy |
| --- | --- | --- | --- | --- |
| H1 | event_1 | False | True | True |
| H1 | event_5 | False | True | True |
| H1 | variance_1 | False | True | True |
| H1 | variance_5 | False | True | True |
| H2 | event_1 | False | True | True |
| H2 | event_5 | False | True | True |
| H2 | variance_1 | False | True | True |
| H2 | variance_5 | False | True | True |

No HMM meets the prespecified incremental-value gate across both variance and downside tasks. Do not promote HMM into portfolio risk allocation. Individual favorable metrics, if present, do not override this outcome.

Recorded 21 model/fold trials, 78 target/fold evaluations, six historical HMM fit attempts and 36 paired comparisons; all retained. Existing negative portfolio and Stage 1 alpha findings remain unchanged.

Gate A is conditional on daily vendor data and nominal close availability, not certified point-in-time revisions/publication timing. Unverified executable quotes remain blocked regardless of the statistical result. No fresh final holdout exists here, no acquisition occurred, and no strategies, overlays, stock models or website were built. Stop after Stage 2.
