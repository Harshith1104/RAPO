# Bounded independent commands

From `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW`:

```bash
RAMA_ACCEPT_VERSION=7 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B research/candidate9_independent_acceptance/v1/run.py candidate7_original -k test_original_C7_race
RAMA_ACCEPT_VERSION=8 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B research/candidate9_independent_acceptance/v1/run.py candidate8_original_and_repair -k 'test_original_C7_race or test_handoff_original_C8_case'
RAMA_ACCEPT_VERSION=9 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B research/candidate9_independent_acceptance/v1/run.py candidate9_independent
```

Expected statuses are 1,1,0 respectively: original candidate 7 fails one ordinary assertion; candidate 8 passes the C7 case and fails its control-race assertion; candidate 9 passes all 15. There are no xfails. Outputs and scratch directories are exclusive versioned receipts; do not overwrite them on replay. A new explicit run label yields new receipts. The independent source binds the actual class/protocol revision and preserves the original assertion bodies. No candidate 9 developer wrapper is imported. The final report verifies rather than reruns the sealed unaffected 82 cases.
