# Reproduction and exact scope

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
PYTHONPATH=. .venv/bin/python -B research/rama_readiness_program/v1/collector_cli.py plan
PYTHONPATH=. .venv/bin/python -B research/rama_readiness_program/v1/verify.py
PYTHONPATH=. .venv/bin/python -B research/rama_readiness_program/v1/collector_cli.py demo --root outputs/rama_x_prospective_program/v1/scratch/operator_demo_new
mkdir -p outputs/rama_x_prospective_program/v1/scratch
PYTHONPATH=. PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_readiness_program/v1/test_program.py --basetemp=outputs/rama_x_prospective_program/v1/scratch/operator_tests_new
```

Use fresh scratch directories and do not write newJUnit output into sealed artifact paths. Producer scripts create versioned artifacts exclusively and are not rerun into occupied versions. Demo writes only synthetic and already exposed sample archives,never market requests or future evidence. Plan must showOFF with no transport,prediction API or scheduler. Verify must show current seals and immutable prior evidence match.

Final46 tests pass;earlier runs are retained and not summed. The first run had28 setup errors because the new basetemp parent did not exist;creating that new parent resolved it. Later tests added strict malformed-JSON/ZIP-size checks,exact registration-pin/registry-coupling assertions and read-only verifier checks. The proposal explicitly separates pre-fit gates from future final-sample gates. Only new research code and unsealed draft artifacts changed;no accepted candidate repair or independent acceptance cycle followed.

No models,features or new challenger performance were evaluated. No new historical recovery campaign,live source collection,forward observations,prediction/outcome records,registration,approval,activation,scheduling,trading,account action orpaid subscription occurred. The only network requests were two current policy pages. The archive is an inactive local prototype with synthetic/exposed validation coverage,not production transport or full qualification certification. Remaining source permissions,complete scope,clock/operational controls and future independent deployment acceptance are explicit blockers.
