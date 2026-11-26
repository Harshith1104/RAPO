# AX1 — Actual baseline evidence and prediction status

AX1 new market forecasts: **0**. Qualified out-of-sample decision dates: **0**. `AX1_NEW_predictions.parquet`is an explicitly empty schema-bearing table, not a zero-forecast strategy. No primary candidate/reference ICcomparison was executed.

Read-only reproduction of 104250 already-saved B4.3 score rows gives mean Ridge IC **0.0495663359691228**, XGBoost **0.0157487456627259**, reversal **0.0092732220502044**. The first two match the forensic audit to numerical precision. This verifies old reporting/math only. It does not establish Ridge significance, independent data vintage, tradable alpha or a new AX1 result. `archived_date_IC.csv`is explicitly an archival check.

The old saved Ridge predictions use year-specific fold coefficients, whereas B1 is one frozen 2023 artifact. They are **NOT COMPARABLE AS IDENTICAL MODELS** and old ICis not substituted for B1's unexecuted AX1 score. Old RAMA-X uses one-session beta-residual labels and 40 names; old RAMA-Rank uses 20-session price labels and 36 names. Their reported metrics cannot be directly merged. `comparison_bridge.json`records all differences. Existing HMMnegative findings and uncertain Ridge superiority remain intact.
