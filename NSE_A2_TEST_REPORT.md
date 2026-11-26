# NSE Phase A2 — Test Report

Date: 2026-10-20

## C++ coverage

The new `nse_a2_tests` executable contains 19 scenarios:

- chronological CM schema transitions and record lengths;
- legacy full, 17-digit-trade, 91/103, and trimmed record parsing;
- v1.18 versus v1.19 Closing Auction handling;
- exact integer jiffy conversion;
- truncated, malformed numeric, and invalid activity records;
- plain and gzip streaming;
- order add/modify/cancel lifecycle;
- partial executions and two-sided reference reconciliation;
- missing references and excessive execution quantity;
- multiple instruments and session resets;
- locked/crossed books and timestamp regression;
- deterministic tied-source replay and uncertainty flags;
- historical/synthetic book isolation;
- disclosed-quantity refresh classification;
- randomized aggregate quantity conservation;
- MD5 and size validation;
- descriptive microstructure calculations;
- effective-dated tick/lot rules; and
- multiple split order streams.

The original 33 integrated C++ scenarios and three independent A1.5 adversarial checks remain unchanged and pass.

## Executed results

### Debug

```text
ctest --test-dir hft_engine/build --output-on-failure
3/3 executables passed

hft_tests: 33 scenarios, 0 failures
phase_a1_adversarial_regressions: 3/3 passed
nse_a2_tests: 19 scenarios, 0 failures
```

### Release

```text
ctest --test-dir hft_engine/build-release --output-on-failure
3/3 executables passed
```

The Release synthetic exchange demonstration also ran with its established output and one recorded synthetic trade.

### AddressSanitizer and UndefinedBehaviorSanitizer

```text
ASAN_OPTIONS=detect_leaks=1:halt_on_error=1 \
UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1 \
ctest --test-dir hft_engine/build-sanitize --output-on-failure

3/3 executables passed; no sanitizer diagnostics
```

The sanitizer build additionally parsed the entire 600,000-record official sample and applied the 234 selected-instrument events without diagnostics.

### Python preservation

```text
.venv/bin/python -m unittest discover -s tests -v

Ran 19 tests in 3.959s
OK
```

No Python HMM, MVO, forecasting, Phase 5/6 source, cached price file, or research output was modified.

## External validation boundary

Parser behavior is validated against official sample records and specification-derived fixtures. Book correctness has strong internal invariant/reconciliation coverage, but external best-bid/ask or depth accuracy cannot be certified because the official sample does not provide reference snapshots or a common authoritative event sequence.
