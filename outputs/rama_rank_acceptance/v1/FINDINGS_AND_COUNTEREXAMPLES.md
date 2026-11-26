# Independent findings and original counterexamples

**C7-ACCEPT-01, MEDIUM, reproduced twice.** A direct evaluation obtains an event
snapshot. Before its calculation, another authorized QA recorder commits an
identity correction and durable invalidation. Evaluation still returns mean delta
IC **0.9390243902439026**, with neither ledger-head binding
nor view marker. A subsequent read suppresses it (null IC). The two pairs of exact
ledger heads and emitted observations are in findings.json and both XML files.

The old metrics are valid for the earlier ledger snapshot. The defect is their
unversioned presentation after a correction completed before calculation, analogous
to the stale batch-view defect that candidate7 explicitly repaired. This finding
does not claim an altered label, corrupt ledger, unsafe live activation or an
impossible guarantee about corrections arriving after a result is returned.

Smallest correction: bind direct evaluate results to the event-chain head actually
read, state that snapshot boundary, and make consumers treat later heads separately.
If the API promises latest-head metrics, recheck the head and suppress/retry when
it changes. Validate the unchanged deterministic interleaving case. No repair or
next numbered review was launched here; candidate7 implementation is untouched.

All six original B4.9.6 counterexamples now pass unchanged against candidate7:
late history at prediction and outcome; same-symbol mixed-action gap; stale batch
response after invalidation; lost intent ACK attribution; and initialization window
classification. Correct batch views retain their explicit as-of ledger head even
when a later correction commits during the read. A fresh read rejects those metrics.

The second red new probe expected an immediate durable rejection receipt after
its ACK was lost. Actual behavior is explicit PersistenceUnresolved with durable
intent known present and no claimed business success. An independently observed
retry returns the same durable rejection, with exactly one rejection and no outcome.
This is a stricter-test expectation/availability observation, not a second material
safety failure under the explicit-uncertainty contract. The initial failing assertion
and exact stack are retained. Neither unknown persistence nor this red probe is
silently called a passing immediate-recovery result.
