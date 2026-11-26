# NSE A3.1 Validation Report

Validation date: 2026-10-20  
Compiler: GCC 16.2.1  
CMake: 4.4.3  
Ninja: 1.13.2

## Executed configurations

| Configuration | Result |
|---|---|
| Debug build + CTest | 4/4 test executables passed |
| Release build + CTest | 4/4 test executables passed |
| AddressSanitizer-only build + CTest | 4/4 passed; no reported findings |
| UndefinedBehaviorSanitizer-only build + CTest | 4/4 passed; no reported findings |
| Combined AddressSanitizer + UndefinedBehaviorSanitizer build | 4/4 passed; no reported findings |
| Sanitized 600,000-record filtered sample replay | Passed; no reported findings |
| Release synthetic exchange demonstration | Passed |
| Release A3.1 sample replay | Passed |
| Existing Python `unittest` suite | 19/19 passed in 3.243 s |

The virtual environment does not contain `pytest`; the repository's existing
tests executed successfully with `python -m unittest discover -s tests -v`.

The four CTest executables contain 33 core C++ cases, 3 independent adversarial
A1.5 cases, 19 A2 cases, and 15 new A3.1 cases: 70 reported scenarios in total.

## New A3.1 regression coverage

All 15 scenarios passed:

1. Quality gate rejects unqualified, crossed, locked, reference-damaged,
   ambiguous, and empty intervals.
2. Submission latency and no fill from a passive price touch.
3. Conservative queue depletion and partial fill.
4. Fill-before-cancel race and eventual cancellation.
5. Replacement latency and atomic invalid replacement.
6. Fee-inclusive buying power and per-fill fee rounding.
7. Independent long/short exposure limits.
8. Session-boundary order expiry.
9. Deterministic repeated execution.
10. FIFO P&L identity, cash, position, and quantity conservation.
11. Duplicate historical-trade suppression.
12. Historical snapshot immutability.
13. Signal prefix invariance/no future-data dependency.
14. Conservative ≤ reference ≤ optimistic fill sensitivity fixture.
15. Market-order partial fill, taker classification, slippage, and residual
    expiry.

## Sample replay diagnostics

The release replay parsed all 300,000 order and 300,000 trade records and
selected 234 `b11NSETEST/EQ` events. It wrote:

- `execution_summary.csv`
- `hypothetical_fills.csv`
- `microstructure_signal_samples.csv`
- `replay_and_quality_diagnostics.csv`

Conservative and reference scenarios had zero fills. The optimistic-upper-bound
scenarios each produced one fill based on ambiguous-direction observed trade
flow. That fill is visibly labeled as an optimistic assumption. The 50-paise
marked result is illustrative and has no statistical or real-world-profit
interpretation.

## Preservation checks

- Existing C++ suites remained green in every build configuration.
- Existing Python HMM/portfolio suites remained green.
- The synthetic exchange demo still runs and reports its original synthetic
  matching/accounting behavior.
- No Python model, Phase 5/6 result, forecast, or website file was changed.

## Remaining validation limits

No claim is made that the one-day sample validates exact NSE queue priority,
counterfactual market impact, trade aggressor classification, broker charges,
or out-of-sample alpha. Those require licensed multi-session data and later
chronological research.
