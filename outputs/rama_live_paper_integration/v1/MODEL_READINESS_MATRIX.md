# Per-strategy readiness

| Strategy | Implemented code | Available frozen model | Complete PIT features | Qualified live eligibility | Shadow evaluation | Supervised virtual execution | Real brokerage execution |
|---|---|---|---|---|---|---|---|
| RAMA-Rank | Typed admission/status + tested exact Ridge numerical adapter | Yes, pinned 2023 Ridge and feature protocol; current compatibility unqualified | No | BLOCKED | Yes, explicit blocked diagnostics | Disabled | Technically absent |
| RAMA-Rank + Markowitz | Typed admission + existing constrained solver adapter | Ridge and archived calibration exist; current calibration/risk applicability unqualified | No | BLOCKED | Yes, explicit blocked diagnostics | Disabled | Technically absent |
| HMM-conditioned Markowitz | Typed admission + existing forward-filter and solver adapters | Archived parameters/scalers exist; current terminal/basis compatibility absent | No | BLOCKED / probabilities NOT_ESTIMABLE | Yes, explicit blocked diagnostics | Disabled | Technically absent |
| RAMA-X combined | Typed blocked interface; no replacement heuristic or claimed current X4 deployment adapter | Historical components exist; complete qualified current deployment bundle absent | No | BLOCKED_MODEL_INCOMPATIBILITY plus missing inputs | Yes, explicit blocked diagnostics | Disabled | Technically absent |

Production presently computes source/identity/freshness/session eligibility, snapshot hashes, frozen-source bindings and refusal diagnostics. It computes no current model forecast, ranking, HMM probability, covariance, target or order. Numeric adapters were exercised only on synthetic fixtures. SHADOW_READY is not claimed for any strategy. Genuine prospective evidence, statistical promotion and paper execution are separate gates; no change to one is inferred from implementing this page.
