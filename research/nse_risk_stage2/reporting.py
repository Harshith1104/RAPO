import json
import numpy as np
import pandas as pd


def markdown(frame, columns=None):
    d = frame[columns] if columns else frame
    def cell(x):
        if isinstance(x, (float, np.floating)):
            return f"{x:.6g}" if np.isfinite(x) else "undefined"
        return str(x).replace("|", "/")
    return "| " + " | ".join(d.columns) + " |\n| " + " | ".join("---" for _ in d.columns) + " |\n" + "\n".join("| " + " | ".join(cell(x) for x in row) + " |" for row in d.itertuples(index=False, name=None))


def eligible_prediction_mask(prediction, labels, cfg, target):
    from .core import evaluation_mask
    valid = labels.loc[prediction.index, target].notna().to_numpy()
    fold = np.array([evaluation_mask(prediction.index, labels.reindex(prediction.index), year, int(target[-1])) for year in cfg["evaluation_years"]]).any(axis=0)
    # Pandas 3 can return read-only arrays. Never mutate a shared boolean view.
    return valid & fold


def calibration_outputs(out, predictions, labels, cfg):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from .metrics import reliability, paired_inference
    from .core import evaluation_mask
    rows, curves = [], []
    fig, axes = plt.subplots(1, 2, figsize=(12, 5))
    for axis, target in zip(axes, ("event_1", "event_5")):
        h = int(target[-1])
        axis.plot([0,1],[0,1],"k--",linewidth=1,label="perfect calibration")
        for model in cfg["models"]:
            p = predictions[predictions.model == model]
            mask = eligible_prediction_mask(p, labels, cfg, target)
            p = p.loc[mask]
            y = labels.loc[p.index,target]
            bins = reliability(y,p[target])
            for b in bins:
                curves.append({"target":target,"model":model,**b})
            axis.plot([b["forecast_probability"] for b in bins], [b["event_rate"] for b in bins], marker="o", markersize=3,label=model)
            stats = paired_inference(y,cfg)
            ece = sum(b["n"]*abs(b["forecast_probability"]-b["event_rate"]) for b in bins)/len(y)
            rows.append({"model":model,"target":target,"n":len(y),"events":int(y.sum()),"prevalence":y.mean(),"prevalence_block_ci_low":stats["block_ci_low"],"prevalence_block_ci_high":stats["block_ci_high"],"mean_probability":p[target].mean(),"probability_minus_prevalence":p[target].mean()-y.mean(),"ECE_fixed_10_bins_DESCRIPTIVE":ece})
        axis.set(title=target, xlabel="Mean forecast probability (fixed decile bins)",ylabel="Observed event fraction",xlim=(0,1),ylim=(0,1))
        axis.legend(fontsize=7)
    fig.suptitle("Retrospective OOS daily-index event calibration, 2021–2023")
    fig.tight_layout()
    fig.savefig(out/"event_reliability_curves.png",dpi=160)
    plt.close(fig)
    pd.DataFrame(curves).to_csv(out/"pooled_reliability_bins.csv",index=False)
    summary=pd.DataFrame(rows)
    summary.to_csv(out/"calibration_summary.csv",index=False)
    return summary


def reports(root, out, cfg, registry, validation):
    pooled=pd.read_csv(out/"pooled_metrics.csv")
    folds=pd.read_csv(out/"chronological_fold_metrics.csv")
    pairs=pd.read_csv(out/"paired_comparisons.csv")
    diagnostics=json.loads((out/"hmm_parameters_and_diagnostics.json").read_text())
    audit=pd.DataFrame(json.loads((out/"data_audit.json").read_text()))
    predictions=pd.read_parquet(out/"chronological_predictions.parquet")
    labels=pd.read_parquet(out/"targets.parquet")
    calibration=calibration_outputs(out,predictions,labels,cfg)
    increases=[]
    for model in ("H1", "H2"):
        own=predictions[predictions.model==model]
        for h in (1,5):
            target=f"variance_{h}"
            ok=eligible_prediction_mask(own,labels,cfg,target)
            f=own.loc[ok]
            # Current risk comes only from the causal feature export.
            current=np.exp(pd.read_parquet(out/"hmm_features.parquet").loc[f.index,"log_rolling21_variance"])
            future=labels.loc[f.index,target]
            valid=current.notna() & f.high_risk_probability.notna()
            current,future,f=current[valid],future[valid],f.loc[valid]
            high=f.high_risk_probability.ge(.5)
            delta=future-current
            increases.append({"model":model,"target":target,"n":len(f),"forecast_current_variance_correlation":f[target].corr(current),"forecast_future_variance_correlation":f[target].corr(future),"risk_probability_future_variance_INCREASE_correlation":f.high_risk_probability.corr(delta),"high_risk_n":int(high.sum()),"high_risk_fraction_future_variance_increases":delta[high].gt(0).mean(),"low_risk_n":int((~high).sum()),"low_risk_fraction_future_variance_increases":delta[~high].gt(0).mean(),"high_risk_mean_future_minus_current_variance":delta[high].mean(),"low_risk_mean_future_minus_current_variance":delta[~high].mean()})
    increases=pd.DataFrame(increases)
    increases.to_csv(out/"future_variance_increase_diagnostics_DESCRIPTIVE.csv",index=False)
    prefix="Stage 2 / stage2-risk-v1. Predictive research only; no trades, investment P&L, portfolio, or alpha claim.\n\n"
    def write(name,title,body):
        (root/f"A3_4_STAGE2_{name}.md").write_text(f"# {title}\n\n"+prefix+body+"\n")
    units="Variance forecasts are squared decimal daily returns. Five-session variance is the mean of five squared returns; its annualized volatility proxy is sqrt(252×variance). This is NOT intraday realized variance, and NIFTY is a price index, not a total-return index."
    write("RISK_RESEARCH_PROTOCOL","Frozen risk forecasting protocol",
          "Frozen before target evaluation and all historical HMM fits in `outputs/nse_a3_4_stage2/v1/protocol_frozen.json`; SHA256 `"+registry["protocol_sha256"]+"`.\n\n"
          "Only 2017–2023 is admitted. Expanding training 2017 through the preceding December; fixed annual refits for evaluation 2021, 2022, 2023. These are development folds, not an untouched external holdout. Exposed 2024–2025 is excluded. Seeds, features, thresholds, priors, iterations and comparisons are in the frozen JSON. No model selection on evaluation losses.\n\n"
          "At information close t: variance_1 = r(t+1)^2; variance_5 = mean(r(t+1:t+5)^2); event_1 = r(t+1)<−1%; event_5 = product(1+r(t+1:t+5))−1<−2%. Strict inequalities; require every target return. " +units+"\n\n"
          "Close-t market returns and trailing 21-session variance, plus one-session-lagged VIX, feed HMMs. No smoothed test posteriors. Training labels must finish before refit, evaluation labels before their fold ends. Five-session overlap remains within folds and is addressed with ten-session blocks and HAC(10). No same-year tuning, no alternative thresholds, no GARCH/H3 or optimization restarts.\n\n"
          "Primary variance loss: QLIKE log(f)+y/f (valid for zero targets). Primary event loss: Brier. Gaussian zero-mean daily log score and Bernoulli log score are secondary; five-day Gaussian return-density assumptions are not imposed. MAE/RMSE include annualized five-day volatility units.\n\n"
          "Exactly 36 paired HMM-minus-baseline tests, global BH adjustment of two-sided HAC p-values, year-stratified circular block percentile intervals (1,999 replicates, block 10; never across years). Variance relative improvement uses nonnegative QLIKE deviance on positive targets, event improvement uses Brier. Gate E requires one variance and one downside target for the SAME HMM, each beating EVERY applicable baseline by ≥1%, q<.05, upper 95% block CI<0 and improvement in ≥2/3 folds; ≥20 event observations pooled and ≥5 in each fold, no failed fit/fallback. This is a deliberately stringent development screen, not proof of tradability.\n\n"
          "No report-refresh command refits models; completed runner calls read existing artifacts. Interrupted model runs fail closed at the saved registry. Validation and output hashes are versioned independently of old phases.")
    write("DATA_AUDIT","Daily input and timestamp audit",
          markdown(audit[["symbol","sessions","observations","missing_sessions","valid_daily_returns","adjustment_mismatches","intraday_timestamp_present"]])+"\n\n"
          "Session clock: existing NSE market-calendar implementation plus documented special sessions (2019-10-27, 2020-11-14 within this window). No weekday compression or inserted holiday returns. Missing NIFTY closes invalidate both adjacent returns; missing targets are never zero-filled. Missing VIX is not forward-filled. All admitted observations lie on this clock.\n\n"
          "Vendor adjusted/raw index close ratios reconcile with factor 1; zero adjustment mismatches. Index membership/reconstitution and historical methodology are vendor/exchange limitations, not independently reconstructed constituent baskets. No stock-selection universe or corporate-action alpha is introduced. VIX levels are positive and used as annualized percent, not treated as equity adjusted returns.\n\n"
          "Daily timestamp fields are absent. Forecasts are retrospectively constructed after the nominal close, before future-session labels; this is a causal daily information-set assumption, NOT certified feed/publication latency or proof of live receipt. VIX receives a full canonical session lag to reduce same-day publication ambiguity; unknown historical revisions remain unverified. Gate A admits conditional daily-index risk research only. Strict publication-time or executable-price certification remains BLOCKED.\n\n"
          "Qualified ResearchDataStore reads use as_of=2023-12-31; raw later years are neither labels nor fitting data. Source is the pre-existing pinned academic/noncommercial supplier snapshot; no new download, rights grant or acquisition. `input_provenance.json` records normalized file hashes and catalogue permission metadata; these hashes cover the full source files, but admitted frames stop in 2023. Root manifest and code hashes are in validation receipt. Existing source licence/attribution obligations remain unchanged.")
    baseline=pooled[~pooled.model.isin(["H1","H2"])]
    cols=["model","target","n","primary_loss","mae","rmse"]
    write("BASELINE_FORECASTS","Chronological simple-model forecasts",
          "Gate B passed BEFORE the first historical HMM fit; timestamps and baseline parquet hash are in `baseline_gate.json`. All three baseline folds were regenerated exactly before HMM fitting.\n\n"
          "Historical = expanding mean squared return through t (minimum 252 observations); rolling = trailing 21 calendar sessions with ≥15 observations; EWMA λ=.94 with missing returns skipped, no fabricated zero-return update. Early training warm-up uses the preceding-year training mean; evaluation starts well after warm-up. Updating observed history during evaluation is permitted; fitted calibration parameters stay fixed. Five-day variance forecasts use the same daily variance persistence approximation.\n\n"
          "VIX predictor = training NNLS intercept+slope on (lagged VIX/100)^2/252, independently calibrated to each variance horizon. Missing VIX falls back to historical variance. Non-historical baseline event probabilities use an unweighted regularized logistic mapping of log variance; historical uses training event frequency with Beta(1,1) smoothing. Separate event_logistic uses trailing variance, lagged VIX, trailing five-return sum and 63-session drawdown. Training-only medians and scaling, C=1, no class balancing (which would distort probabilities). Baseline parameters and latest completed calibration labels are exported.\n\n"+units+"\n\n"+markdown(baseline,cols)+"\n\nEvent classifier intentionally has no variance forecast; all variance models share matched dates, and all event models share matched dates. GARCH omitted to keep a bounded preregistered challenge.")
    hm=pooled[pooled.model.isin(["H1","H2"])]
    fit_table=pd.DataFrame([{"model":f"H{d['states']-1}","fold":d["fold"],"status":d["status"],"iterations":d.get("iterations",0),"training_sessions":d.get("training_sessions",0),"fitted_observations":d.get("fitted_observations",0),"training_missing_rows":d.get("training_missing_feature_rows",0)} for d in diagnostics])
    write("HMM_FORECASTS","Corrected Gaussian HMM risk forecasts",
          "H1=2 states, H2=3 states; diagonal Gaussian emissions, one fixed seed, at most 200 EM iterations, tolerance .01. No restart selection. Labels sorted by TRAINING mean log trailing variance; refits never inherit an old label/posterior. Repaired A3.4.1 filtering is reused unchanged.\n\n"
          "EM fits complete contiguous training runs using hmmlearn lengths; incomplete emissions break sequences rather than create false transitions across gaps. This independent-segment likelihood sacrifices information: it is NOT exact missing-data EM. At inference/refiltering all canonical sessions are retained: Gaussian marginal likelihood for partial observations, transition-only for fully missing rows. Scaling is learned only on fitted training observations.\n\n"
          "Each new fit re-filters its full training calendar under new parameters, initializes evaluation from that terminal posterior, consumes each test session once, then computes q(t+1)=p(t)T. State-conditional risk moments are soft training filtered-state-weighted completed outcomes, anchored at the FIRST future session; five-session outcomes must finish in training. Shrinkage adds 30 training-unconditional pseudo-observations per state. Prediction is q times state moments. Training future outcomes are allowed only as historical labels, never as evaluation information. These are empirical soft-state risk mixtures, not exact HMM-implied multi-day path probabilities.\n\n"
          +markdown(fit_table)+"\n\n"+markdown(hm,cols)+"\n\nConvergence uses finite likelihood, iterations below limit and no terminal likelihood drop >.001. Failure falls back visibly to historical forecasts on the same dates and disqualifies promotion. Full transition matrices, covariance, state duration, entropy, scaler, terminal posterior and refit diagnostics are exported; no H3 was tuned after results.\n\n"
          "`economic_diagnostics_DESCRIPTIVE.csv` compares current-volatility correlation, future target correlation and outcomes at high/low risk probability. `calm_stress_entropy_refit_diagnostics.csv` reports losses in training-defined calm/stress partitions, high/low entropy (.75 fixed), and first 21 sessions after annual refits versus later. These are descriptive small-sample checks, not additional hypothesis wins or causal proof.")
    hmm_report=root/"A3_4_STAGE2_HMM_FORECASTS.md"
    hmm_report.write_text(hmm_report.read_text()+"\nCurrent volatility versus genuinely future changes (pooled, descriptive; a negative increase correlation means high-risk states do not simply predict further volatility increases):\n\n"+markdown(increases,["model","target","forecast_current_variance_correlation","forecast_future_variance_correlation","risk_probability_future_variance_INCREASE_correlation","high_risk_n","high_risk_fraction_future_variance_increases","low_risk_fraction_future_variance_increases"])+"\n")
    eventcols=["model","target","n","events","prevalence","predicted_events","true_positive","false_positive","false_negative","precision","recall","log_score"]
    write("CALIBRATION_REPORT","Downside calibration and imbalance",
          markdown(pooled[pooled.target.str.startswith("event")],eventcols)+"\n\n"
          "Decision threshold .5 was fixed; undefined precision means zero predicted positives, not successful detection. Counts/prevalence must accompany accuracy claims. Five-session event counts overlap and are not independent crises.\n\n"+markdown(calibration,["model","target","mean_probability","prevalence","prevalence_block_ci_low","prevalence_block_ci_high","ECE_fixed_10_bins_DESCRIPTIVE"])+"\n\n"
          "![Fixed-bin reliability curves](outputs/nse_a3_4_stage2/v1/event_reliability_curves.png)\n\n"
          "Fixed decile reliability curves aggregate only matched OOS origins. Empty bins are omitted; bin n/events are in pooled and fold CSVs. Wilson bin intervals are explicitly DESCRIPTIVE IID and unsuitable as dependence-robust significance claims; pooled prevalence intervals instead use session blocks. ECE is bin-dependent descriptive diagnostics, not a selection metric. Inspect entropy/refit/stress partitions alongside Brier; apparent low-entropy confidence is not evidence of calibrated probabilities. No post-test recalibration is applied.")
    write("STATISTICAL_TESTS","Paired risk forecast inference",
          "Negative difference favors HMM. Full paired rows, fold differences, absolute/relative reductions, paired sample counts and all adjusted p-values are retained, including failed hypotheses.\n\n"+markdown(pairs,["hmm","baseline","target","mean_difference_HMM_minus_baseline","relative_loss_reduction","block_ci_low","block_ci_high","bh_q_36_tests","improved_fold_count","passes_pair"])+"\n\n"
          "Intervals: year-stratified circular ten-session blocks, preserving missing-date eligibility; 1,999 fixed-seed replicates. HAC(10) paired-loss standard errors provide two-sided p-values, BH-adjusted jointly across exactly 36 tests. Fold/year boundaries are not bridged. Block length is not tuned; only three development years, rare events and 2020's absence from evaluation limit power and stress generalization. The bootstrap and HAC approximations need not agree in small samples; gate requires both.\n\n"
          "QLIKE constants can be negative, so relative variance improvements use baseline nonnegative QLIKE deviance on strictly positive targets, whereas absolute differences use zero-target-safe primary QLIKE on all matched targets. Paired sample membership and native prediction coverage are in matched_forecast_eligibility.json. No cherry-picked threshold, fold, seed, or metric is promoted.")
    latest_python_log=max(out.glob("all_python_tests*.log"),key=lambda p:p.stat().st_mtime_ns)
    pylog=latest_python_log.read_text().strip().splitlines()
    cpplog=(out/"cpp_release_ctest.log").read_text().strip().splitlines()
    write("VALIDATION_REPORT","Executed validation and preservation",
          f"Protected existing files unchanged: {validation['protected_files_unchanged']}. All archived negative findings, Stage 1 results, repair code, original Python/HMM/MVO, Phase 5/6 and C++ source remain hash-identical. New implementation is isolated in research/nse_risk_stage2. No Git metadata exists in this workspace.\n\n"
          "Commands actually executed (logs and exit codes saved under outputs/nse_a3_4_stage2/v1):\n\n"
          "- Stage 2 baseline-only pytest before fitting: 17 passed after correcting exact −1% threshold arithmetic; initial failing log retained.\n"
          "- Stage 2 mechanics pytest before fitting; then complete `.venv/bin/python -m pytest -q`.\n"
          "- `cmake --build hft_engine/build-release -j2`.\n"
          "- `ctest --test-dir hft_engine/build-release --output-on-failure`.\n\n"
          "Python final log:\n\n```text\n"+"\n".join(pylog[-7:])+"\n```\n\nC++ final log:\n\n```text\n"+"\n".join(cpplog[-9:])+"\n```\n\n"
          "Adversarial checks cover causal timestamps and future mutation, fixed strict thresholds, compounded five-day events, missing labels/features, purged fold ends, nonnegative units/probabilities, partial/missing marginal filtering, training-run gaps, new-model refilter/no duplicate consumption, state permutation, convergence/numerical failures, training-only moments, proper losses, calibration/count arithmetic, family integrity, deterministic block sampling, unchanged archive hashes. Existing repair filtering regressions remain active. All baseline folds match a repeat exactly; all successful fitted models replay exported parameters to 1e-12 relative tolerance without refitting. Optimizer reproducibility across different libraries/hardware is not certified.\n\n"
          "One synthetic partial-emission fixture initially accidentally supplied both features; corrected fixture now actually omits a coordinate. Initial report generation also hit a pandas 3 read-only boolean view: fixed without changing forecasts or fitting again, added a regression test, then reran the full suite (latest log: "+latest_python_log.name+"). Saved-result hashes before/after finalization match. No test was removed or relaxed. Dependencies, code/input hashes and machine metadata are in validation_receipt.json; completion receipt hashes outputs/reports. No ASan/UBSan rebuild is claimed in this Python-only phase. No execution simulation or historical C++ behavior change occurred.")
    passing=pd.read_csv(out/"gate_E_target_checks.csv")
    write("GATE_DECISION","Stage 2 research gate decision",
          markdown(pd.DataFrame([{"gate":k,"result":validation[f"gate_{k}"]} for k in "ABCDE"]))+"\n\n"+markdown(passing)+"\n\n"
          +( "Incremental predictive screen passed for "+", ".join(validation["gate_E_models"])+". A later separately versioned risk-overlay study may be proposed; this stage does not implement it.\n\n" if validation["gate_E"]=="PASS" else "No HMM meets the prespecified incremental-value gate across both variance and downside tasks. Do not promote HMM into portfolio risk allocation. Individual favorable metrics, if present, do not override this outcome.\n\n")
          +f"Recorded {registry['model_fold_trial_count']} model/fold trials, {registry['target_fold_evaluation_count']} target/fold evaluations, six historical HMM fit attempts and 36 paired comparisons; all retained. Existing negative portfolio and Stage 1 alpha findings remain unchanged.\n\n"
          "Gate A is conditional on daily vendor data and nominal close availability, not certified point-in-time revisions/publication timing. Unverified executable quotes remain blocked regardless of the statistical result. No fresh final holdout exists here, no acquisition occurred, and no strategies, overlays, stock models or website were built. Stop after Stage 2.")
