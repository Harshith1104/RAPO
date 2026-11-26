# NSE A3.2 Research Readiness

## Decision

The data foundation is implementation-ready for licensed multi-session inputs,
but the currently available data are not research-ready for intraday alpha,
realistic market-making execution, an intraday HMM, or out-of-sample validation.
Only one official example session is present, and no instrument-session is
qualified for execution evaluation.

| Research task | Current readiness | Reason |
|---|---|---|
| Spread/depth description | Limited | 74 Partial entries contain some valid intervals, but session completeness is unknown and locked/crossed states are common |
| Order-flow imbalance | Limited | Can be computed on explicitly valid prefixes only; most sample instrument-sessions have damaged references |
| Microprice research | Limited | Descriptive demonstrations are possible on Partial intervals, not population inference |
| Short-horizon momentum / mean reversion | Not ready | One incomplete example date cannot provide independent regime/session evidence |
| Market-making execution evaluation | Not permitted | Zero Qualified entries; the qualified replay pipeline selects none |
| Intraday HMM training | Not justified | One non-representative session cannot support chronological training/validation or regime diversity |
| Out-of-sample strategy validation | Impossible | No independent training, validation, and test sessions exist |

## Concise status table

| Available dataset | Sessions | Instrument-series | Qualified / Partial / Rejected | Descriptively usable observations | Conservative execution possible? | Intraday HMM justified? | Main blocker |
|---|---:|---:|---:|---:|---|---|---|
| Official NSE CM order/trade sample, 2024-04-10 | 1 | 625 | 0 / 74 / 551 | 1,222 in Partial entries | No | No | No licensed multi-day data; session completeness unknown; severe reference/crossing defects |
| Synthetic multi-day automated fixtures | Multiple generated dates | 1 fixture symbol | Test-policy dependent | Test assertions only | Software behavior only | No | Synthetic records are not historical observations |

The 19,449 momentarily gate-open observations across the whole sample are not all
research-usable: 18,227 occur inside instrument-sessions rejected for persistent
integrity defects. The catalogue conservatively reports only the 1,222 intervals
inside Partial entries as potentially usable for limited descriptive work.

## Requirements for future readiness

An authorized source must provide multiple independent sessions with explicit
coverage and provenance. Each session needs validated order/trade companions,
checksums, reference data for effective ticks/series, known session schedules,
and acceptable reconstruction metrics. Research then needs chronological,
non-overlapping development and evaluation periods, coverage of different
volatility/liquidity conditions, and stability analysis across execution-model
assumptions.

No fixed count of days guarantees validity. Required coverage depends on event
dependence, regime persistence, instrument selection, parameter complexity,
multiple-testing controls, and the intended inference. Those properties must be
measured after legitimately licensed multi-day data become available.

## Acquisition blocker

The official educational CM Historical Order and Trade tariff is currently
₹6,25,000 per annum plus tax. No purchase is authorized. NSE EPR/NSE-RI/Data
Room access is proposal-based and unconfirmed; vendor historical order-level
rights and prices are also unverified. Daily official OHLCV is a practical
lower-frequency alternative, but cannot validate order-book execution.
