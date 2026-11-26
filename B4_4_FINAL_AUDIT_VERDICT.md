# B4.4 — final independent verdict

**F — MIXED FINDINGS.** Core ranking/label/inference mathematics reproduces, one reporting count is wrong, and historical predictive information remains weak and underpowered rather than conclusively absent. Portfolio execution and current deployment have separate unresolved evidence requirements. No old decision is retroactively upgraded.

## Twenty required answers

1. **IC reproduced?** Yes: XGB.0157487456627259, Ridge.0495663359691228; date error≤2.23e−16.
2. **IC mathematically correct?** Yes for available labels and average ties; not pooled observations. This does not certify the input universe/vintage.
3. **Ridge beats XGB?** Descriptively yes, mean paired difference+.03381759 and positive in every fold.
4. **Statistically credible superiority?** Not established: HAC p=.05958, retrospective four-comparison Holm.11917, bootstrap interval includes zero.
5. **Momentum/reversal controls?** Ridge beats negative momentum and vol-momentum after local correction, not convincingly reversal; own absolute IC also uncertain.
6. **Positive controls?** All12 strong-signal replicates detect at strengths≥.1; weak.03 detects6/12.
7. **Null controls?** 1/12 false detections. No ubiquitous positive findings, but too few replicates to prove nominal size.
8. **Leakage/alignment bugs?** No confirmed arithmetic leak in the checked B4.3 chain. Same-day/future attacks rejected. Survivor selection, retrospective actions and publication revisions remain unresolved data biases.
9. **Folds/purge?** Reproduced strict forward label-end boundaries; preprocessing reconstructed from training only. A separate embargo is not automatically needed after a pure forward20-label purge.
10. **Multiple testing?** Original four-test Holm calculation is correct for that family, not all BTP research. New Ridge contrasts are retrospective, not independent confirmation.
11. **Wrong gate criterion?** No confirmed statistical gate wiring error explains IC rejection. `Level0` is candidate-relative, not a valid global assertion of no information. Fixed forward ABSTAIN is a snapshot, not a generic promotion engine.
12. **Forecast rejected solely for execution?** No: predictive metrics were computed. Missing execution separately blocks P&L; XGB's incremental gates fail on their own numbers.
13. **Unsupported/contradictory thresholds?** .01 IC,126 history,15 stocks,50 state mass are prespecified project heuristics, not externally validated optima. All-year sign consistency is conservative. Current-source constraints prevent deployment, not development calculations.
14. **Paper fidelity?** Percentile XGB regression and monthly Top10 mechanism reproduced with explicit adaptations; missing Bloomberg inputs/full paper prevent exact replication.
15. **Specific blockers?** Four old/current ISIN chains; HDFCBANK half-scale units; RELIANCE bonus/rights/demerger entitlements; missing special sessions; incomplete dividends/action absence and publication vintage.
16. **Clean subset?** Two internally clean62-session candidates plus a TCS dividend interruption found. Fitness for a defensible execution ledger remains unproven; no simulated financial returns produced.
17. **HMM/MVO errors?** Saved filter/mixture/risk arithmetic reproduces. Reporting22 paired sensitivity targets should be13. Mean/error horizon approximations and fixed exposure constrain interpretation; no demonstrated material forecasting arithmetic defect.
18. **Negative findings overturned?** No. Count-only correction leaves IC, losses, weights and original gates unchanged.
19. **Worth passive tracking?** Ridge merits conditional exploratory observation, not validated alpha. Current completed-bar inputs and pre-outcome freeze protocol are absent, so recorder is not implemented/activated and count remains0. Passive research need not require trading promotion once those prerequisites exist.
20. **Highest-value next action?** Establish one verifiable completed-bar/action/identity and publication-time input chain for the existing frozen simple baseline, then authorize a pre-outcome passive observation protocol—no new alpha architecture.

## Verification and handoff

Full Python:685 passed, one unchanged pre-existing `.gitignore` hash failure. Six new audit cases passed. Old denominator algorithm fails the targeted regression; versioned corrected projection passes.75 frontend tests, production build,5 C++ Release targets passed. Actual Firefox research/date/ranking and synthetic BUY/SELL/expiry plus exact-fee/balanced-ledger checks execute in a fresh test database; no user paper account touched. See [receipts](outputs/b4_4/v1/regression_receipt.json), [preservation](outputs/b4_4/v1/preservation.json) and [browser](outputs/b4_4/v1/browser-v1/acceptance.json).

Reports: [summary](B4_4_FORENSIC_AUDIT_SUMMARY.md), [gates](B4_4_PROMOTION_GATE_CAUSALITY.md), [Ridge](B4_4_RIDGE_SIGNAL_INVESTIGATION.md), [data/leakage](B4_4_DATA_AND_LEAKAGE_AUDIT.md), [controls](B4_4_POSITIVE_NEGATIVE_CONTROL_RESULTS.md). Code/new outputs are separate; protected research and `.env` remain untouched. No UI redesign, live-data substitution, historical P&L, broker order, automatic strategy activation or B4.5. Stop after B4.4.
