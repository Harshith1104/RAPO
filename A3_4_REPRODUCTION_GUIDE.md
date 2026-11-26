# A3.4 reproduction guide — Stage 0

Run from the repository root with the existing Python environment:

```bash
.venv/bin/python run_nse_a3_4.py --stage 0
.venv/bin/python -m pytest research/nse_alpha_lab/tests -q -rx
.venv/bin/python -m pytest -q
ctest --test-dir hft_engine/build-release --output-on-failure
```

Stage 0 reads the existing archive; it does not call A3.3's experiment runner or
report refresh. It writes only `outputs/nse_a3_4/stage0/`. Repeated audits increment
the diagnostic-run count; they do not add trading experiments.

This command must stop with `STAGE_1_BLOCKED` while findings remain unresolved:

```bash
.venv/bin/python run_nse_a3_4.py --stage 1
```

Important outputs:

- `stage_gate.json`: executable stop decision.
- `preservation_receipt.json`: archive hashes and reconciliation evidence.
- `experiment_registry.json`: zero new trials and six blocked candidate plans.
- `stage0_*_daily_pnl_attribution.parquet`: reconstructed contribution ledgers.
- `stage0_*_matched_attribution.csv`: overlay-minus-base decomposition.
- `stage0_archived_regime_diagnostics_{2,3}.csv`: archived forecast and inferred
  filtered probabilities, entropy, confidence, and descriptive forward labels.
- `stage0_regime_stability.csv`, transition durations and state runs.
- `stage0_conditional_forward_outcomes.csv`: boundary-purged descriptive labels.
- `stage0_mean_covariance_estimation.csv`: annual estimation-error diagnostics.
- `stage0_split_price_evidence.csv` and `source_provenance.csv`.

The frozen A3.3 protocol supplies the original seed and source identifiers;
the receipt records the manifest and config hashes. This directory has no Git
commit, recorded explicitly as `not-a-git-worktree`. A3.3 environment versions
remain archived; verification results record the current Python runtime.

The four expected failures are intentional reproductions of unresolved legacy
defects. Do not remove them or treat them as a clean correctness certificate.
No fresh holdout, new model, or historical NSE signal performance is generated
by this audit.
