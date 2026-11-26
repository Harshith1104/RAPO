# B3.1 — Executed browser and regression QA

Version 1 · 23 October 2026 · real Firefox, headless rendering, trusted BiDi pointer/keyboard input. This is not a direct-HTTP substitute for UI trading and not a claim of testing the user's physical desktop/profile.

## Evidence composition

- [Run 4 coverage](outputs/b3_1/v1/browser-v4/coverage.json): all 40 official keys traced through actual Protobuf observations, normalized SQLite evidence and exact browser INR rendering. Seven requested stock screenshots are retained. All 40 had changing provider observations and eligible references at their visits.
- [Run 4 checks](outputs/b3_1/v1/browser-v4/checks.json): actual changing browser prices sampled for RELIANCE and ADANIPORTS; one shared 40-key upstream subscription, no route-induced reconnect.
- [Final run 7 acceptance](outputs/b3_1/v1/browser-v7/acceptance.json): 17 successful workflow/evidence checks. It explicitly references run 4's independently captured coverage/change evidence; it **does not pretend to repeat that audit**. Run 5 separately repeated all 40 browser/SQLite matches.
- [Two visual passes](B3_1_UI_POLISH_REPORT.md): 48 total screenshots; seven requested viewport widths, desktop/mobile, dark/light, historical/session charts, portfolio and research. Final offline and reduced-motion captures were also visually reviewed.

## Final UI workflow

| Check | Executed result |
|---|---|
| Initialize authorized paper account | INR 10,00,000; independent synthetic account uninitialized |
| Desktop RELIANCE BUY 5 / SELL 2 | Actual UI confirmations and fills; three shares remain |
| Mobile WIPRO BUY 1 / SELL 1 | Actual UI confirmations and fills; WIPRO fully closed |
| Accounting | Exact integer-paise cash movement and ceiling fees; every journal transaction balances; zero reservations; no overdraft |
| Mobile keyboard | Fourteen Tab steps stay within native More dialog; Escape closes and restores trigger focus |
| Changed current identity | BAJFINANCE displays current official ISIN, distinguishes historical identity and allows eligible review without executing |
| Deliberate disconnect/expiry | Retained trade timestamp ages beyond 30 seconds; review disabled; no fallback |
| Empty authorized chart | No price-axis canvas with zero observations; clear wait state; offline API message names FastAPI rather than exposing JSON parse errors |
| Backend restart | Fresh authorization/subscription, actual observations restored; cash, holdings/costs and complete ledger persist exactly |
| Research | Stored HMM/Markowitz views read-only; ABSTAIN retained; preview navigation creates no orders |
| Reduced motion | Separate real Firefox profile emulates OS preference; `matchMedia` verified; mobile synthetic WIPRO BUY/SELL complete, authorized ledger unchanged |
| Network/console | Zero unexpected errors; five expected messages during deliberate local outage; no browser upstream authorization requests |

Final authorized cash after the four genuine-reference virtual instructions: **99,644,409 paise**; remaining RELIANCE quantity three. This is an isolated test ledger, not a strategy profitability evaluation. Fees and fills are recorded in the acceptance JSON. Separate reduced-motion synthetic round trip leaves 99,999,166 paise and zero positions; it does not touch the authorized account.

Screens: [confirmation](outputs/b3_1/v1/browser-v7/confirm_RELIANCE_BUY.png), [populated portfolio](outputs/b3_1/v1/browser-v7/portfolio_populated.png), [expiry](outputs/b3_1/v1/browser-v7/expired_disconnected.png), [empty session](outputs/b3_1/v1/browser-v7/empty_session_no_arbitrary_axes.png), [reduced-motion mobile](outputs/b3_1/v1/browser-v7/reduced/reduced_motion_synthetic.png). [Console classification](outputs/b3_1/v1/browser-v7/console_audit.json).

## Failures retained, not hidden

1. Original synthetic regression fixtures failed the five-stock limit; focused fixes followed.
2. Browser run 1 hit repeated legitimate exact-price re-quotes with three-second fan-out. Authorized delivery was reduced to 250 ms; tolerance/freshness rules unchanged.
3. Run 2 completed desktop/mobile trades but exposed Tab escape to browser chrome; native-dialog focus wrapping fixed it.
4. Run 3 encountered a real upstream reconnect; old-generation evidence could not satisfy current subscription metrics. Authorized snapshot reduction and generation-consistent backend frames were corrected. The audit now re-observes a symbol after a generation change rather than mixing evidence.
5. Run 4 completed coverage and trades but its idle BiDi event queue timed out during expiry testing. The runner now drains events through the 31-second interval; no application timeout was loosened.
6. Run 5 repeated full coverage but its 12-second browser sample did not show both requested price changes. This is not proof of bad data; the bounded observation was unsuccessful. No movement was fabricated, and earlier run 4's actual changing observations remain the evidence.
7. Run 6 passed the complete workflow; inspection found an unfriendly offline parse-error toast. The shared response reader now preserves structured rejection codes and gives clear non-JSON/offline guidance. Four new adversarial response tests and run 7 verified the correction.

## Regression results actually executed

| Suite | Result | Log |
|---|---|---|
| Complete Python | 619 passed; 1 known pre-existing failure; 31 dependency warnings | [Python](outputs/b3_1/v1/python_regression_final.log) |
| Frontend | 69 passed, 0 failed (original 55 preserved) | [Frontend](outputs/b3_1/v1/frontend_tests_final2.log) |
| TypeScript + production bundle | Passed; nonfatal Motion module-directive warnings | [Build](outputs/b3_1/v1/frontend_build_final2.log) |
| Five C++ Release targets | 5/5 passed | [C++](outputs/b3_1/v1/cpp_release_final.log) |
| Historical protection | 1,259/1,260 match; only old `.gitignore` discrepancy | [Integrity](outputs/b3_1/v1/integrity_final.json) |

The Python failure is the unchanged strict pre-B0 hash test, not a new functional regression. The old expected `.gitignore` hash remains archived; its current security exclusion for `.env` remains in force. No original tests were weakened or deleted.

Backend/API health and frontend navigation used **http://127.0.0.1:8010** and **http://127.0.0.1:5174**. Every test backend used a new isolated runtime SQLite basename; default/user ledgers were not reset. Firefox profiles were temporary. Owned test services were stopped at handoff.

