# B4.5 — prospective evaluation plan

**Preregistered before any genuine prediction.** Ridge versus fixed momentum is the sole confirmatory comparison for this prospective experiment; optional XGB is omitted. Historical BTP model selection is not erased by this smaller new family.

Each observation is one pre-open signal date with at least15 matched eligible stocks, original immutable scores and20 explicitly listed future sessions. Outcome is final completed close divided by the committed preceding-session anchor close minus1, only when all20 session bars and identity/action/unit coverage pass. It is an analytical price-return label, not total return, trade entry, execution P&L or an investment recommendation.

No outcome is attached before the final session ends and qualified stable bars are observed. Every originally forecast security must have an acceptable outcome; no favorable survivor-only subset is selected. Missing outcomes remain pending/unavailable. Unknown corporate actions, reorganizations, missing closes, changed calendars and unit discontinuities block scoring. Outcome corrections create a new source-linked scoring event; they never overwrite a forecast or old score. Revised input bars append prediction invalidations. Current evaluation excludes invalidated predictions and flags superseded outcome evidence until rescored.

## Metrics and statistical decision

- Date-level cross-sectional Spearman IC with average ties, separately for Ridge and momentum.
- Descriptive mean/median IC, paired differences, coverage, exclusions, pending/invalid counts, source revisions and chronological stability.
- Minimum126 matched scored dates in the **same frozen experiment** before formal dependent inference. This is a project threshold, not a power guarantee.
- HAC40 lags and40-session moving-block bootstrap,1000 repetitions, seed45; preserve missing calendar positions instead of compressing them away. Year-boundary/gap limitations can keep inference unavailable even at126 scores.
- One registered paired hypothesis; Holm adjustment has family size1. Any later added comparisons require a new declared family/protocol.
- Positive paired mean, lower95% block bound above zero and adjusted p<.05 are prerequisites for later manual review, alongside quarter stability and a nonoverlapping-horizon sensitivity check. No automatic promotion is implemented.
- Nonoverlapping subsets use actual committed horizon intersections, not every twentieth nonmissing score. Overlapping20-session labels are never treated as independent stock-day trials.
- Interim reporting is descriptive only; no early significance-based selection, retraining or stopping for an attractive result.

[Frozen scoring configuration](outputs/b4_5/v1/snapshots/final-v1/scoring_configuration.json), [current evaluation](outputs/b4_5/v1/snapshots/final-v1/status.json), implementation `research/prospective_b45/evaluation.py`.

Current genuine sample: **0 predictions,0 outcomes,0 nonoverlapping dates**. All genuine mean/median IC and confidence intervals are null. The separate fixture exercise is clock-injected2030 test data, never elapsed real observation time. No claim that twenty prospective sessions elapsed during development is made.

Even successful future IC inference would not authorize fills, trading, CAGR, Sharpe, costs, brokerage connectivity or portfolio performance certification. Those require separate evidence and authorization.
