from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from . import OUTPUT_LABEL, VERSION
from .data import load_predictive_data, digest
from .signals import build_h1, forward_labels, fold_mask
from .secondary import build_secondary, activity_partitions
from .statistics import daily_quality, summarize_quality, bh_adjust, hac_mean, block_mean_ci


def protected_inventory(root):
    roots = ["outputs", "src", "tests", "research/nse_alpha", "research/nse_alpha_lab", "research/nse_alpha_repair", "research_pipeline", "hft_engine"]
    paths = []
    for name in roots:
        for path in (root / name).rglob("*"):
            if not path.is_file() or "__pycache__" in path.parts or "nse_a3_4_stage1" in path.parts:
                continue
            if name == "hft_engine" and any(part.startswith("build") for part in path.parts):
                continue
            paths.append(path)
    paths += [p for p in root.glob("*.md") if not p.name.startswith("A3_4_STAGE1_")]
    paths += [p for p in root.glob("*.json") if not p.name.startswith("A3_4_STAGE1_")]
    paths += list(root.glob("*.csv"))
    return {str(p.relative_to(root)): digest(p) for p in sorted(set(paths))}


def prepare(root):
    output = root / "outputs/nse_a3_4_stage1/v1"
    path = root / "research/nse_alpha_stage1/configs/protocol_v1.json"
    config = json.loads(path.read_text())
    if output.exists():
        saved = json.loads((output / "protocol_frozen.json").read_text())
        if saved["protocol_sha256"] != digest(path):
            raise RuntimeError("protocol differs from frozen specification; do not overwrite trials")
        return output, config
    before = protected_inventory(root)
    output.mkdir(parents=True, exist_ok=False)
    payload = {"schema_version": "stage1-freeze-v1", "version": VERSION,
               "frozen_at_utc": datetime.now(timezone.utc).isoformat(), "protocol_sha256": digest(path),
               "protocol": config, "output_label": OUTPUT_LABEL,
               "manifest_sha256": digest(root / "FREE_NSE_DATA_MANIFEST.json"),
               "protected_hashes": before, "git_commit": "not-a-git-worktree"}
    (output / "protocol_frozen.json").write_text(json.dumps(payload, indent=2) + "\n")
    return output, config


def verify_preservation(root, output):
    before = json.loads((output / "protocol_frozen.json").read_text())["protected_hashes"]
    changed = [name for name, value in before.items() if not (root / name).is_file() or digest(root / name) != value]
    if changed:
        raise RuntimeError(f"protected historical artifact changed: {changed}")
    return len(before)


def run(root=".", *, prepare_only=False):
    root = Path(root).resolve()
    output, protocol = prepare(root)
    if prepare_only:
        return {"status": "FROZEN_BEFORE_PREDICTIVE_EVALUATION", "output": str(output)}
    if (output / "completion_receipt.json").exists():
        verify_preservation(root, output)
        return {"status": "READ_EXISTING_COMPLETED_RESEARCH", "summary": str(output / "pooled_predictive_summary.csv")}
    if (output / "trial_registry.json").exists():
        raise RuntimeError("partial/completed registry exists; do not silently rerun research trials")
    data = load_predictive_data(root, protocol)
    data.audit.to_csv(output / "data_quality.csv", index=False)
    data.provenance.to_csv(output / "data_provenance.csv", index=False)
    data.observation_flags.to_parquet(output / "observation_quality_flags.parquet")
    data.returns.to_parquet(output / "validated_vendor_adjusted_returns.parquet")
    data.market_returns.to_frame().to_parquet(output / "market_price_index_returns.parquet")
    h1, auxiliary = build_h1(data.returns, data.market_returns, protocol)
    signals, activity = build_secondary(data, protocol, h1)
    if set(signals) != set(protocol["primary_signals"] + protocol["controls"]):
        raise RuntimeError("signal registry differs from frozen candidate set")
    pd.concat({name: frame for name, frame in signals.items()}, names=["signal", "session"]).to_parquet(output / "signal_observations_NON_EXECUTABLE.parquet")
    pd.concat({name: frame for name, frame in auxiliary.items()}, names=["quantity", "session"]).to_parquet(output / "residual_estimation_diagnostics.parquet")
    folds, daily_records, trials, thresholds = [], [], [], []
    all_daily = {}
    registry_path = output / "trial_registry.json"
    registry = {"schema_version": "stage1-trial-registry-v1", "protocol_sha256": digest(root / "research/nse_alpha_stage1/configs/protocol_v1.json"),
                "output_label": OUTPUT_LABEL, "historical_execution": "BLOCKED", "new_hmm_fits": 0,
                "primary_definitions": protocol["primary_signals"], "controls": protocol["controls"],
                "trials": trials, "status": "RUNNING", "selection": "none"}
    registry_path.write_text(json.dumps(registry, indent=2) + "\n")
    for horizon in protocol["forward_horizons"]:
        labels, end_dates = forward_labels(data.returns, horizon)
        labels.to_parquet(output / f"forward_return_labels_{horizon}_NON_EXECUTABLE.parquet")
        end_dates.rename("label_end").to_csv(output / f"label_end_sessions_{horizon}.csv")
        safe_actions = ~data.corporate_actions
        for k in range(1, horizon + 1):
            safe_actions &= ~data.corporate_actions.shift(-k).fillna(True)
        for year in protocol["evaluation_years"]:
            train_end = f"{year - 1}-12-31"
            valid_dates = fold_mask(data.returns.index, end_dates, year)
            dates = data.returns.index[valid_dates]
            partitions, fitted_thresholds = activity_partitions(activity, train_end)
            thresholds.append({"fold_year": year, "horizon": horizon, **fitted_thresholds})
            variants = {("main", name): signal for name, signal in signals.items()}
            variants.update({("exclude_actions", name): signal.where(safe_actions) for name, signal in signals.items()})
            variants.update({("activity_partition", name): signals["H1_residual_3"].where(partitions[name]) for name in protocol["activity_partitions"]})
            for (analysis, name), signal in variants.items():
                score, target = signal.loc[dates], labels.loc[dates]
                daily = daily_quality(score, target, minimum=protocol["minimum_cross_section"], tail_count=protocol["diagnostic_top_bottom_count"])
                summary = summarize_quality(daily, score, auxiliary["beta"], activity["low_volatility"], protocol)
                trial_id = f"{analysis}:{name}:h{horizon}:fold{year}"
                trials.append({"trial_id": trial_id, "family": name.split("_")[0], "analysis": analysis,
                               "horizon": horizon, "fold": year, "train_end": train_end,
                               "evaluation_start": str(dates.min().date()), "last_label_end": str(end_dates.loc[dates].max().date()),
                               "status": "COMPLETED", "label": OUTPUT_LABEL})
                folds.append({"trial_id": trial_id, "analysis": analysis, "signal": name, "horizon": horizon, "fold": year, **summary})
                daily_records.append(daily.assign(signal=name, horizon=horizon, fold=year, analysis=analysis, output_label=OUTPUT_LABEL))
                all_daily.setdefault((analysis, name, horizon), []).append(daily)
            registry_path.write_text(json.dumps(registry, indent=2) + "\n")
    fold_table = pd.DataFrame(folds)
    fold_table.to_csv(output / "chronological_fold_statistics.csv", index=False)
    daily_table = pd.concat(daily_records).rename_axis("session")
    daily_table.to_parquet(output / "daily_predictive_diagnostics_NON_EXECUTABLE.parquet")
    pd.DataFrame(thresholds).to_csv(output / "training_only_activity_thresholds.csv", index=False)
    pooled = []
    for (analysis, name, horizon), pieces in all_daily.items():
        daily = pd.concat(pieces).sort_index()
        stat = hac_mean(daily.ic, protocol["hac_lags"])
        lo, hi = block_mean_ci(daily.ic, block=protocol["bootstrap_block_sessions"], repetitions=protocol["bootstrap_repetitions"], seed=protocol["seed"])
        fold_values = fold_table[(fold_table.analysis == analysis) & (fold_table.signal == name) & (fold_table.horizon == horizon)]
        pooled.append({"analysis": analysis, "signal": name, "horizon": horizon, **stat,
                       "bootstrap_ci_low": lo, "bootstrap_ci_high": hi,
                       "ic_std": daily.ic.std(), "ic_ir_NOT_ANNUALIZED": daily.ic.mean() / daily.ic.std() if daily.ic.std() > 0 else np.nan,
                       "ic_session_coverage": daily.ic.notna().mean(), "evaluated_ic_days": int(daily.ic.notna().sum()),
                       "positive_fold_count": int((fold_values.mean_ic > 0).sum()), "worst_fold_mean_ic": fold_values.mean_ic.min(),
                       "mean_top_bottom_spread_NON_EXECUTABLE": daily["top_minus_bottom_forward_return_NON_EXECUTABLE"].mean(),
                       "output_label": OUTPUT_LABEL})
    pooled = pd.DataFrame(pooled)
    pooled["global_bh_q_all_60_pooled_tests"] = bh_adjust(pooled.hac_p_value)
    pooled["meets_prespecified_predictive_screen"] = (pooled.analysis == "main") & (pooled.positive_fold_count == 3) & pooled.bootstrap_ci_low.gt(0) & pooled.global_bh_q_all_60_pooled_tests.lt(.05) & pooled.ic_session_coverage.gt(.50)
    pooled.to_csv(output / "pooled_predictive_summary.csv", index=False)
    # Comparisons are paired daily IC differences, never portfolio returns.
    pairs = [("H1_residual_3", "C_raw_reversal_3"), ("H1_residual_5", "C_raw_reversal_5"),
             ("H3_vol_mom_126", "C_momentum_126"), ("H3_vol_mom_12_1", "C_momentum_12_1")]
    comparisons = []
    for signal, control in pairs:
        for horizon in protocol["forward_horizons"]:
            left = pd.concat(all_daily[("main", signal, horizon)]).ic
            right = pd.concat(all_daily[("main", control, horizon)]).ic
            difference = left - right
            lo, hi = block_mean_ci(difference, repetitions=protocol["bootstrap_repetitions"], seed=protocol["seed"])
            comparisons.append({"signal": signal, "control": control, "horizon": horizon,
                                **hac_mean(difference), "bootstrap_ci_low": lo, "bootstrap_ci_high": hi,
                                "comparison": "paired_daily_IC_difference_NON_EXECUTABLE"})
    comparisons = pd.DataFrame(comparisons)
    comparisons["bh_q_eight_paired_tests"] = bh_adjust(comparisons.hac_p_value)
    comparisons.to_csv(output / "paired_signal_control_IC_comparisons.csv", index=False)
    monthly = daily_table.reset_index().groupby(["analysis", "signal", "horizon", pd.Grouper(key="session", freq="ME")]).ic.agg(["mean", "std", "count"])
    monthly.to_csv(output / "monthly_ic_consistency.csv")
    registry["status"] = "COMPLETED"
    registry["completed_trial_count"] = len(trials)
    registry["pooled_summary_count"] = len(pooled)
    registry["paired_comparison_count"] = len(comparisons)
    registry["rejected_or_weak_hypotheses_preserved"] = True
    registry_path.write_text(json.dumps(registry, indent=2) + "\n")
    (root / "A3_4_STAGE1_TRIAL_REGISTRY.json").write_text(json.dumps(registry, indent=2) + "\n")
    preserved = verify_preservation(root, output)
    receipt = {"schema_version": "stage1-completion-v1", "completed_at_utc": datetime.now(timezone.utc).isoformat(),
               "version": VERSION, "protocol_sha256": registry["protocol_sha256"], "label": OUTPUT_LABEL,
               "research_dates": [protocol["research_start"], protocol["research_end"]], "trials": len(trials),
               "protected_files_unchanged": preserved, "historical_execution": "BLOCKED",
               "new_hmm_fits": 0, "output_sha256": {p.name: digest(p) for p in output.iterdir() if p.is_file()}}
    (output / "completion_receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return {"status": "COMPLETED_PREDICTIVE_ONLY", "trials": len(trials), "screen_passes": int(pooled.meets_prespecified_predictive_screen.sum()), "output": str(output)}
