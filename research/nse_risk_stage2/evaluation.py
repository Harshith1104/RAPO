import json
from datetime import datetime, timezone
import platform
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

from research.nse_alpha_repair.filtering import SessionClock, refilter_refit
from .core import digest, verify_inventory, evaluation_mask, baseline_forecasts
from .experiment import checked_test, save_json
from .hmm import FitFailure, fit_forecast, mixture_forecasts
from .metrics import primary_loss, scores, reliability, paired_inference, comparison_family, bh_adjust, deviance


def replay_determinism(x, diagnostics, predictions):
    """Rebuild only from exported parameters; no second optimizer invocation."""
    clock = SessionClock(x.index, "qualified_NSE_calendar_plus_documented_special_sessions")
    checked = 0
    for d in diagnostics:
        if d["status"] != "CONVERGED":
            continue
        states, year = d["states"], d["fold"]
        model = SimpleNamespace(startprob_=np.array(d["startprob"]), transmat_=np.array(d["transition"]), means_=np.array(d["state_means_standardized"]), covars_=np.array(d["state_covariances_standardized"]))
        scaler = StandardScaler()
        scaler.mean_, scaler.scale_ = np.array(d["scaler_mean"]), np.array(d["scaler_scale"])
        training = x.loc[x.index <= pd.Timestamp(f"{year-1}-12-31")]
        evaluation = x.loc[x.index.year == year]
        filtered, _ = refilter_refit(model, scaler, training, evaluation, clock, model_version="saved-parameter-replay")
        q = filtered[[f"forecast_{s}" for s in range(states)]].to_numpy()
        moments = {name: np.array(v["state_estimates"]) for name,v in d["moments"].items()}
        f = mixture_forecasts(q, moments)
        original = predictions[(predictions.model == f"H{states-1}") & (predictions.fold == year)]
        for name, value in f.items():
            np.testing.assert_allclose(value, original[name], rtol=1e-12, atol=1e-14)
        checked += 1
    return checked


def finalize_saved(root="."):
    """Explicit report-only recovery; never invokes fit or changes trial results."""
    from pathlib import Path
    from .experiment import prepare
    from .reporting import reports
    root = Path(root).resolve()
    out, cfg, frozen = prepare(root)
    if (out / "completion_receipt.json").exists():
        return {"status":"ALREADY_COMPLETE_NO_CHANGES"}
    registry = json.loads((out / "trial_registry.json").read_text())
    if registry["status"] != "COMPLETED" or registry["historical_HMM_fit_attempts"] != 6:
        raise RuntimeError("saved trials are incomplete; cannot finalize")
    critical = ["chronological_predictions.parquet","targets.parquet","hmm_parameters_and_diagnostics.json","baseline_predictions.parquet","paired_comparisons.csv","chronological_fold_metrics.csv","trial_registry.json"]
    before = {p:digest(out/p) for p in critical}
    checked_test(root,out,"all_python_tests",[sys.executable,"-m","pytest","-q"])
    validation = json.loads((out/"validation_receipt.json").read_text())
    prior = out/"validation_receipt_before_report_fix.json"
    if not prior.exists():
        prior.write_text((out/"validation_receipt.json").read_text())
    validation["code_sha256"] = {str(p.relative_to(root)):digest(p) for p in (root/"research/nse_risk_stage2").rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    validation["runner_sha256"] = digest(root/"run_nse_stage2.py")
    validation["report_only_recovery"] = "Pandas 3 read-only boolean view fix; saved forecasts, fits, losses, thresholds and trials unchanged. Full Python suite rerun."
    save_json(out/"validation_receipt.json",validation)
    reports(root,out,cfg,registry,validation)
    after={p:digest(out/p) for p in critical}
    if before != after:
        raise RuntimeError("report finalization modified frozen forecast results")
    save_json(out/"report_finalization_receipt.json",{"mode":"REPORT_ONLY_NO_FITS","critical_saved_result_hashes_before_and_after_identical":before,"reason":validation["report_only_recovery"]})
    save_json(out/"completion_receipt.json",{"completed_at_utc":datetime.now(timezone.utc).isoformat(),"protocol_sha256":frozen["protocol_sha256"],"gate_E":validation["gate_E"],"protected_files_unchanged":verify_inventory(root,frozen["protected_hashes"]),"output_sha256":{p.name:digest(p) for p in out.iterdir() if p.is_file()},"report_sha256":{p.name:digest(p) for p in root.glob("A3_4_STAGE2_*")}})
    return {"status":"FINALIZED_SAVED_TRIALS_NO_REFITS","gate_E":validation["gate_E"],"output":str(out)}


def refresh_reports(root="."):
    """Presentation-only refresh from verified completed results."""
    from pathlib import Path
    from .experiment import prepare
    from .reporting import reports
    root=Path(root).resolve()
    out,cfg,frozen=prepare(root)
    completion=json.loads((out/"completion_receipt.json").read_text())
    for name,sha in completion["output_sha256"].items():
        if digest(out/name)!=sha:
            raise RuntimeError(f"saved artifact modified: {name}")
    registry=json.loads((out/"trial_registry.json").read_text())
    if registry["status"]!="COMPLETED":
        raise RuntimeError("incomplete trial results")
    validation=json.loads((out/"validation_receipt.json").read_text())
    checked_test(root,out,"all_python_tests",[sys.executable,"-m","pytest","-q"])
    validation["code_sha256"]={str(p.relative_to(root)):digest(p) for p in (root/"research/nse_risk_stage2").rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    validation["runner_sha256"]=digest(root/"run_nse_stage2.py")
    save_json(out/"validation_receipt.json",validation)
    reports(root,out,cfg,registry,validation)
    critical=json.loads((out/"report_finalization_receipt.json").read_text())["critical_saved_result_hashes_before_and_after_identical"]
    for name,sha in critical.items():
        if digest(out/name)!=sha:
            raise RuntimeError("report refresh modified a research result")
    save_json(out/"report_refresh_receipt.json",{"mode":"SAVED_RESULTS_ONLY_NO_FITS","critical_hashes_unchanged":critical,"prior_completion_receipt_sha256":digest(out/"completion_receipt.json"),"protected_files_unchanged":verify_inventory(root,frozen["protected_hashes"])})
    completion.update(output_sha256={p.name:digest(p) for p in out.iterdir() if p.is_file() and p.name!="completion_receipt.json"},report_sha256={p.name:digest(p) for p in root.glob("A3_4_STAGE2_*")})
    save_json(out/"completion_receipt.json",completion)
    return {"status":"REPORTS_REFRESHED_NO_FITS","gate_E":validation["gate_E"]}


def complete(root, out, cfg, frozen):
    gate = json.loads((out / "baseline_gate.json").read_text())
    if gate["gate_B"] != "PASS" or gate["baselines_sha256"] != digest(out / "baseline_predictions.parquet"):
        raise RuntimeError("baseline gate invalid")
    checked_test(root, out, "hmm_mechanics_tests", [sys.executable, "-m", "pytest", "research/nse_risk_stage2/tests", "-q"])
    data, labels = pd.read_parquet(out / "audited_daily_inputs.parquet"), pd.read_parquet(out / "targets.parquet")
    x, c = pd.read_parquet(out / "hmm_features.parquet"), pd.read_parquet(out / "classifier_features.parquet")
    baseline = pd.read_parquet(out / "baseline_predictions.parquet")
    # Independent repeat of baseline forecasts, after B but before HMM fits.
    for year in cfg["evaluation_years"]:
        repeated, _ = baseline_forecasts(data, labels, c, year, cfg)
        for name, f in repeated.items():
            old = baseline[(baseline.fold == year) & (baseline.model == name)]
            pd.testing.assert_frame_equal(old[f.columns], f.loc[f.index.year == year])
    registry_path = out / "trial_registry.json"
    if registry_path.exists():
        raise RuntimeError("trial registry already exists; partial run requires explicit audit, not silent rerun")
    comparisons = comparison_family(cfg["models"])
    registry = {"schema_version": "stage2-trials-v1", "status": "RUNNING", "protocol_sha256": frozen["protocol_sha256"], "baseline_gate_completed_at": gate["at_utc"], "H3": "NOT_SCHEDULED", "GARCH": "NOT_SCHEDULED", "optimizer_restarts_per_model_fold": 1, "planned_historical_HMM_fits": 6, "historical_HMM_fit_attempts": 0, "planned_paired_tests": [dict(zip(("hmm", "baseline", "target"), p)) for p in comparisons], "model_fold_trials": [], "target_fold_evaluations": [], "selection_or_posthoc_variants": "NONE"}
    for year in cfg["evaluation_years"]:
        for model in cfg["models"][:5]:
            registry["model_fold_trials"].append({"trial_id": f"{model}:{year}", "model": model, "fold": year, "status": "BASELINE_GATE_COMPLETED"})
    save_json(registry_path, registry)
    pieces, posterior_pieces, diagnostics = [baseline], [], []
    for year in cfg["evaluation_years"]:
        for name, states in cfg["hmm_states"].items():
            registry["historical_HMM_fit_attempts"] += 1
            save_json(registry_path, registry)
            try:
                forecasts, posterior, diagnostic = fit_forecast(x, labels, year, states, cfg)
                posterior_pieces.append(posterior.assign(model=name, fold=year))
            except (FitFailure, ValueError, FloatingPointError, np.linalg.LinAlgError) as error:
                forecasts = baseline[(baseline.fold == year) & (baseline.model == "historical")][["variance_1", "variance_5", "event_1", "event_5"]].copy()
                forecasts["fallback"] = True
                diagnostic = {"fold": year, "states": states, "status": "FAILED_HISTORICAL_FALLBACK", "error": repr(error)}
            diagnostics.append(diagnostic)
            pieces.append(forecasts.assign(model=name, fold=year))
            registry["model_fold_trials"].append({"trial_id": f"{name}:{year}", "model": name, "fold": year, "status": diagnostic["status"], "training_end": f"{year-1}-12-31"})
            save_json(registry_path, registry)
            save_json(out / "hmm_parameters_and_diagnostics.json", diagnostics)
    prediction = pd.concat(pieces).sort_index(kind="stable")
    prediction["information_through"] = prediction.index
    prediction["forecast_session"] = labels.forecast_session.reindex(prediction.index).to_numpy()
    prediction["timestamp_status"] = "RETROSPECTIVE_DAILY_CLOSE_INFORMATION_SET_NOT_LIVE_RECEIPT"
    prediction.to_parquet(out / "chronological_predictions.parquet")
    prediction.reset_index().to_csv(out / "chronological_predictions.csv", index=False)
    if posterior_pieces:
        pd.concat(posterior_pieces).to_parquet(out / "filtered_and_next_session_probabilities.parquet")
    replayed = replay_determinism(x, diagnostics, prediction)
    table, calibration, partition_rows, loss_panels, matched = [], [], [], {}, []
    economic = []
    for target in ("variance_1", "variance_5", "event_1", "event_5"):
        h, event = int(target[-1]), target.startswith("event")
        model_names = [m for m in cfg["models"] if event or m != "event_logistic"]
        all_panels = []
        for year in cfg["evaluation_years"]:
            part = prediction[prediction.fold == year].reset_index().pivot(index="session", columns="model", values=target)
            eligible = evaluation_mask(part.index, labels.reindex(part.index), year, h) & labels.loc[part.index, target].notna() & part[model_names].notna().all(axis=1)
            if not (part.loc[eligible].index < labels.loc[part.index[eligible], f"end_{h}"]).all():
                raise RuntimeError("forecast/target temporal order violated")
            dates = part.index[eligible]
            observed = labels.loc[dates, target]
            matched.append({"fold": year, "target": target, "common_n": len(dates), "native_n_by_model": {m:int(part[m].notna().sum()) for m in model_names}, "last_label_end": str(labels.loc[dates, f"end_{h}"].max())})
            train_roll = x.loc[x.index < pd.Timestamp(f"{year}-01-01"), "log_rolling21_variance"]
            stress_threshold = train_roll.quantile(.75)
            for model in model_names:
                f = part.loc[dates, model]
                result = scores(observed, f, event, labels.loc[dates, "return_1"], h)
                table.append({"fold":year, "target":target, "model":model, **result})
                registry["target_fold_evaluations"].append({"trial_id":f"{model}:{target}:{year}", "model":model, "target":target, "fold":year, "n":len(dates), "status":"COMPLETED"})
                if event:
                    calibration.extend([{**r, "model":model, "target":target, "fold":year} for r in reliability(observed, f)])
                losses = pd.Series(primary_loss(observed, f, event), index=dates)
                groups = {"calm":x.loc[dates, "log_rolling21_variance"] <= stress_threshold, "stress":x.loc[dates, "log_rolling21_variance"] > stress_threshold, "first21_after_refit":dates.isin(part.index[:21]), "later_after_refit":~dates.isin(part.index[:21])}
                if model.startswith("H"):
                    own = prediction[(prediction.model == model) & (prediction.fold == year)].reindex(dates)
                    if "entropy" in own and own.entropy.notna().any():
                        groups.update(entropy_high=own.entropy.ge(.75), entropy_low=own.entropy.lt(.75))
                        economic.append({"model":model, "fold":year, "target":target, "high_risk_probability_future_target_correlation_DESCRIPTIVE":own.high_risk_probability.corr(observed), "forecast_current_rolling_variance_correlation": f.corr(np.exp(x.loc[dates,"log_rolling21_variance"])), "forecast_future_target_correlation":f.corr(observed), "mean_entropy":own.entropy.mean(), "high_risk_mean_target": observed[own.high_risk_probability.ge(.5)].mean(), "low_risk_mean_target": observed[own.high_risk_probability.lt(.5)].mean()})
                for name, mask in groups.items():
                    partition_rows.append({"model":model,"fold":year,"target":target,"partition":name,"n":int(np.sum(mask)),"primary_loss":losses[mask].mean(),"target_mean":observed[mask].mean(),"stress_logvar_threshold_training_only":stress_threshold})
            losses = pd.DataFrame({m:primary_loss(observed, part.loc[dates,m], event) for m in model_names}, index=dates)
            all_panels.append(losses.reindex(part.index))
        loss_panels[target] = pd.concat(all_panels)
    metrics = pd.DataFrame(table)
    metrics.to_csv(out / "chronological_fold_metrics.csv", index=False)
    pd.DataFrame(calibration).to_csv(out / "reliability_bins.csv", index=False)
    pd.DataFrame(partition_rows).to_csv(out / "calm_stress_entropy_refit_diagnostics.csv", index=False)
    pd.DataFrame(economic).to_csv(out / "economic_diagnostics_DESCRIPTIVE.csv", index=False)
    save_json(out / "matched_forecast_eligibility.json", matched)
    pooled, paired = [], []
    for target, panel in loss_panels.items():
        h, event = int(target[-1]), target.startswith("event")
        panel.to_parquet(out / f"paired_primary_losses_{target}.parquet")
        for model in panel:
            dates = panel[model].dropna().index
            f = prediction[prediction.model == model].reindex(dates)[target]
            pooled.append({"model":model, "target":target, **scores(labels.loc[dates,target], f, event, labels.loc[dates,"return_1"], h)})
    pooled = pd.DataFrame(pooled)
    pooled.to_csv(out / "pooled_metrics.csv", index=False)
    for hmm, base, target in comparisons:
        panel = loss_panels[target]
        delta = panel[hmm] - panel[base]
        stats = paired_inference(delta, cfg)
        fold_means = delta.groupby(delta.index.year).mean()
        base_score = pooled[(pooled.model == base) & (pooled.target == target)].iloc[0]
        denominator = base_score.primary_loss if target.startswith("event") else base_score.qlike_deviance_positive_targets
        paired.append({"hmm":hmm, "baseline":base, "target":target, **stats, "relative_loss_reduction":-stats["mean_difference_HMM_minus_baseline"]/denominator, "improved_fold_count":int((fold_means < 0).sum()), "fold_mean_differences":json.dumps(fold_means.to_dict())})
    paired = pd.DataFrame(paired)
    paired["bh_q_36_tests"] = bh_adjust(paired.hac_two_sided_p)
    paired["passes_pair"] = paired.block_ci_high.lt(0) & paired.bh_q_36_tests.lt(.05) & paired.relative_loss_reduction.ge(.01) & paired.improved_fold_count.ge(2)
    paired.to_csv(out / "paired_comparisons.csv", index=False)
    target_pass = []
    for (model,target), group in paired.groupby(["hmm","target"]):
        sufficient_events = True
        if target.startswith("event"):
            counts = metrics[(metrics.model == model) & (metrics.target == target)].events
            sufficient_events = bool(counts.sum() >= 20 and counts.min() >= 5)
        healthy = all(d["status"] == "CONVERGED" for d in diagnostics if f"H{d['states']-1}" == model)
        target_pass.append({"model":model,"target":target,"passes_all_baselines":bool(group.passes_pair.all() and sufficient_events and healthy),"sufficient_events":sufficient_events,"all_fits_healthy":healthy})
    passed = pd.DataFrame(target_pass)
    passed.to_csv(out / "gate_E_target_checks.csv", index=False)
    winners = []
    for model, group in passed.groupby("model"):
        good = group[group.passes_all_baselines].target.tolist()
        if any(t.startswith("variance") for t in good) and any(t.startswith("event") for t in good):
            winners.append(model)
    save_json(out / "determinism_checks.json", {"all_baseline_folds_repeated_exactly":True,"fitted_parameter_replays_matched":replayed,"replay_tolerance_relative":1e-12,"note":"No optimizer restart or post-results tuning"})
    registry.update(status="COMPLETED", model_fold_trial_count=len(registry["model_fold_trials"]), target_fold_evaluation_count=len(registry["target_fold_evaluations"]), paired_test_count=len(paired))
    save_json(registry_path, registry)
    save_json(root / "A3_4_STAGE2_TRIAL_REGISTRY.json", registry)
    # Execute complete preservation suite, not historical report generators.
    checked_test(root, out, "all_python_tests", [sys.executable,"-m","pytest","-q"])
    checked_test(root, out, "cpp_release_build", ["cmake","--build","hft_engine/build-release","-j2"])
    checked_test(root, out, "cpp_release_ctest", ["ctest","--test-dir","hft_engine/build-release","--output-on-failure"])
    count = verify_inventory(root, frozen["protected_hashes"])
    import importlib.metadata
    validation = {"gate_A":"PASS_CONDITIONAL_DAILY_VENDOR_RESEARCH", "gate_B":"PASS", "gate_C":"PASS" if replayed == 6 else "MECHANICS_PASS_FIT_FAILURES_RECORDED", "gate_D":"PASS", "gate_E":"PASS" if winners else "FAIL", "gate_E_models":winners, "historical_execution":"BLOCKED_UNVERIFIED_PRICES", "protected_files_unchanged":count,"python":sys.version,"platform":platform.platform(),"dependencies":{name:importlib.metadata.version(name) for name in ("numpy","pandas","scipy","scikit-learn","hmmlearn","pytest","pyarrow","pandas_market_calendars")},"code_sha256":{str(p.relative_to(root)):digest(p) for p in (root/"research/nse_risk_stage2").rglob("*") if p.is_file() and "__pycache__" not in p.parts},"runner_sha256":digest(root/"run_nse_stage2.py"), "input_manifest_sha256":digest(root/"FREE_NSE_DATA_MANIFEST.json")}
    save_json(out / "validation_receipt.json", validation)
    from .reporting import reports
    reports(root, out, cfg, registry, validation)
    save_json(out / "completion_receipt.json", {"completed_at_utc":datetime.now(timezone.utc).isoformat(),"protocol_sha256":frozen["protocol_sha256"],"gate_E":validation["gate_E"],"protected_files_unchanged":verify_inventory(root,frozen["protected_hashes"]),"output_sha256":{p.name:digest(p) for p in out.iterdir() if p.is_file()},"report_sha256":{p.name:digest(p) for p in root.glob("A3_4_STAGE2_*")}})
    return {"status":"COMPLETED_PREDICTIVE_RISK_ONLY","gate_E":validation["gate_E"],"output":str(out)}
