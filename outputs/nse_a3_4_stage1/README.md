# Stage 1 predictive research exports

All results are NON_EXECUTABLE_FIXED_PANEL_HISTORICAL_EXPLORATORY. No trading
NAV, orders, prices of hypothetical executions, strategy Sharpe, profits or
transaction costs have been generated. Dates used for research are 2017–2023;
the evaluation folds are 2021–2023.

- `v1/`: immutable initial frozen 180-analysis research run, signals, labels,
  fold/pooled/monthly IC, uncertainty, action sensitivity, and data quality.
- `original_reference_controls/v1/`: twelve additional mandatory original
  compounded-return control analyses; expanded 64-test and 12-pair adjustments.
- `reporting/v1/`: saved-result coverage, stability/exposure, and descriptive
  complete-case audits; these do not change the frozen screen.
- `provenance_bounded_check/`: two failed official quote requests, retained
  without retries or claimed verification.
- `validation/v1/`: full Python/C++ command logs, JUnit and code/input hashes.
- `gate_decision.json`: current research/price-provenance decision.

None of the six new primary signals passes the predictive screen. Ordinary
three-day reversal is the tentative simple control for future independent
predictive observation. No next research stage has started.

Source attribution: Aswin V, indian-market-historical-data, repository revision
71cce270fbdcca7f94f360f41f3e423725c9734a. The dataset is used under its personal,
noncommercial and educational research licence, reproduced under `attribution/`.
The separate official quote-verification requests identify NSE as their source;
they produced no verified quote files.
