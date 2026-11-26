# NSE A3.1 Implementation Report

Date: 2026-10-20  
Status: implemented; Phase A3.1 stopping point reached

## Outcome

The C++20 platform now has a historical execution research layer that is
strictly separate from both the passive NSE reconstruction and the synthetic
matching engine. It supports conservative, reference, and explicitly
optimistic-upper-bound execution assumptions, plus fixed-spread and
inventory-aware historical market makers. No intraday HMM was trained and no
strategy parameter was optimized against the sample.

The Python HMM, MVO, Phase 5/6 code and results were not modified.

## Implemented components

- `historical/historical_book.*` now publishes the trading date, market phase,
  current anomaly flags, and persistent reference-integrity status in immutable
  snapshots. Missing references, duplicate active IDs, execution overruns,
  invalid quantities, timestamp regressions, crossed/locked books, and empty
  sides are observable by downstream controls.
- `execution/historical_execution.*` provides:
  - a fail-closed interval quality gate;
  - independent hypothetical orders and accounts;
  - submission, cancel, and replacement latency;
  - cancel/replace races with deterministic same-timestamp ordering;
  - queue-ahead estimates and partial fills;
  - maker/taker fees, fee rounding, rebates, top-of-book taker slippage;
  - independent possible-long and possible-short inventory checks;
  - fee-aware cash reservation and fill-time overdraft protection;
  - duplicate historical-trade suppression;
  - configurable end-of-session marking/liquidation behavior;
  - fill provenance and research metrics.
- `research/microstructure_signals.*` computes point-in-time imbalance,
  microprice deviation, momentum, mean-reversion displacement, identifiable
  trade-flow imbalance, spread/depth changes, and rolling volatility.
- `research/intraday_regime.hpp` defines a future HMM provider boundary for
  volatility/liquidity probabilities, spread controls, and inventory limits.
  It intentionally contains no training implementation.
- `strategies/historical_market_maker.*` adapts the existing fixed-spread and
  inventory-aware concepts to immutable historical observations and the new
  hypothetical order API.
- `apps/nse_a3_execution_replay.cpp` compares six fixed configurations: three
  execution assumptions by two market-maker variants.
- `tests/test_nse_a3_1.cpp` adds 15 focused scenarios without removing any
  existing test.

## State and event boundary

```text
NSE files -> deterministic A2 merge -> passive HistoricalMarketBook
                                           |
                                const event + const snapshot
                                           |
                     quality gate -> signals -> strategy decision
                                           |
                         hypothetical execution/account state
```

Hypothetical orders are never inserted into `HistoricalMarketBook`, historical
trades are never sent through `OrderBook`, and simulated fills cannot alter a
historical depth level. The existing `SimulatedExchange` remains the independent
synthetic-market path.

## Timing model

For a historical event at time `t`:

1. Commands due strictly before `t` use the last decision-visible snapshot.
2. The quality gate evaluates the new immutable snapshot.
3. Orders already active before `t` may consume that event's eligible observed
   trade flow.
4. Commands due exactly at `t` activate after the event, preventing a strategy
   from receiving a fill from an event it had not yet observed.
5. Signals and strategy decisions are produced using only the prefix ending at
   `t`.

This ordering is deterministic and deliberately conservative for ties.

## Financial units and controls

Prices, cash, fees, and P&L are stored as integer paise; quantities are integer
units. CSV diagnostics suffix monetary columns with `_paise`. The sample app
uses an illustrative 0 ppm maker / 300 ppm taker schedule. This is a simulation
input, not a claim about a broker's complete Indian transaction-cost schedule.

Cash reservations use the greater non-negative applicable maker/taker fee, so a
configured rebate is recorded on an actual fill but is not relied upon to fund
an order. Actual fill fees use the existing integer-ppm rounding rule. Fill-time
cash checks provide a second guard against price/slippage changes.

## Sample replay result

Input: official NSE CM sample dated 2024-04-10, filtered to `b11NSETEST/EQ`.

- 600,000 records parsed; 234 instrument events applied.
- 184 of 234 observations were blocked for execution by interval quality
  controls, primarily because the reconstruction was locked or lacked a valid
  two-sided interval.
- Conservative and reference models produced zero fills for both strategies.
- The optimistic upper bound produced one one-unit assumed maker fill for each
  strategy, with 50 paise marked gross/net P&L and no fee under the illustrative
  maker schedule.
- The optimistic fill is labeled `optimistic_touch_assumption`; it is not
  execution evidence and is not a profitability result.

Outputs are in
`hft_engine/results/nse_a3_1/sample_20240410_b11NSETEST_EQ/`.

## Deliberate non-implementations

- No intraday HMM fitting, daily-HMM reuse, regime optimization, or alpha claim.
- No strategy hyperparameter search.
- No market-impact model beyond configured top-of-book slippage.
- No exact queue-position claim.
- No live brokerage, real-money trading, or web work.

These remain outside A3.1.
