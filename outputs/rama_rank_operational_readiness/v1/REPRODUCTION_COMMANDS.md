# Read-only reproduction

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B research/rama_integrated_readiness/v1/verify_evidence.py
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_integrated_readiness/v1/test_readiness.py --basetemp=/tmp/rama_readiness_review
```

The verifier checks the immutable accepted candidate binding, original registry, OFF controls, raw-source cache and prior seals. Tests invoke the inherited authorization method on uninitialized in-memory objects only; no genuine recorder constructor or write is called. They do not repair or authorize the operational path. Avoid writing a new JUnit receipt into this sealed directory. Registration-review input files and hashes are in `registration_review_inputs.json`. Producer scripts create outputs exclusively and must not be rerun into occupied versions.
