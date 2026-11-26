# A3.4 Stage 1 signal implementation

Status: completed predictive research; historical execution remains blocked.

The independent `research/nse_alpha_stage1` package uses the 40 qualified
equities and NIFTY 50 only within 2017-01-02–2023-12-31. It does not import a
portfolio backtester, train an HMM, generate orders, or calculate NAV, strategy
Sharpe, profits, or trading costs. Results are labeled
`NON_EXECUTABLE_FIXED_PANEL_HISTORICAL_EXPLORATORY`.

## Data admission

The admitted session calendar has 1,731 dates, including the existing qualified
special sessions. Each equity supplies 1,729 observations; NIFTY supplies 1,725.
Missing sessions remain explicit. Adjusted returns are never forward-filled or
replaced with zero. The upstream documentation describes adjusted close as
split/dividend adjusted. The adjustment-factor identity reconciles to supplied
dividends with maximum relative error below 8.9e-7, against a fixed 1e-5 limit.
This establishes internal return consistency, not independent raw-quote or
investable total-return certification.

Six rights/demerger returns with unverified entitlement treatment are excluded:
two BHARTIARTL, two RELIANCE, one GRASIM, and one TATASTEEL observation. Forward
labels crossing those returns are also invalid. One INDUSINDBK observation
exceeds the frozen absolute-return threshold of 30% and is excluded/flagged;
an extreme return may be genuine, so this conservative exclusion is a limitation,
not proof of a bad quote. All rejected/missing rows remain visible in the quality
exports. No supplier values or earlier manifests were modified.

## Components

- `data.py`: qualified chronological loader and return/action audit.
- `signals.py`: lagged market OLS, residual reversal, ranks, and forward labels.
- `secondary.py`: H2 activity partitions, H3 volatility-scaled momentum, and H4.
- `statistics.py`: daily Spearman IC, dependence-aware uncertainty and diagnostics.
- `experiment.py`: protocol freeze, registered folds, checksums and preservation.
- `reference_controls.py`: separately registered exact A3.3 compounded controls.
- `reporting.py`: read saved results for coverage/stability presentation audits.
- `provenance_check.py`: bounded official quote verification attempts.
- `validation.py`: full Python/C++ checks and source/input hashes.

The later-stage regime interface only aligns probability observations and
validates normalization. No regime-conditioned strategy has been evaluated.

## Reproduction

```bash
.venv/bin/python run_nse_stage1.py --prepare-only
.venv/bin/python run_nse_stage1.py
.venv/bin/python -m research.nse_alpha_stage1.reference_controls
.venv/bin/python -m research.nse_alpha_stage1.reporting
.venv/bin/python -m research.nse_alpha_stage1.validation
```

The completed main run is reused without reevaluation. A protocol mismatch or
partial registry blocks silent reruns. The separate reference-control command
also reuses its completed registry. Outputs are under
`outputs/nse_a3_4_stage1/`, separate from A3.3 and A3.4.1.
