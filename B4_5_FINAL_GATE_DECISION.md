# B4.5 — final gate decision

**Engineering improvement verified; real inference/activation blocked. No alpha or trading promotion.**

| Dimension | Decision |
|---|---|
| Authorized daily source and completion component | VERIFIED WITH REAL AUTHORIZED COMPLETED BARS |
| Full feature→prediction→delayed-score chain | VERIFIED WITH ISOLATED FIXTURES ONLY |
| Model-input eligibility | BLOCKED: zero qualified current feature cross-sections |
| Passive recording | OFF; not eligible for activation yet |
| Genuine outcome evaluation | NO GENUINE OBSERVATIONS |
| Trading | NOT AUTHORIZED IN B4.5 |

## Required answers

1. **Genuine authorized bars fetched?** Yes: four daily HTTP200 responses,28 observations of14 distinct bars, two stocks/seven sessions each.
2. **Completion established?** Identical post-close+30minute snapshots at least2seconds apart, explicit NSE calendar and strict OHLCV validation. This is operational stability, not irreversible exchange finality or model qualification.
3. **Source/times?** Upstox V3 historical daily endpoint;2026-10-23T16:13:27.441106Z..16:13:33.274007Z. Exact URLs/hashes are in the source manifest; one master and two action GETs also succeeded.
4. **Publication times known?** No. First observed/retrieved/validated instants are recorded, original publication remains null.
5. **Identity chain verified?** Two current identities resolved, no full historical feature-window continuity certified. Master resolved40 symbols; only the two pilots were registered for bounded inspection.
6. **Four unresolved discrepancies?** BAJFINANCE, DRREDDY, KOTAKBANK and NESTLEIND; all remain excluded, with exact identifiers in the identity report.
7. **Action repairs?** Real responses now archived/hashed and normalized into a dated register; empty/incomplete responses cannot establish absence. No entitlement or adjustment history was newly certified.
8. **Remaining blockers?** Required identity/action/unit coverage,126-return history, current cutoff close, sufficient past/future calendar scope and15-stock eligible cross-section. October23 was missing in both source responses.
9. **Valid current feature stocks?** Zero. Each pilot has seven stable closes, at most six adjacent returns before further evidence checks; the explicit preview rejects insufficient calendar lookback.
10. **Enough stocks for rank IC?** No. Minimum15 is preserved; two inspected stocks cannot demonstrate the original ranking effect.
11. **Ridge frozen/reproducible?** Yes: existing saved Ridge, no fit, fixed parameters/schema and code hashes. Twenty archived scores reproduced exactly. Final freeze16:34:50.704328Z; earlier OFF development freezes retained.
12. **Controls frozen?** Fixed20-session momentum on matched inputs. Optional XGBoost deliberately omitted, not retuned.
13. **Forecast reproducibility?** Demonstrated with the isolated fixture's source events, matrix, frozen artifact and exact repeated commitment. No genuine forecast exists to reproduce yet.
14. **Restart/duplicates?** Passed: unique transaction-backed commitments, simultaneous retries, hash-chain validation and backend restart tests.
15. **Future leakage blocked?** Tested availability-before-generation, pre-open cutoff, frozen processing, future-bar exclusion and snapshot-race rejection. No historical prediction was relabeled prospective.
16. **Mature scoring without edits?** Fixture chain passes: early scoring rejected;20 explicit simulated sessions later produce a new immutable score. Revisions preserve old forecasts/scores and require requalification.
17. **Genuine future predictions?** Zero. DRY_RUN commitments remain separate and count as zero genuine evidence.
18. **Genuine future outcomes?** Zero. No claim of elapsed20-session prospective time.
19. **Eligible for explicit activation?** No. Recorder remains OFF and activation checks reject missing inputs/calendar.
20. **Exact starting condition?** Support a coherent history of at least127 closes/126 valid returns for at least15 fixed-rule candidates, qualified calendar slots covering required lookback and20 future sessions, supported identity/action/unit evidence, a stable current cutoff bar and all data observed before pre-open generation; then verify the unchanged freeze and explicitly opt in. Current collector intentionally does not automate that expansion.
21. **Accounts/protected evidence changed?** All212 checkpointed files, all122 sealed B4.3 artifacts and all58 B4.4 artifacts are unchanged. `.env` metadata is unchanged. Runtime files snapshotted before browser QA are hash-identical afterward; no existing user account was selected. There was no pre-task account-content snapshot, so that stronger historical assertion is not made. Only new research/test databases and the unsealed frontend composition/new UI were added or changed; historical results/gates/C++ behavior remain untouched. The known old `.gitignore` baseline mismatch remains visible.
22. **Next highest-value action?** Acquire/review one complete pilot identity/action/consistent-price lookback through an explicit bounded authorized plan, then extend the data-quality rule—not a performance filter—to15 stocks. Continue observed availability capture; do not add another model or demand order-book execution evidence irrelevant to daily ranking.

## Validation and limitations

Final: **732 Python passed/1 known pre-existing failure;78 frontend passed; production build passed;5 C++ Release targets passed; actual Firefox research and synthetic BUY/SELL/expiry passed.** Seven required reports and machine-readable projections exist. See [QA](B4_5_BROWSER_AND_REGRESSION_QA.md), [preservation](outputs/b4_5/v1/preservation.json), [final snapshot](outputs/b4_5/v1/snapshots/final-v1/status.json), [fixture proof](outputs/b4_5/v1/dry-run-v1/acceptance.json).

Local hash chains do not defeat a privileged administrator; reviewed evidence manifests still require genuine documentary review; the calendar/collector intentionally cover a small pilot, and full-ledger validation is not production-scale storage. Provider access does not imply redistribution rights. Frozen historical vendor-trained Ridge is exploratory, not newly independently certified. Formal prospective statistics remain unavailable until the predeclared sample and dependence checks pass.

No historical backtest, new model fit, HMM/MVO optimization, P&L, automatic virtual trading, broker execution or new data-access subscription occurred. Existing manual synthetic trading was exercised only in fresh acceptance accounts. All temporary QA services stopped. **Stop after B4.5.**
