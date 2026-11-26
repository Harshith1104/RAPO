# Independent Phase A1 C++ Audit — 20 October 2026

## Scope
Reviewed source and reports supplied in `BTP_Phase_A1_Review.zip` (not the full Python repository). Rebuilt the standalone C++20 module with Debian GCC 14.2.0/CMake 3.31.6/Ninja 1.12.1. Ran `ctest`, which passed the single CTest target containing 22 deterministic scenarios, and ran the synthetic exchange demo. This independently establishes buildability and baseline test execution in the review environment, not full correctness or validation of the reported Arch Linux benchmark values. No modifications were made to the user's ZIP.

## Blocking correctness findings

### P0 — Unauthorized replace destroys another account's reservation
- Code: `hft_engine/src/exchange/exchange.cpp`, `SimulatedExchange::replace`, lines 152–161, especially `reservations_.erase(id)` at 157 before the book verifies ownership.
- Reproduced: Participant 1 with cash=1000 posts a buy for 8 @ 100, reserving 800. Participant 2 attempts to replace that order; replacement is rejected (`not order owner`) but the reservation is erased. Participant 1 then posts another buy for 3 @ 100, which the exchange **accepts** despite total open bids worth 1100 and available cash 1000.
- Repair: Validate active order ownership and status BEFORE any mutation; commit reservation modifications only after successful replacement. For all reject paths, assert book, reservations, cash, event history unchanged except rejection log.

### P0 — Resting buy/sell quantities netted in position risk
- Code: `hft_engine/src/exchange/exchange.cpp`, `reserved_risk_check`, lines 65–83: signed `pending_position` sums bid and ask reservations, assuming they cancel each other.
- Reproduced: A participant with maximum position 10 submits a resting buy for 10, resting sell for 10, and another resting buy for 10. **All accepted**, although both buys could fill first, producing long inventory 20 before the sell fills.
- Repair: Bound reachable future long and short exposures independently; calculate worst-case position from current holdings plus all pending buys and, separately, minus all pending sells. Enforce absolute limits on both extremal scenarios. Assess gross exposure consistently.

### P0/P1 — Fees excluded from buying power
- Code: `hft_engine/src/exchange/exchange.cpp`, `reserved_risk_check`, lines 84–90; `hft_engine/src/accounting/account.cpp`, `Account::apply_fill`, lines 17–25.
- Reproduced: Buyer starts with 1000 cash, `enforce_cash=true`, taker fee 1000 ppm. Seller posts 1 @ 1000. Buyer submits market buy for 1, order fills and buyer cash ends at **-1**. Fee reserve is not included in pretrade cash assessment.
- Repair: Reserve a conservative, documented upper bound for expected fees, including passive maker fees where relevant; validate relevant account funding before fills. Cover maker rebate/negative fee behavior only when explicitly configured. Add regression test for exact-cash buys.

## Important correctness / readiness concerns

- `EventRecord` CSV persists only summary fields (sequence, timestamp, type, ids, acceptance/status, trade_count, reason), but omits original side/type/limit price/size and replace parameters. It cannot independently reconstruct submissions or serve as a fully replayable raw event journal. Create a complete schema and independent reconstruction test before relying on it in A2.
- `SimulatedExchange::account(ParticipantId)` exposes mutable `Account&`, and `risk(ParticipantId)` exposes mutable risk settings/stop object, allowing callers to bypass the intended order/validation API. Limit mutation privileges before exposing an HTTP API or untrusted strategy plug-ins.
- A1 tests primarily cover short deterministic scenarios plus one seeded 2,000-order quantity invariant. Add cross-account adversarial tests, random sequences with cancel/replace/multi-fill events, cash-and-position invariants, and post-failure immutability tests. ASan/UBSan being clean does not establish financial correctness.
- Source archive accidentally included `hft_engine/build-sanitize/` and `hft_engine/build-release/` binaries and CMake state. Exclude `build*/`, use `.gitignore`, and distribute clean source archives.
- Benchmarks are local synthetic in-process measurements; speed alone is neither historically realistic matching nor investment alpha. The reported 2.89M orders/second was not independently reproduced on the original hardware.

## Phase A2 gate

Proceed to market-data replay only after: (1) all three bugs are repaired with failing-before/passing-after regression tests, (2) logs/replay contracts include full event fields, (3) stronger invariant/random tests pass, (4) independent sanitizer/debug/release checks pass, and (5) legacy Python HMM files stay unchanged.

A2 must keep *observed* historical order-book reconstruction separate from *counterfactual* strategy order fills. Avoid automatically routing historical trades into the synthetic exchange account layer and claiming it recreates exchange matching rules. Record provenance, event types, timestamp granularity, queue assumptions, and snapshot reconciliation tolerances.
