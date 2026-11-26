# Phase A1 Implementation Report

## Implemented

- Independent `hft_engine/` C++20 CMake project; no Python/HMM source or output
  was changed.
- Deterministic price-time-priority limit order book with limit/market orders,
  partial/full fills, cancel, replace, depth, trades, rejections, self-trade
  prevention, and checked fixed-integer arithmetic.
- Multi-instrument simulated exchange with tick/lot validation, monotonic
  simulated time/sequence, participant routing, global IDs, acknowledgments,
  replay adapter interface, CSV event logging, and risk reservations.
- Pre-trade limits for order size, positions, inventory, gross exposure, cash,
  resting-order reservations, and emergency stop.
- FIFO-lot financial accounting: cash, positions, average entry display,
  realized/unrealized P&L, maker/taker fees, NLV, drawdown, trade count, volume,
  mid marks, and top-of-book executable liquidation estimate.
- Fixed-spread and inventory-aware market makers using `IExchange` only.
- Synthetic demonstration, event example, standalone release benchmark, normal
  tests, and ASan/UBSan test configuration.

## Key rules

Trades occur at the passive order price. Market residuals are canceled. A
same-price size reduction keeps FIFO priority; a price change or size increase
loses it. Self-trade prevention blocks the incoming remainder at the first own
resting order. The event core is deliberately single-threaded and deterministic.

## Accounting assumptions

Financial storage uses signed 64-bit integers with wider checked intermediates.
FIFO lots determine realized P&L. Fees in parts per million are applied per fill
and deducted from cash. Last trade is the automatic mark; callers can request a
mid mark. Executable liquidation is best-bid/best-ask valuation without depth
impact. Quoted spread is never P&L until an execution changes cash/position.

## Current limitations

This is a synthetic generic exchange, not a model of NSE, NASDAQ, or another
specific venue. There is no historical feed parser, network stack, concurrency,
hidden liquidity, latency distribution, auction, iceberg order, persistence
database, recovery journal, or market-impact liquidation. The baseline strategy
is demonstrative and has not been shown profitable.

## Preservation check

The existing Phase 6 Python files, tests, reports, cached prices, and output
artifacts remain intact. Python tests continue to be a separate command and the
C++ build does not use or modify `.venv`.

## Phase A2

Phase A2 must add a legally accessible, versioned historical message adapter;
venue-specific reconstruction rules; replay validation; explicit counterfactual
queue/latency assumptions; corrupted/out-of-order feed handling; and research
reports that distinguish observed trades from simulated strategy fills.

