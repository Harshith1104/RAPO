# RAMA-Rank — Six counterexamples and five root causes

| Class | Audit finding | Engineering disposition | Focused repair |
| --- | --- | --- | --- |
| A1 | B496-N01 | FIXED | Endorsement causally covers all existing observations in the actual consumed scope,both receipt versions;scope hash/source versions bound;equal instants retain prior convention;no TTL |
| A2 | B496-N02 | FIXED | Source-bound positive events assessed individually;unknown/contradictory siblings and incomplete scope recorded separately;durable invalidations remain monotonic |
| A3 | B496-N03 | FIXED | Batch key binds scientific lineage and censor deadline;recovered/current views recheck prediction+outcome sources,invalidation,latest dependency review and superseding outcomes;stale views have no current metrics |
| A4 | B496-N04 | FIXED | Read-back determines present/absent;unreadable storage yieldsunknown;all return explicit unresolved,never business success |
| A5 | B496-N05 | FIXED | All DDL+namespace+immutable candidate/start binding share BEGIN IMMEDIATE;partial/conflicting stores reject;unavailable reads are typedunresolved;no genuine migration |

The preserved candidate6run reproduces all **six ordinary failures**:late history at prediction and outcome,one mixed-action/same-symbol gap,stale batch response,intent ACKmetadata,and namespace initialization race. The same run includes one other-symbol-gap positive contrast which passes. Exact original test functions and assertions are replayed via a new isolated module alias with candidate7settings,restart routing and consistent source generator;the old test file remains hash-identical. Every class has materially different additional cases. `six_counterexample_matrix.json`and XML/logs contain the full case trace and before/after witnesses. No failure was marked xfail or assertion weakened.
