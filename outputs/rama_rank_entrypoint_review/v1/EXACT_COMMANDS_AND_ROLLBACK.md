# Exact safe commands and operator checks

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B research/rama_readiness_program/v1/rank_entrypoint.py review
PYTHONPATH=. .venv/bin/python -B research/rama_readiness_program/v1/verify.py
PYTHONPATH=. .venv/bin/python -B research/rama_readiness_program/v1/rank_entrypoint.py scratch --root outputs/rama_rank_entrypoint_review/v1/scratch/operator_review_new
```

Expected review: package identityPASS, GO for inactive registration/design review, NO-GO for genuine deployment/activation, exact accepted hashes, `registry_updated:false`, `approvals_granted:false`, `activated:false`. Verification must show no seal drift and OFF controls. Scratch must use a new directory under this mission's Rank scratch root; it returns one checkpoint hash reused across restart and only synthetic events. Do not rerun producers or tests into a sealed occupied output/basetemp directory.

There is deliberately no register/approve/activate command in this package. Submitting the proposed files to the active registry would violate the current binding. A future mutating command must belong to a separately approved registration/deployment mechanism with its exact new identities and reviewed expected-old-state preconditions; inventing a command now would misstate readiness. These safe commands make the current decision reviewable without executing that future step.

Before authorizing any later stage, independently check the subject code/data/model/protocol hashes, real loaded adapter, accepted scope, external registration event, distinct design/passive evidence and their ordered dates/expiry, destination/namespace, future first signal, source/calendar/action readiness and operator stop/monitoring plan. Missing or changed evidence means deny before ledger creation or append. A new wrapper is not automatically the accepted processing closure.

Rollback/disable for an independently authorized future deployment: retain reviewed prior registry/config/source hashes and OFF templates; stop append capability and apply OFF/paused through the approved operator control path. Preserve every event, approval, outcome/censor record and source revision. Restore only a reviewed inactive routing/reference and leave OFF. Never delete/rewind the ledger, copy approval across identities, silently revert science or automatically reactivate on restart. Current controls remain unchanged; no rollback is executed here.
