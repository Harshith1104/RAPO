# NSE A3.2 Data Quality Report

Assessment date: 2026-10-20

## Qualification policy

Classification is per symbol, series, and session. Parser success is necessary
but not sufficient.

**QUALIFIED** requires all of the following under the default policy:

- session completeness explicitly confirmed by supplied metadata;
- at least 1,000 observations;
- no missing/duplicate order references, modification/cancellation anomalies,
  quantity reconciliation failures, crossed states, invalid timestamps, invalid
  tick events, or caller-declared missing session dates;
- no locked states;
- no more than 5% of observations blocked by the A3.1 execution-quality gate.

**PARTIAL** requires at least one gate-open interval, no rejection-level
integrity defect, and no more than 95% blocked observations. It permits limited
descriptive work only; execution evaluation is disabled.

**REJECTED** applies when no interval is usable, a severe integrity defect is
present, a caller-supplied expected session is missing, or more than 95% of
observations are blocked. Rejected data remain catalogued and auditable.

The thresholds are operational safeguards, not proof of statistical validity.
They are configurable for controlled tests, but lowering them does not make poor
data scientifically adequate.

## Available official sample

Only the official one-day CM sample dated 10 April 2024 is actually available.
The catalogue parsed 300,000 order records and 300,000 trade records into 625
symbol/series instrument-session entries.

| Metric | Result |
|---|---:|
| Trading sessions | 1 |
| Instrument-series entries | 625 |
| Qualified | 0 |
| Partial | 74 |
| Rejected | 551 |
| Total observations | 600,000 |
| Blocked observations | 580,551 (96.7585%) |
| Gate-open observations | 19,449 |
| Gate-open observations in Partial entries | 1,222 |
| Gate-open observations excluded inside Rejected entries | 18,227 |
| Execution-permitted observations | 0 |

Aggregate reconstruction anomalies are:

| Condition | Count |
|---|---:|
| Missing buy/sell trade references | 510,639 |
| Duplicate active order references | 180 |
| Combined reference-integrity count in catalogue | 510,819 |
| Missing modification references | 0 |
| Missing cancellation references | 0 |
| Quantity reconciliation failures | 469 |
| Crossed-book states | 527,101 |
| Locked-book states | 4,058 |
| Timestamp regressions | 0 |
| Detected tick violations | 0 |

The zero tick-violation count is not proof of correct ticks: the sample did not
supply a complete effective-dated instrument reference catalogue, so no rule was
invented. Similarly, unexpected-session-gap count is zero because no licensed
trading-calendar expectation was supplied; session completeness remains
`unknown`, not `true`.

The selected `b11NSETEST/EQ` entry remains PARTIAL: 234 observations, 184
blocked, 50 gate-open, 81 locked states, no missing references or reconciliation
failures, and unknown full-session coverage. It is suitable only for the
already-labeled illustrative software demonstration.

## Integrity and quarantine behavior

- SHA-256 is always computed; provider MD5/SHA-256 sidecars are verified when
  supplied. Missing expected checksums are serialized as JSON `null`.
- Missing companions, wrong date pairing, checksum mismatches, duplicate file
  content, unsupported record lengths, parser failures, and corrupt compressed
  streams create a non-destructive quarantine audit marker.
- Raw source files are not deleted or silently corrected.
- Per-file checkpoints are durable and bind path to digest. A changed file is
  revalidated as an incremental update rather than incorrectly skipped.
- Historical books are created per session in qualified replay, preventing
  stale orders from crossing a day boundary.

Detailed entries are in `NSE_A3_2_DATA_CATALOGUE.csv` and JSON/Markdown companion
exports. Raw data are excluded from Git.
