# NSE A3.1 Data Readiness Report

Date assessed: 2026-10-20

## Available data

The available official NSE CM sample is one synthetic/example archive for one
date, not a licensed multi-session research panel.

- Archive SHA-256:
  `0469792bafa2320814edc526cfb2af50e7144d80c294a535666376b0d647bdb4`
- Orders: 300,000 records
- Trades: 300,000 records
- Index records: 22,500 (not used by the A3.1 execution app)
- Parsed layout: documented pre-v1.13 full CM layout for 2024-04-10

Raw files remain outside the repository. Only derived diagnostics are retained.

## Whole-sample reconstruction

The prior A2 all-instrument reconstruction reports:

| Condition | Count |
|---|---:|
| Duplicate active orders | 180 |
| Missing buy trade references | 255,628 |
| Missing sell trade references | 255,011 |
| Executions exceeding recorded order remainder | 469 |
| Crossed-book observations | 527,101 |
| Locked-book observations | 4,058 |
| Non-resting market orders retained only for reconciliation | 8,949 |
| Inferred disclosed-quantity refreshes | 3,996 |

Consequently the complete sample is not qualified for unconstrained historical
strategy evaluation. Persistent reference damage is fail-closed per instrument.

## Selected sample instrument

`b11NSETEST/EQ` is the cleanest available deterministic demonstration:

- 234 applied events: 124 adds, 16 modifications, 17 cancellations, 77 trades.
- 293 traded units; observed VWAP 10,002.730375 paise.
- No missing references, duplicate orders, execution overruns, crossed states,
  timestamp regressions, or ambiguous cross-source ties.
- 81 locked-book observations.
- Only one sample date is present, and opening/closing completeness cannot be
  established as a statistically representative production session.

The A3.1 interval gate blocked 184 of its 234 observations. The remaining
two-sided, unlocked intervals can demonstrate software behavior, but the full
session is labeled `illustrative_incomplete_single_session` in every output.

## Research readiness decision

- Parser/replay engineering validation: ready for the documented layouts.
- Execution-simulator unit and integration validation: ready on synthetic,
  specification-derived fixtures.
- Illustrative single-instrument replay: ready with explicit quality gates.
- Alpha estimation, parameter selection, statistical significance, or realistic
  profitability inference: not ready.
- Intraday HMM training: not ready.

## Requirements before A3.2 research

Obtain appropriately licensed multi-day NSE order/trade data and associated
reference/session metadata. Before model fitting, perform a chronological
preflight pass that qualifies complete sessions per instrument, records opening
and closing coverage, validates stream completeness/checksums, establishes
effective tick/lot rules, and excludes persistent reference damage. Training,
validation, and test sessions must then be separated chronologically. Execution
assumptions should be stress-tested across all three models rather than selected
from the same period used to report performance.
