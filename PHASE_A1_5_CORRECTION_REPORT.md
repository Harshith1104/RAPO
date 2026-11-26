# Phase A1.5 — Critical C++ Exchange Engine Correction Report

Date: 2026-10-20  
Scope: `hft_engine/` only. The Python HMM/MVO implementation and Phase 5/6 sources and results were not modified.

## Status

The three independently reported correctness defects are repaired. The corrected engine passes the expanded Debug and Release test suites, the standalone independent-review regressions, an AddressSanitizer plus UndefinedBehaviorSanitizer build, the synthetic exchange demonstration, and all 19 existing Python tests.

Historical NASDAQ parsing, historical replay, and website work remain out of scope for this phase.

## Reproduction against the vulnerable implementation

Before changing production code, the three reported cases were added to the existing test executable and run against the original implementation. The 22 pre-existing scenarios passed and the three new adversarial scenarios failed:

```text
FAIL: unauthorized replace preserves reservation -- CHECK failed: !second.accepted
FAIL: opposite orders worst-case inventory -- CHECK failed: !hidden_long.accepted
FAIL: cash reservation includes maker fee -- CHECK failed: !order.accepted
Tests: 25, failures: 3
```

The independent review's standalone regression source is also now built and registered with CTest as `phase_a1_adversarial_regressions`.

## Root causes and corrections

### 1. Unauthorized replace released another account's reservation

Root cause: `SimulatedExchange::replace()` erased the old reservation before `OrderBook::replace()` checked that the requesting participant owned the order. A rejected unauthorized request therefore altered exchange risk state even though it did not alter the book.

Correction:

- Resolve the active order and its reservation first.
- Validate timestamp, instrument tick/lot constraints, active state, ownership, self-trade behavior, and replacement risk before mutating the book or reservation map.
- Call the order book only after all exchange validation succeeds.
- Remove the prior reservation only after the book accepts the replacement, then install the reservation for any new resting remainder.
- Preserve the existing priority rules: a same-price quantity reduction retains priority; a price change or quantity increase loses priority.

Validation covers valid, invalid, stale, inactive, and unauthorized replacements. Rejected validation paths leave the original order and reservation unchanged.

### 2. Opposite-side resting orders concealed directional exposure

Root cause: pending buy and sell quantities were netted into a single projected position. That assumes both sides fill together and understates exposure when only one side fills.

Correction:

- Accumulate outstanding buys and sells independently.
- Check worst possible long exposure as `current_position + pending_buys`.
- Check worst possible short exposure as `current_position - pending_sells`.
- Apply both `max_position` and `max_inventory` to both directional outcomes.
- Use executable quantity for market orders and the full requested quantity for limit orders.
- Reduce reservations on partial fills, remove them on complete fills/cancellation, and exclude the old reservation during an otherwise valid replace check.

Tests cover opposite-side orders, multiple pending buys, multiple pending sells, partial fills, and cancellation release.

### 3. Buying power omitted execution fees

Root cause: cash checks reserved order notional only. A buy could therefore pass with cash equal to notional and subsequently debit a positive fee into negative cash.

Correction:

- Resting buy reservations include the maximum applicable positive maker fee.
- Immediately executable market and crossing-limit quantities include taker fees.
- Partial market liquidity is valued only for the quantity that can actually execute.
- Taker fees are estimated per prospective execution record, matching the accounting layer's integer-parts-per-million rounding granularity across multiple fills.
- Existing pending buy reservations and the proposed order are checked together.
- Negative configured fees (rebates) are applied by fill accounting, but are deliberately not treated as cash available before execution.

The fee formula retains the engine's existing signed integer behavior: `notional * ppm / 1,000,000`, truncating toward zero. Tests cover maker and taker charges, exact-cash boundaries, one-unit cash shortfalls, partial/insufficient liquidity, multiple pending orders, multi-execution rounding, and maker rebates.

## Versioned replay journal

The in-memory journal schema is explicitly identified as `hft.event_journal.v2`. Each record now includes:

- schema version, exchange sequence, and input timestamp;
- input event type;
- order, participant, and instrument identifiers;
- side, order type, price, and quantity where applicable;
- replacement price and quantity;
- acceptance flag, terminal operation status, and rejection reason; and
- complete trade/execution records, including both order IDs, both participant IDs, side, price, quantity, timestamp, and sequence.

`reconstruct_event()` rejects unsupported schema versions and recreates the original `MarketEvent`. A regression executes submit, replace, trade, cancel, and rejected input events, reconstructs every input from the journal, replays them into an identically configured fresh exchange, and compares decisions, reasons, executions, cash, positions, and final book state. CSV export was upgraded to emit the same versioned input/result fields and serialized execution records.

## Account and risk-state protection

The mutable `Account& account()` and `RiskManager& risk()` exchange accessors were removed. Strategies and other callers receive only `const Account&` for inspection and cannot use the normal API to call `apply_fill()`, alter marks, or mutate risk-stop state directly.

Legitimate administrative control is retained through narrow exchange-owned operations:

- `emergency_stop(participant, reason)`
- `reset_emergency_stop(participant)`
- `mark_to_mid(instrument)`

A compile-time assertion verifies that account access through a mutable exchange still returns `const Account&`, and runtime coverage verifies the administrative stop/reset flow.

## Expanded regression and invariant coverage

The integrated C++ suite now contains 33 scenarios (up from 22), including:

- the three required adversarial regressions;
- replacement validation atomicity and priority behavior;
- partial fill/cancel reservation changes;
- independent long/short pending exposure;
- maker/taker fees, rebates, partial liquidity, multiple pending orders, and rounding;
- versioned event reconstruction and deterministic replay;
- read-only account access and exchange-mediated emergency controls; and
- an 800-operation deterministic randomized exchange lifecycle spanning submissions, cancellations, replacements, partial fills, unauthorized ownership attempts, and four participants.

The randomized test continuously checks zero-sum positions, zero-fee cash conservation, configured position limits, positive non-self executions, and an uncrossed resting book. The original randomized order-book quantity conservation test remains in place.

## Validation evidence

Toolchain used:

```text
GCC 16.2.1
CMake 4.4.3
Ninja 1.13.2
```

### Debug

```text
cmake -S hft_engine -B hft_engine/build -DCMAKE_BUILD_TYPE=Debug
cmake --build hft_engine/build -j2
ctest --test-dir hft_engine/build --output-on-failure

2/2 CTest executables passed
hft_tests: 33 scenarios, 0 failures
phase_a1_adversarial_regressions: 3/3 passed
```

### AddressSanitizer and UndefinedBehaviorSanitizer

```text
cmake -S hft_engine -B hft_engine/build-sanitize -G Ninja \
  -DCMAKE_BUILD_TYPE=Debug -DHFT_ENABLE_SANITIZERS=ON \
  -DHFT_BUILD_BENCHMARKS=OFF
cmake --build hft_engine/build-sanitize -j2
ASAN_OPTIONS=detect_leaks=1:halt_on_error=1 \
UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1 \
ctest --test-dir hft_engine/build-sanitize --output-on-failure

2/2 CTest executables passed; no ASan, leak, or UBSan diagnostics
```

### Release and synthetic demonstration

```text
cmake -S hft_engine -B hft_engine/build-release -G Ninja -DCMAKE_BUILD_TYPE=Release
cmake --build hft_engine/build-release -j2
ctest --test-dir hft_engine/build-release --output-on-failure
./hft_engine/build-release/demo_exchange

2/2 CTest executables passed
Synthetic exchange only -- not historical execution evidence
Best bid/ask: 10007/10010
Market-maker inventory: -10
Cash: 1000100052, net liquidation: 1000000002, fees: -2
Trades recorded: 1
```

### Python preservation suite

```text
.venv/bin/python -m unittest discover -s tests -v

Ran 19 tests in 4.454s
OK
```

All original C++ matching, FIFO/price priority, passive-price execution, cancellation, accounting, valuation, strategy, multi-instrument, and deterministic replay scenarios remain green in Debug, sanitizer, and Release configurations. This is the regression evidence that legitimate matching and accounting behavior was preserved.

## Files changed

- `hft_engine/src/exchange/exchange.cpp`
- `hft_engine/include/exchange/exchange.hpp`
- `hft_engine/src/orderbook/order_book.cpp`
- `hft_engine/include/orderbook/order_book.hpp`
- `hft_engine/src/accounting/account.cpp`
- `hft_engine/include/accounting/account.hpp`
- `hft_engine/include/risk/risk_manager.hpp`
- `hft_engine/tests/test_main.cpp`
- `hft_engine/CMakeLists.txt`
- `PHASE_A1_5_CORRECTION_REPORT.md`

The pre-existing independent-review artifacts were retained, and its standalone regression source is now part of the build.

## Remaining limitations

- The simulator and validation/mutation path are single-threaded. “Atomic” here means no order or reservation mutation on a failed validation in the documented single-threaded model; it is not a concurrent transaction protocol.
- Replay requires the same participant, instrument, fee, and risk configuration as the original exchange. Configuration events are not part of journal v2.
- The journal is held in memory and exported to CSV on request. It does not yet provide crash-durable append, checksums, or a CSV import utility.
- Maker buying-power reservation is intentionally conservative: a resting remainder is funded as though it could execute in one fill. Rebates are never relied upon to admit an order, although actual rebates are credited correctly.
- This phase does not claim historical-market realism. Queue reconstruction from NASDAQ data and Phase A2 historical replay have not been implemented.

## Gate decision

Phase A1.5 correctness checks pass. The three reported defects have executable regressions that fail on the vulnerable implementation and pass on the corrected implementation. The engine is ready to stop at this gate pending the decision to begin Phase A2.
