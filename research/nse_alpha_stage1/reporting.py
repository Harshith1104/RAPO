"""Read saved predictive observations only; no signal/evaluation calls."""
import hashlib
import json
from pathlib import Path

import pandas as pd


def saved_data_audits(root="."):
    root = Path(root).resolve()
    source = root / "outputs/nse_a3_4_stage1/v1"
    receipt = json.loads((source / "completion_receipt.json").read_text())
    for name, checksum in receipt["output_sha256"].items():
        if hashlib.sha256((source / name).read_bytes()).hexdigest() != checksum:
            raise ValueError(f"saved research checksum mismatch: {name}")
    output = root / "outputs/nse_a3_4_stage1/reporting/v1"
    output.mkdir(parents=True, exist_ok=True)
    folds = pd.read_csv(source / "chronological_fold_statistics.csv")
    main = folds[folds.analysis == "main"]
    coverage_columns = [c for c in main if any(term in c for term in ["coverage", "paired_names", "evaluated_ic_days", "eligible_session"])]
    main[["signal", "horizon", "fold", *coverage_columns]].to_csv(output / "coverage_diagnostics.csv", index=False)
    consistency_columns = ["rank_stability_lag1", "mean_stock_signal_autocorrelation_lag1", "top10_membership_churn_proxy_NOT_EXECUTED", "rank_exposure_to_market_beta", "rank_exposure_to_trailing_volatility"]
    main.groupby(["signal", "horizon"])[consistency_columns].mean().to_csv(output / "signal_stability_and_exposures.csv")
    daily = pd.read_parquet(source / "daily_predictive_diagnostics_NON_EXECUTABLE.parquet")
    missingness = []
    for (name, horizon), values in daily[daily.analysis == "main"].groupby(["signal", "horizon"]):
        complete = values[values.paired_names == 40]
        missingness.append({"signal": name, "horizon": int(horizon), "all_valid_ic_days": int(values.ic.notna().sum()),
                            "complete_40_stock_ic_days": int(complete.ic.notna().sum()), "all_valid_mean_ic": values.ic.mean(),
                            "complete_40_stock_mean_ic": complete.ic.mean(),
                            "interpretation": "DESCRIPTIVE_MISSING_COVERAGE_AUDIT_NOT_USED_FOR_SELECTION",
                            "note": "activity-subset signal intentionally has fewer than 40 names" if name.startswith("H2") else ""})
    pd.DataFrame(missingness).to_csv(output / "missing_observation_sensitivity_DESCRIPTIVE.csv", index=False)
    signals = pd.read_parquet(source / "signal_observations_NON_EXECUTABLE.parquet")
    paired = []
    for left, right in [("H1_residual_3", "C_raw_reversal_3"), ("H1_residual_5", "C_raw_reversal_5"),
                        ("H3_vol_mom_126", "C_momentum_126"), ("H3_vol_mom_12_1", "C_momentum_12_1")]:
        a, b = signals.loc[left].loc["2021":], signals.loc[right].loc["2021":]
        mismatch = int((a.notna() != b.notna()).to_numpy().sum())
        if mismatch:
            raise ValueError("paired predictive comparisons have unmatched signal coverage")
        paired.append({"signal": left, "control": right, "coverage_mismatch_stockdays": mismatch})
    pd.DataFrame(paired).to_csv(output / "paired_coverage_verification.csv", index=False)
    record = {"schema_version": "stage1-report-query-registry-v1", "source": str(source),
              "new_strategy_trials": 0, "new_signal_evaluations": 0, "descriptive_missingness_queries": len(missingness),
              "post_evaluation_presentation_audits": True, "affects_frozen_screen": False,
              "queries": [{"id": f"missingness:{x['signal']}:h{x['horizon']}", "type": x["interpretation"]} for x in missingness]}
    (output / "report_query_registry.json").write_text(json.dumps(record, indent=2) + "\n")
    return record


if __name__ == "__main__":
    result = saved_data_audits()
    print(json.dumps({k: v for k, v in result.items() if k != "queries"}, indent=2))
