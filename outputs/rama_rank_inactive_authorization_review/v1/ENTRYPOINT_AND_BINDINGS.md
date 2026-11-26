# Accepted entrypoint and bindings

The accepted adapter is `research.safety_control_capture.adapter.SafetyRecorder`. Its protocol hash is `02ee3bb29a44dbb4c0b7e7c80872221cb7fa4abed8a3c379a4d2bc8749d674b4`; processing hash is `a6c03cde490b5cf0ef9a6d19279d621ca72817c795930cb15539ba9555b979ed`.

The copied proposed payload binds all 95 code and 13 data pins, the original OFF configuration, parent revision 8 and independent acceptance evidence. All 91 parent code pins remain unchanged; candidate 9 adds four modules. Validation checks registered scientific compatibility, recorder definitions, frozen Ridge and library versions. The earlier scoped PASS covers 15 independent tests and 82 retained regressions; it grants no authority.

The inherited approval method at `research/safety_b493/adapter.py:36` checks base approvals and first-signal scope, then deliberately refuses non-QA use at line 40. Candidate 9 also rejects self-authorization flags. The active registry is an immutable processing-data pin: repointing it would raise `IMMUTABLE_PROCESSING_DATA_CHANGED`. External inactive review is possible; a registry edit cannot enable the accepted adapter.

Exact sealed prior review/collector sources are privately loaded with output roots directed to this new scratch laboratory. This new harness has its own source identity and is not accepted production processing. No candidate code changed and no material genuine-integrity defect was demonstrated.

Run these read-only commands from the confirmed repository:

```bash
PYTHONPATH=. .venv/bin/python -B research/rama_accelerated/v1/verify.py
PYTHONPATH=. .venv/bin/python -B research/rama_accelerated/v1/review_cli.py rank-preview
```

Expected: identity PASS, READY_FOR_INACTIVE_REVIEW, unchanged active registry, recorder OFF and genuine deployment NO-GO. No applicable AGENTS.md was found. Exact source hashes are in the manifests and completion seal.
