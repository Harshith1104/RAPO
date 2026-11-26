# NSE Phase A2 — Benchmark Report

Date: 2026-10-20  
Build: GCC 16.2.1, CMake 4.4.3, Ninja 1.13.2, `Release`  
Input: official NSE CM sample, 300,000 order plus 300,000 trade records

Measurements are single local runs and are provided for reproducibility/capacity planning. They are not exchange latency measurements and are not compared with NSE production systems.

## Results

| Replay mode | Parsed records | Applied events | Parsed records/s | Applied events/s | Mean book update | Approx. peak resident memory | Session wall time |
|---|---:|---:|---:|---:|---:|---:|---:|
| Filtered `b11NSETEST/EQ` | 600,000 | 234 | 2,431,990/s | 948/s | 660 ns | 6,000 KiB | 0.247 s |
| All sample instruments | 600,000 | 600,000 | 647,724/s | 647,724/s | 925 ns | 37,712 KiB | 0.926 s |

The filtered run still parses every source record and applies only matching symbol/series events. The all-instrument run performs full passive updates and quality checks. Memory is sampled from `/proc/self/statm` during replay; it is an approximate Linux resident-set peak, not allocator attribution.

## Sanitizer run

The ASan+UBSan filtered replay processed all 600,000 source records at approximately 59,429 records/s. Its reported resident memory was about 423,264 KiB, dominated by sanitizer instrumentation and therefore not comparable to Release.

## Scalability characteristics

- Input is streamed with one lookahead record per source.
- Split-stream merge scans the configured stream count; NSE stream counts are expected to remain small. If stream counts grow materially, the selection step can be changed to a heap.
- Active orders and price levels dominate reconstruction memory; raw files are never loaded wholesale.
- Detailed quality issue retention is capped at 10,000 while counters remain complete.
- Per-event analytics are stored for the selected instrument. Long multi-instrument research runs should stream analytics directly to a columnar sink in a future phase.

## Reproduction

```bash
cmake -S hft_engine -B hft_engine/build-release -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build hft_engine/build-release -j2
./hft_engine/build-release/nse_historical_replay \
  --orders "/path/CM segment/CASH_Orders_DDMMYYYY.txt" \
  --trades "/path/CM segment/CASH_Trades_DDMMYYYY.txt" \
  --date 20240410 --symbol b11NSETEST --series EQ \
  --output hft_engine/results/nse_a2/sample_20240410_b11NSETEST_EQ
```
