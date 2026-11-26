# NSE A3.2 Test and Benchmark Report

Validation date: 2026-10-20  
Compiler: GCC 16.2.1  
CMake: 4.4.3  
Ninja: 1.13.2

## Results

| Validation | Result |
|---|---|
| Debug CTest | 5/5 executables passed |
| Release CTest | 5/5 executables passed |
| AddressSanitizer-only CTest | 5/5 passed; no reported finding |
| UndefinedBehaviorSanitizer-only CTest (fresh build directory) | 5/5 passed; no reported finding |
| ASan official-sample ingestion/catalogue | 600,000 records passed; no reported finding |
| Qualified replay selection on `b11NSETEST/EQ` sample | 0 sessions / 0 events, correctly denied |
| Existing Python preservation suite | 19/19 passed in 3.699 s |
| Release synthetic exchange demonstration | Passed |

The five CTest executables report 33 core scenarios, 3 A1.5 adversarial
regressions, 19 A2 scenarios, 15 A3.1 scenarios, and 16 A3.2 scenarios: 86 C++
scenarios total.

## A3.2 automated coverage

All 16 A3.2 cases passed:

1. Multi-day discovery and independent session books.
2. Missing order/trade companion quarantine.
3. Undated-file quarantine with a clear diagnostic.
4. Duplicate content detection.
5. Checksum mismatch quarantine.
6. Pre-v1.13, 91/103, and trimmed schema detection.
7. Valid gzip streaming and corrupt compression rejection.
8. Interrupted import, durable resume, repeated skip, and changed-file
   incremental revalidation.
9. Missing caller-expected session rejection.
10. Incorrect date pairing quarantine.
11. Provenance retention and JSON `null` for unknown licence metadata.
12. Reference-integrity quality rejection.
13. Symbol/date/schema/quality/execution-permission catalogue filters.
14. Qualified immutable replay and denial of non-permitted entries.
15. Deterministic catalogue output.
16. Successful SHA-256 sidecar verification.

Fixtures are specification-derived synthetic records. They validate software
behavior and are never labeled as observed NSE history.

## Release ingestion benchmark

The Release application performed checksum validation, a complete streaming
parse, reconstruction/quality replay, and catalogue export for the official
600,000-record sample:

- End-to-end reported throughput: 519,385 records/second.
- Peak resident set: 37,368 KiB.
- Files discovered: 2.
- Sessions catalogued: 1.
- Instrument-session catalogue entries: 625.

This is a local machine measurement, not exchange feed capacity. The reported
rate includes validation and catalogue work and may vary by storage, compression,
compiler, and hardware.

The ASan end-to-end sample run also completed. Its instrumented throughput and
554,076 KiB peak memory are not used as performance claims.

## Real multi-day limitation

No licensed real multi-day order/trade dataset was available, so real multi-day
ingestion could not be executed. Only the one-day official sample was used for
real-data validation. Multi-day, gaps, resume, schema transitions, and session
isolation were validated using synthetic fixtures.
