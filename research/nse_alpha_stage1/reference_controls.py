"""Required A3.3 compounded-return controls; preserve the first frozen run."""
import json
from pathlib import Path

import pandas as pd

from . import OUTPUT_LABEL
from .signals import cumulative_return, ranks, fold_mask
from .statistics import daily_quality, hac_mean, block_mean_ci, bh_adjust


def run_reference_controls(root="."):
    root = Path(root).resolve()
    source = root / "outputs/nse_a3_4_stage1/v1"
    output = root / "outputs/nse_a3_4_stage1/original_reference_controls/v1"
    if (output / "registry.json").exists():
        return json.loads((output / "registry.json").read_text())
    output.mkdir(parents=True, exist_ok=True)
    # Freeze this mandatory reference definition before evaluating it. The
    # primary signals, their parameters, and the first result files do not change.
    definition = {"schema_version": "stage1-reference-definition-v1", "origin": "User-required original A3.3 raw-return reversal reference",
                  "formula": "rank of negative compounded adjusted return over 3 or 5 sessions",
                  "reason_for_separate_version": "initial matched controls summed arithmetic daily returns",
                  "horizons": [1, 5], "reversal_windows": [3, 5], "folds": [2021, 2022, 2023],
                  "parameter_selection": "none", "changes_primary_research": False, "label": OUTPUT_LABEL}
    (output / "definition_frozen.json").write_text(json.dumps(definition, indent=2) + "\n")
    returns = pd.read_parquet(source / "validated_vendor_adjusted_returns.parquet")
    scores = pd.read_parquet(source / "signal_observations_NON_EXECUTABLE.parquet")
    original_daily = pd.read_parquet(source / "daily_predictive_diagnostics_NON_EXECUTABLE.parquet")
    trials, pooled, paired, observations = [], [], [], []
    for window in [3, 5]:
        name = f"C_A33_compounded_reversal_{window}"
        signal = ranks(-cumulative_return(returns, window))
        for horizon in [1, 5]:
            labels = pd.read_parquet(source / f"forward_return_labels_{horizon}_NON_EXECUTABLE.parquet")
            end = pd.read_csv(source / f"label_end_sessions_{horizon}.csv", index_col=0, parse_dates=True).label_end
            end = pd.to_datetime(end)
            pieces = []
            for year in [2021, 2022, 2023]:
                dates = returns.index[fold_mask(returns.index, end, year)]
                daily = daily_quality(signal.loc[dates], labels.loc[dates])
                pieces.append(daily)
                observations.append(daily.assign(signal=name, horizon=horizon, fold=year, label=OUTPUT_LABEL))
                trials.append({"trial_id": f"original_reference:{name}:h{horizon}:fold{year}", "fold": year, "signal": name,
                               "horizon": horizon, "status": "COMPLETED", "train_end": f"{year - 1}-12-31",
                               "last_label_end": str(end.loc[dates].max().date()), "label": OUTPUT_LABEL})
            merged = pd.concat(pieces)
            lo, hi = block_mean_ci(merged.ic)
            pooled.append({"analysis": "original_reference", "signal": name, "horizon": horizon, **hac_mean(merged.ic),
                           "bootstrap_ci_low": lo, "bootstrap_ci_high": hi, "evaluated_ic_days": int(merged.ic.notna().sum()),
                           "positive_fold_count": sum(piece.ic.mean() > 0 for piece in pieces),
                           "mean_top_bottom_spread_NON_EXECUTABLE": merged.iloc[:, -1].mean(), "output_label": OUTPUT_LABEL})
            base = original_daily[(original_daily.analysis == "main") & (original_daily.signal == f"H1_residual_{window}") & (original_daily.horizon == horizon)].ic
            diff = base - merged.ic
            lo, hi = block_mean_ci(diff)
            paired.append({"signal": f"H1_residual_{window}", "control": name, "horizon": horizon, **hac_mean(diff),
                           "bootstrap_ci_low": lo, "bootstrap_ci_high": hi, "comparison": "paired_daily_IC_difference_NON_EXECUTABLE"})
    pd.concat(observations).to_parquet(output / "reference_daily_IC_NON_EXECUTABLE.parquet")
    pooled = pd.DataFrame(pooled)
    old_pooled = pd.read_csv(source / "pooled_predictive_summary.csv")
    combined = pd.concat([old_pooled, pooled], ignore_index=True)
    combined["global_bh_q_all_64_pooled_tests"] = bh_adjust(combined.hac_p_value)
    combined.to_csv(output / "all_64_pooled_tests.csv", index=False)
    paired = pd.concat([pd.read_csv(source / "paired_signal_control_IC_comparisons.csv"), pd.DataFrame(paired)], ignore_index=True)
    paired["bh_q_all_12_paired_tests"] = bh_adjust(paired.hac_p_value)
    paired.to_csv(output / "all_12_paired_comparisons.csv", index=False)
    registry = {**definition, "completed_trial_count": len(trials), "trials": trials,
                "initial_frozen_trials_preserved": 180, "total_registered_fold_trials": 180 + len(trials),
                "initial_pooled_tests": 60, "expanded_multiplicity_tests": 64, "total_paired_tests": len(paired)}
    (output / "registry.json").write_text(json.dumps(registry, indent=2) + "\n")
    main_registry = json.loads((root / "A3_4_STAGE1_TRIAL_REGISTRY.json").read_text())
    main_registry["original_reference_supplement"] = {"registry": str((output / "registry.json").relative_to(root)),
                                                    "trials": trials, "completed_trial_count": len(trials),
                                                    "reason": definition["reason_for_separate_version"]}
    main_registry["total_registered_fold_trials_including_required_original_reference"] = 180 + len(trials)
    main_registry["total_pooled_tests_including_reference"] = 64
    main_registry["total_paired_tests_including_reference"] = len(paired)
    (root / "A3_4_STAGE1_TRIAL_REGISTRY.json").write_text(json.dumps(main_registry, indent=2) + "\n")
    return registry


if __name__ == "__main__":
    result = run_reference_controls()
    print(json.dumps({k: v for k, v in result.items() if k != "trials"}, indent=2))
