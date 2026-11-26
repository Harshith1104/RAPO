# NSE Phase A2 — Reconstruction Report

Date: 2026-10-20  
Scope: NSE Capital Market historical order/trade ingestion and passive reconstruction. Phase A3 strategies and website/backend work were not implemented.

## Outcome

Phase A2 adds a deterministic C++20 pipeline for specification-aware CM parsing, normalized immutable events, passive historical order-book reconstruction, structured quality checks, and descriptive microstructure exports. The existing synthetic matching engine remains a separate subsystem.

The official NSE CM sample was downloaded and processed. One sample instrument/session (`b11NSETEST`, `EQ`, 2024-04-10) was reconstructed and exported. The entire 600,000 order/trade record sample was also replayed to evaluate multi-instrument quality. Because the sample itself contains test-style symbols and sample-wide reference inconsistencies, the results are validation of the parser/reconstructor—not evidence about live NSE liquidity or strategy performance.

## Implemented components

### Version-aware parser

- Strict fixed-width parsing for documented 87/100, 87/101, 91/103, and 68/82 CM layouts.
- Explicit v1.18/v1.19 handling of Closing Auction status.
- Integer paise and integer quantities.
- Checked decimal conversion, exact record-length validation, valid flag/range checks, CRLF/LF handling, and raw-record retention.
- Plain and gzip streaming without loading complete files.
- Repeated order/trade CLI inputs for split-stream production files.
- Optional NSE trigger-style MD5 and file-size verification.
- Symbol and series preserved separately.
- Full order flags, disclosed/original quantities, trade references, participant classification flags, source file, source record number, stream number, and schema label retained.

### Timestamp handling

Raw 14-digit jiffies are retained. Converted Unix microseconds use integer arithmetic:

`unix_us = floor(jiffies × 1,000,000 / 65,536) + 315,513,000,000,000`

The offset follows the numeric procedure in specification v1.19 section 4. The document's wording around GMT and its subsequent IST display is not reinterpreted; both raw jiffies and the deterministic numeric conversion remain available for audit.

### Deterministic event merge

Each source remains in file order. Across sources, the smallest jiffy timestamp is applied first. A configurable deterministic order-before-trade rule resolves exact ties; all same-time lookaheads involved in a cross-source tie are marked uncertain. The specification does not expose a common exchange sequence spanning independent order and trade files, so this tie policy is not claimed to reconstruct authoritative exchange ordering.

### Passive historical book

Historical additions, modifications, cancellations, and executions update `HistoricalMarketBook`. Executions decrement the referenced buy and sell orders; they are not submitted to `SimulatedExchange` and cannot be matched a second time.

The book maintains active order state, visible and total remaining quantity, aggregate price levels, order counts, best bid/ask, and total visible side depth. Missing references, duplicate IDs, excessive executions, side mismatches, timestamp regressions, locked/crossed states, and inferred disclosed refreshes are recorded instead of silently repaired.

Effective-dated tick and lot rules can be registered by symbol/series. The official sample does not include a security master, so no tick rule was invented for real-sample validation.

### Historical/synthetic separation

`HistoricalMarketBook` and `SimulatedExchange` own separate state and APIs. `IHypotheticalExecutionLayer` receives const historical events and snapshots only. Queue position, latency, market impact, adverse selection, and hypothetical strategy fills remain deliberately unimplemented until Phase A3.

## Official sample reconstruction

Selected instrument/session results:

| Measure | Result |
|---|---:|
| Source order records parsed | 300,000 |
| Source trade records parsed | 300,000 |
| Selected events applied | 234 |
| Order additions | 124 |
| Modifications | 16 |
| Cancellations | 17 |
| Executions | 77 |
| Executed quantity | 293 |
| Cumulative trade VWAP | 10,002.730375 paise |
| Missing order references | 0 |
| Execution-over-quantity errors | 0 |
| Timestamp regressions | 0 |
| Exact cross-source timestamp ties | 0 |
| Locked-book event observations | 81 |

The 81 locks are retained in the quality export. They can reflect sample construction, transient aggressive-order/trade interleaving, or information absent from independent-file ordering. Without an official reference snapshot/sequence, they are not rewritten and the reconstruction is not labeled exact.

Derived outputs are in `hft_engine/results/nse_a2/sample_20240410_b11NSETEST_EQ/`:

- `microstructure_indicators.csv`
- `reconstructed_top_of_book_and_depth.csv`
- `market_depth_summary.csv`
- `trade_summary.csv`
- `order_activity_statistics.csv`
- `reconstruction_warnings.csv`
- `quality_issue_counts.csv`

## Descriptive analytics

The export contains reconstructed/observed event time, phase, event type, best bid/ask, spread, midpoint, relative spread, microprice, book imbalance, visible side depth, rolling log-return realized volatility, cumulative trade activity/VWAP, cancellation count, and uncertainty flags.

No strategy optimization, alpha claim, hypothetical P&L, or execution-quality claim is made.

## Remaining limitations

- Independent order/trade files do not provide a verified common exchange sequence. Exact-timestamp interleaves are deterministic but explicitly uncertain.
- A crossing aggressive order can create a transient crossed reconstructed state before its separately recorded trades are consumed. The current passive model flags this rather than inventing hidden sequencing.
- Disclosed-quantity replenishment is inferred only when recorded total quantity remains; every inference is flagged.
- Stop/conditional order activation and every hidden-liquidity behavior cannot be fully reconstructed from the available fields alone.
- The public sample contains test-style instruments and sample-wide inconsistencies. It is unsuitable for claims about actual stocks such as RELIANCE, HDFCBANK, ICICIBANK, INFY, or TCS.
- The index file is preserved in the downloaded sample provenance but index parsing is outside the implemented CM order/trade reconstruction path.
- Reference snapshots and an official security master were unavailable, so no numerical accuracy percentage or historical tick-rule validation is claimed.
- CSV output is research-oriented. Parquet/binary output and crash-resumable replay remain future engineering work.

## Phase boundary

Phase A2 stops at validated passive reconstruction and descriptive analytics. No Phase A3 market-making/alpha model, broker connection, paper account system, web API, or frontend was added.
