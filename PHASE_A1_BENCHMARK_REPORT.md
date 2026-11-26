# Phase A1 Benchmark Report

## Method

Release build (`-O3`-class CMake Release), GCC 16.2.1. Each of three repetitions
used 500,000 pre-generated deterministic limit-order requests. Request generation
was outside the timed section. Per-operation latency used `steady_clock` around
each submission. A second timed workload repeatedly submitted one passive order
and one aggressive market order, producing 250,000 trades. `/proc/self/status`
provided peak resident memory. Random seed: 42.

## Measurements

| Run | Orders/s | Mean ns | p50 ns | p95 ns | p99 ns | Matching trades/s | Peak KiB |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 2,331,850 | 407.3 | 121 | 982 | 1,985 | 2,793,950 | 254,728 |
| 2 | 3,520,710 | 267.4 | 107 | 877 | 1,149 | 3,462,920 | 254,700 |
| 3 | 2,805,400 | 338.8 | 109 | 890 | 1,315 | 3,184,930 | 254,728 |
| Mean/median percentiles | **2,885,987** | **337.8** | **109** | **890** | **1,315** | **3,147,267** | **254,728** |

Memory includes 500,000 retained order-history/ID entries, the pre-generated
request vector, and the latency sample vector. Phase A1 intentionally retains
audit state and is not memory-minimized.

These are local in-process software measurements on the current machine. The
clock calls themselves affect per-operation latency, workloads are synthetic,
and the results are not end-to-end exchange latency or evidence of real-market
HFT capability.

