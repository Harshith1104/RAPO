# Phase A1 Test Report

## Executed configurations

- GCC 16.2.1, CMake 4.4.3, Ninja 1.13.2 on Arch Linux.
- Normal debug build: passed.
- GCC AddressSanitizer + UndefinedBehaviorSanitizer build: passed with no
  reported sanitizer findings.
- Release build test: passed.

## Coverage

The executable contains 22 deterministic scenarios:

1. bid priority;
2. ask priority;
3. FIFO and multiple same-price orders;
4. partial and full execution;
5. insufficient market liquidity;
6. cancellation and stale cancellation;
7. replacement priority retention/loss;
8. duplicate and invalid orders;
9. passive trade price;
10. self-trade prevention;
11. cash, inventory, and equity conservation;
12. fees, realized P&L, and unrealized P&L;
13. order/position/exposure risk and emergency stop;
14. deterministic replay;
15. multi-instrument isolation and tick/lot validation;
16. market-maker inventory stop;
17. ownership and stale timestamps;
18. CSV event-log persistence;
19. integer overflow rejection;
20. open-order cash/risk reservations;
21. mid versus executable liquidation valuation;
22. randomized executed/resting-quantity conservation and uncrossed-book invariant.

CTest result: 1 test executable, 100% passed, zero failed. The single CTest
target runs all 22 named checks and returns failure if any check fails.

