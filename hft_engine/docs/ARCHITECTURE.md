# Phase A1–A3.2 Architecture

## Component boundaries

```text
MarketMaker -> IExchange -> SimulatedExchange -> RiskManager
                                      |       -> Account
                                      +------> OrderBook[instrument]
                                                  |
                                                  +-> trades/depth
MarketEventAdapter -> deterministic process/replay -> persistent event log
```

- `common/types.hpp`: fixed-width identifiers, prices, quantities, money,
  timestamps, status enums, trades, depth, and checked arithmetic.
- `OrderBook`: one instrument, single-threaded price-time matching. Bid levels
  are descending maps, ask levels ascending maps, and each level is a FIFO list.
- `SimulatedExchange`: global clock/sequence, tick and lot validation,
  multi-instrument routing, acknowledgments, risk, reservations, accounting,
  logs, snapshots, and replay interface.
- `Account`: exact integer cash, FIFO tax-lot cost accounting, realized and
  unrealized P&L, fees, positions, NLV, volume, trade count, and drawdown.
- `RiskManager`: order, position, inventory, gross-exposure, cash, and emergency
  stop checks. The exchange additionally reserves risk/cash for resting orders.
- `MarketMaker`: uses only `IExchange`; it cannot mutate books directly.

The core is intentionally single-threaded. Sequence number, then FIFO insertion
order, completely determines event results. Concurrency and networking are not
needed to establish correct semantics and would complicate determinism.

## Matching semantics

- Highest bid / lowest ask; FIFO within a price.
- Passive resting price is the execution price.
- A market residual is canceled and never rests.
- Same-price quantity reduction retains priority.
- Price change or quantity increase cancels/reinserts and loses priority.
- A self-cross stops at the first own passive order and cancels/rejects the
  incoming remainder. The engine never skips an own order to reach worse prices.
- Order IDs are globally unique once accepted by the exchange. Unknown/stale
  cancellation or replacement is rejected.

## Accounting convention

Cash changes only on executions and fees. Positions are represented by FIFO
integer lots. Closing a lot creates realized P&L; remaining lots create
unrealized P&L at an explicit mark. Maker/taker fees use integer parts per
million and are deducted from cash. Therefore:

`equity = cash + Σ(position × mark)`

and, when all open positions have valid marks:

`equity - initial_cash = realized + unrealized - fees`.

The exchange marks accounts to last trade automatically and also exposes an
explicit mid-price mark. `executable_liquidation_value` values longs at best bid
and shorts at best ask; it is a top-of-book approximation and does not model
market impact through multiple levels.

## Data structures and complexity

Price lookup/insertion is `O(log P)`, FIFO front matching is `O(1)` per fill,
and active-order lookup is average `O(1)`. Historical order copies and accepted
IDs are retained for safe stale/duplicate handling, favoring auditability over
minimum memory in Phase A1.

## Phase A2 historical reconstruction boundary

```text
official CM order file(s) --+--> versioned fixed-width parser --+
                            |                               deterministic merge
official CM trade file(s) --+--> versioned fixed-width parser --+
                                                                  |
                                              immutable normalized events
                                                                  |
                                              HistoricalMarketBook (passive)
                                                   |          |
                                             quality report   descriptive analytics

synthetic strategy orders --> SimulatedExchange / OrderBook (separate state)
A3.1 execution layer       <-- const historical event + snapshot observations
```

- `market_data/nse_types.hpp` defines effective-dated CM schemas, normalized
  events, raw and converted timestamps, source provenance, order/trade flags,
  and instrument identity as symbol plus series.
- `market_data/nse_parser.*` performs strict streaming parsing of plain or gzip
  fixed-width records and retains the original source record. Layout selection
  covers the documented pre-v1.13, v1.13, 91/103-byte, and v1.18/v1.19 trimmed
  CM formats.
- `historical/replay.*` merges one or more split order and trade streams by
  jiffy timestamp. Source stream order is deterministic. Cross-source ties are
  explicitly marked uncertain because the specification provides no shared
  authoritative event sequence between independent files.
- `historical/historical_book.*` applies additions, modifications,
  cancellations, and already-completed executions passively. It never calls
  `OrderBook::submit` and therefore cannot duplicate historical trades.
- `microstructure/analytics.*` exports observed/reconstructed spread, midpoint,
  visible depth, imbalance, microprice, trade VWAP, cancellation activity, and
  short-horizon realized volatility. These are descriptive metrics only.
- `IHypotheticalExecutionLayer` receives const observations and snapshots. It
  cannot mutate the historical market book.

The historical book is single-threaded. A session-date change clears all state
and records whether orders remained open. Effective-dated tick and lot rules
can be registered per symbol/series; absent official reference data, the engine
does not invent a rule.

Disclosed orders retain total and visible remaining quantities separately.
When an execution exhausts a disclosed tranche while total recorded quantity
remains, a refresh is inferred and explicitly recorded as a quality issue.
This is not represented as directly observed liquidity.

## Phase A3.1 counterfactual execution boundary

```text
const HistoricalEvent + HistoricalSnapshot
                    |
           HistoricalQualityGate
                    |
      +-------------+----------------+
      |                              |
MicrostructureSignalEngine   HistoricalExecutionSimulator
      |                              |
historical market maker ----> hypothetical order ledger
                                     |
                              independent Account
```

- `HistoricalQualityGate` rejects ambiguous, reference-damaged, timestamp-bad,
  empty, crossed, locked, shallow, wrong-phase, or optionally unqualified-session
  observations.
- `HistoricalExecutionSimulator` owns hypothetical orders, latency clocks,
  queue estimates, risk controls, fills, and its account. It receives no mutable
  historical-book handle.
- Commands effective before an event use the preceding snapshot. Commands with
  the same timestamp become active only after the event, preventing look-ahead
  fills.
- One historical trade's quantity is shared across eligible hypothetical orders
  within a scenario and a provenance key prevents duplicate consumption.
- Three model presets change queue and direction assumptions. Conservative is
  primary; optimistic is explicitly an upper-bound sensitivity.
- `MicrostructureSignalEngine` is prefix-only. `IIntradayRegimeProvider` is an
  interface boundary with no A3.1 HMM training implementation.
- Historical fixed-spread and inventory-aware strategies use only the execution
  simulator's public decision API and const account view.

## Phase A3.2 dataset-control plane

```text
authorized external files
        |
deterministic discovery + date/schema pairing
        |
checksum / parse / compression validation ----> quarantine audit marker
        |
versioned session manifest + durable checkpoint
        |
per-session passive reconstruction + A3.1 quality gate counts
        |
CSV / JSON / Markdown instrument-session catalogue
        |
QualifiedReplayPipeline -- forced execution_permission filter
        |
fresh HistoricalMarketBook per session -> const A3.1 observation interface
```

- `dataset/catalogue.*` does not own or rewrite the fixed-width parser. It
  orchestrates existing streams and records provenance around them.
- Raw files are read in place. Managed `raw/`, `manifests/`, `normalized/`,
  `quality/`, and `quarantine/` directories are Git-ignored; A3.2 does not create
  a second persistent normalized event copy.
- Checkpoints bind a path to its content digest. Interrupted work resumes, while
  a changed file is treated as an incremental update and revalidated.
- Missing metadata remain optional and serialize as JSON `null`. Session
  completeness and expected dates are accepted only from explicit caller
  metadata.
- Quarantine is non-destructive: source files remain untouched and a reasoned
  JSON marker preserves the failure.
- Catalogue filtering supports symbol, series, date range, schema, and quality.
  Qualified replay unconditionally adds the execution-permission predicate, so
  a caller cannot replay Partial/Rejected data into hypothetical execution by
  omitting a filter.
- A new historical book is allocated for each selected session, preventing
  cross-day state contamination.

