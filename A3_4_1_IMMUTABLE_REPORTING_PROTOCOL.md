# A3.4.1 immutable evaluation and reporting protocol

Evaluation and reporting are separate APIs. `record_evaluation` records an
already explicitly evaluated result; it does not fit a model or execute a
strategy. No historical evaluation was performed in this phase.

Each evaluation receives a unique run ID, UTC execution timestamp, dataset
SHA-256, canonical configuration and hash, code version, engine version,
evaluation boundaries/kind, holdout classification, and artifact checksums.
The run directory is created exclusively; an existing ID cannot be overwritten.
An append-only registry records its receipt checksum, kind, and timestamp.
Repeated executions with identical configurations receive separate IDs.

`read_run` validates the receipt against that registry and all saved artifact
hashes. `render_report` reads only those artifacts. Missing or changed artifacts
fail clearly. Report destinations cannot overwrite run artifacts or the trial
registry. Report output is byte-stable for identical saved inputs.

This is application-level immutability with checksum verification, not a claim
of operating-system WORM storage or protection against someone rewriting all
files and registry entries outside the API. Incomplete publication does not
produce an accepted registry/receipt pair and cannot be used as a complete run.

## Existing A3.3 reports

The repaired `run_nse_a3_3.py --refresh-reports` calls `report_legacy_archive`.
It verifies the saved validation/final summary bytes against the pre-repair
checkpoint, then writes a presentation under `outputs/nse_a3_4_1/reports/`.
It imports no old experiment module and never fits HMMs, computes signals,
selects parameters, or invokes a backtest. Missing summaries fail instead of
being reconstructed. The old automatic evaluator entry is disabled in this CLI.

The archived A3.3 library still contains its original faulty refresh function
for forensic reproduction. It is not the version 2 reporting API. The old
library, checkpoint source, frozen configuration, and research artifacts are
retained without silently migrating results.

2024–2025 is always labeled previously examined/non-pristine. A corrected
retrospective run could only be a separately recorded exploratory experiment;
this release does not admit a fresh-holdout classification.
