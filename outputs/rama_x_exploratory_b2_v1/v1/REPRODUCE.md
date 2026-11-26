# Reproduction and checkpoints

Run from `/home/hxax/Downloads/BTP/BTP_WEB_FINAL/BTP_Eval_NEW` with its existing `.venv/bin/python -B`. All paths resolve here. No hidden account state or credentials are used. Existing artifacts are exclusive/immutable: do not rerun a producer against occupied outputs.

Completed execution sequence:

```bash
.venv/bin/python -B research/rama_x_exploratory_b2_v1/v1/freeze.py
.venv/bin/python -B research/rama_x_exploratory_b2_v1/v1/study.py prepare
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -B -m pytest -q -p no:cacheprovider research/rama_x_exploratory_b2_v1/v1/test_study.py --basetemp=/tmp/rama_x_exploratory_b2_v1_v1 --junitxml=outputs/rama_x_exploratory_b2_v1/v1/validation.xml
.venv/bin/python -B research/rama_x_exploratory_b2_v1/v1/preflight.py
.venv/bin/python -B research/rama_x_exploratory_b2_v1/v1/study.py run
```

To verify all frozen projections, paired IC and seeded bootstrap outputs **without refitting or modifying results**:

```bash
.venv/bin/python -B research/rama_x_exploratory_b2_v1/v1/reproduce.py
```

Optional `--refit` repeats the same 18 fixed historical fits and compares saved coefficients. Its receipt goes to a new `/tmp/rama_x_exploratory_reproduce_*` directory; no protected file changes. It is not needed for routine review. The default replay was run for this handoff. Source/config drift raises an error before computation. Frozen inputs, precise source URLs and current response bytes are supplied in the manifests/evidence directory, with original vintage left unknown. The initial preservation baseline, source re-fetch and protocol/config freeze are retained checkpoints; do not recreate or overwrite them on interruption.

Environment and package versions are in `environment_receipt.json`. `completion_receipt.json` binds every delivered artifact. It grants no RAMA-Rank scientific or operational approval.
