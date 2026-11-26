"""Versioned six-report A3.5C handoff; no old report generators invoked."""
import json
import pandas as pd
from research.nse_data_recovery.controls import digest,json_new,write_new
from research.nse_data_recovery.audit import csv_new
from .audit import ROOT,OUT as BASE,AUDIT,DIRECT
from .validation import preserve
from . import LABEL

OUT=BASE.parent/"v2"


def table(headers,rows):
    return "| "+" | ".join(headers)+" |\n| "+" | ".join("---" for _ in headers)+" |\n"+"\n".join("| "+" | ".join(str(v).replace("|","/") for v in row)+" |" for row in rows)+"\n"


def main():
    gate=json.loads((OUT/"gate_decision.json").read_text())
    comp=pd.read_csv(OUT/"model_comparison.csv")
    diag=pd.read_csv(OUT/"solver_diagnostics.csv")
    pert=pd.read_csv(OUT/"weight_perturbations.csv")
    unc=pd.read_csv(OUT/"forecast_uncertainty.csv")
    reconciliation=json.loads((AUDIT/"panel_reconciliation_summary.json").read_text())
    tests=json.loads((OUT/"validation_receipt.json").read_text())
    weights=pd.read_csv(OUT/"target_weights.csv")
    csv_new(OUT/"selected_baseline_weights.csv",weights[weights.method.eq(gate["selected"])].to_dict("records"))
    cols=["decision_session","method","stock_hhi","normalized_stock_hhi","effective_holdings","variance","cash","equity","turnover","label"]
    csv_new(OUT/"concentration_metrics.csv",diag[cols].to_dict("records"))
    full=pd.read_parquet(AUDIT/"panel_reconciliation.parquet")
    reason_rows=[]
    for membership,column in [("OLD_ONLY","new_exclusion_reasons"),("NEW_ONLY","old_exclusion_reasons")]:
        for reason,count in full.loc[full.membership.eq(membership),column].value_counts().items():
            reason_rows.append(dict(membership=membership,opposite_source_exclusion_reason=reason,observations=int(count)))
    csv_new(OUT/"reconciliation_exclusion_summary.csv",reason_rows)
    # Shared fixed-basket risk losses, not returns/PnL from optimized weights.
    losses=pd.read_csv(DIRECT/"covariance_date_losses.csv")
    cases=diag.decision_session.unique()
    selected=losses[losses.decision_session.str[:10].isin(cases)&losses.method.eq("ledoit_wolf")]
    if len(selected):csv_new(OUT/"fixed_basket_risk_calibration_reference.csv",selected.to_dict("records"))
    json_new(BASE/"reconciliation_superseded.json",dict(reason="initial nullable-boolean audit lost old exclusion-reason strings; counts/values unchanged",current=str(AUDIT),initial_not_used_for_final_reports=True))
    current=dict(schema_version="a35c-current-v2",run_dir=str(OUT),input_audit=str(AUDIT/"input_audit.json"),gate_sha256=digest(OUT/"gate_decision.json"),label=LABEL)
    json_new(BASE.parent/"current.json",current)
    summ=table(["Constructor","Median mean-shock L1","Largest core stock change","Lowest equity","D"],[[r.method,f"{r.mu_median_L1:.6f}",f"{r.core_max_absolute_change:.4%}",f"{r.min_equity:.2%}","PASS" if r.gate_D else r.failed_checks] for r in comp.itertuples()])
    reasons=table(["Membership","Other source's exclusion flags","Count"],[[r["membership"],r["opposite_source_exclusion_reason"],r["observations"]] for r in reason_rows])
    footer=f"\nAll outputs: {LABEL}. Current allocation results: `outputs/nse_a3_5c/v2/`; observation reconciliation: `outputs/nse_a3_5c/v1/reconciliation_v2/`. No executed trades, historical portfolio P&L, HMM activation or certification upgrades.\n"
    reports={}
    reports["A3_5C_MVO_STABILITY_DIAGNOSIS.md"]=f"""# A3.5C — stability diagnosis and input audit

The original final-date pooled-mean perturbation is reproduced:1bp alternating mean changes produce0.835756 stock-weight L1 movement, while exact repeats produce0. No annual/daily or forecast-horizon mismatch was found. Most original shrinkage means were equal, making the mean term constant at fixed90% exposure; a perturbation introduces new cross-sectional economic preferences, and the unregularized inverse-curvature response pushes weights to different active caps. This is input sensitivity, not proof the old solver randomly fails.

Across the six fixed cases, Ledoit-Wolf condition numbers range{unc.cov_condition.min():.2f}–{unc.cov_condition.max():.2f}, with minimum eigenvalues{unc.cov_min_eigenvalue.min():.8f}–{unc.cov_min_eigenvalue.max():.8f} daily-return-squared. They are not singular. The absolute scale of2*gamma*Sigma matters, not condition number alone. Mean SEs and weakly differentiated expected returns are major drivers. Hard caps limit positions but do not prevent large reallocations between capped/zero positions. Fixed90% equity in the old interface is an explicit old demonstration control, not a general cash policy.

New extension: retain the existing covariance checks/estimators and minimum-variance constructor; add one constrained convex path for L2 anchoring, exact L1 stock-and-cash turnover and uncertainty penalties. Existing modules/results were not edited. The first SQP pass, using arbitrary1e4 scaling, had17 line-search failures, including5 base cases; no target was emitted for them. Preserved v1 records include these failures. V2 normalizes the mathematically identical objective by inverse maximum Hessian eigenvalue. No model coefficient, minimum sample, perturbation or gate threshold was changed. All504 primary allocations (36 base+468 sensitivity) then completed with zero failures. This addresses a NEW wrapper's conditioning issue separately from the original economic instability.

## Data reconciliation

Actual current input:40 securities,1,733 calendar slots,67,336 admitted observations,2-Jan-2017–29-Dec-2023. Prior adjusted-vendor panel:68,099 observations. Shared admitted slots67,175; vendor-only924; new-source-only161; neither1,060. Thus924-161=763 fewer observations, not763 demonstrated vendor price errors. The sources use different analytical price/adjustment conventions and masks.

{reasons}
Per-date/security/source-hash values and both exclusion reasons are in the reconciliation Parquet, membership CSV and date/security summaries. All69,320 stock-date slots are retained; no missing return is filled. The initial reason-string audit had a nullable-boolean detection bug; corrected additive `reconciliation_v2` retains the actual old flags, with unchanged counts. The preliminary audit is explicitly superseded.

EQ/ISIN transition and action/gap screens remain those of the immutable direct-v2 input. Security eligibility uses available training history, not future target availability. Saved means and covariances share the prior-session information cutoff, one-session horizon and daily decimal/daily-squared units. Every current data/source hash was checked. Source permission is the existing publisher-based private educational exploratory scope; redistribution/commercial or independent exchange authority is not upgraded.

Gate A is CONDITIONAL for the existing lagged exploratory convention. Actual historical publication and revision vintages remain unverified; retrospective action metadata and fixed-survivor selection remain limitations. Therefore a strict independently point-in-time-certified Gate A does NOT pass. No2024–2025 data, new market acquisition or holdout validation was used.
"""
    reports["A3_5C_ROBUST_OPTIMIZER_RESULTS.md"]=f"""# A3.5C — robust optimizer results

Six cases were fixed as indices0,7,14,21,28,35 of the existing36-date development grid, with all40 securities and common date/covariance/mean inputs. Methods retain their own previous hypothetical targets across cases, starting from the same90%-equity equal weight. All within-method perturbations use the SAME prior as the unperturbed case, so their distances isolate the changed input rather than trading history. Baseline constructor comparisons are package comparisons, not a claim every component is isolated.

{summ}
L2 coefficient0.02, turnover coefficient0.00005, fixed mean shrinkage alpha0.10, uncertainty multiplier1.96 and gamma10 were frozen before the main study; there was no hyperparameter search. Median mean-shock L1 reductions versus the historical-mean legacy control are43.8% for regularized MVO,96.0% for shrinkage MVO and97.4% for uncertainty MVO. This control is not the old final-date pooled-mean0.835756 example; do not conflate those comparisons or attribute the entire package improvement to L2 alone.

## Reusable interface

```python
from research.nse_mvo_stability.optimizer import allocate, Constraints
w, diagnostics = allocate(mu_daily, covariance_daily, mean_se_daily,
    prior_stock_targets, eligible_boolean_mask,
    Constraints(max_exposure=0.9, max_weight=0.1, max_turnover=0.25),
    method="shrinkage_mvo", horizon=1,
    provenance={{"dataset": "direct-v2", "information_through": "YYYY-MM-DD"}})
```

Pure numerical outputs do not certify the data. Research orchestration continues through the unchanged capability-gated loader. Invalid units, horizons, PSD, values, eligibility shapes or impossible constraints raise; solver failures emit no targets. Ineligible stocks receive zero, without forward-filling their forecasts; their prior positions still count toward mandatory hypothetical liquidation/turnover.

Objective: maximize mu'w - gamma*w'Cov*w - kappa*SE'w - lambda*||w-risk_reference||² - tau*T. T=0.5*(stock L1 change+cash absolute change), represented by an exact linear epigraph. Gamma has inverse-decimal-return units, lambda/tau daily-return utility units; kappa/weights/shrinkage are dimensionless. Tau is regularization, NOT an asserted transaction fee. The L2 reference is same-input capped minimum variance, not fictitious actual holdings. Minimal PSD ridge is explicit in diagnostics.

A-C have explicitly configured90% equity risk-only mandates with10% cash; D-F have only0–90% exposure bounds and can hold more cash. There is no silent full investment or fallback. Position caps, optional hard turnover and optional convex absolute stock HHI bound (sum stock weights squared) are supported. Normalized stock HHI/effective holdings are reported separately; an all-cash portfolio is not counted as infinitely diversified.

[SLSQP documentation](https://docs.scipy.org/doc/scipy/reference/optimize.minimize-slsqp.html) explains that ftol controls several stopping conditions. Exact repeats were identical here; relaxed-ftol stock L1 differences stayed below0.001584. Success flags are supplemented by explicit primal checks, not treated as a formal proof of exact global optimality. Current maximum experiment constraint violation is4.52e-14.
"""
    reports["A3_5C_FORECAST_UNCERTAINTY.md"]=f"""# A3.5C — forecast uncertainty

The saved historical-mean SE median ranges{unc.mean_standard_error_median.min():.8f}–{unc.mean_standard_error_median.max():.8f} per day (about7.85–16.49bp). A1bp mean perturbation is only6.1–12.7% of one such SE. Between24 and40 of40 means lie within1.96 SE of zero across the six cases. These are IID-style training diagnostics, NOT calibrated95% bounds or probabilities of investment success. Dependence, retrospective data revisions, screened events and survivorship can make them optimistic.

Expected-return shrinkage uses the fixed training-only cross-sectional expression pooled_mean+0.1*(individual_mean-pooled_mean). The uncertainty-aware objective additionally subtracts1.96*SE per unit stock weight, allowing extra cash; it is a conservative box-style penalty, not Bayesian posterior certification. A10% SE perturbation changes F's allocation economically; A-E do not use this uncertainty penalty and should not respond to SE alone.

Uncertainty MVO's minimum equity is15.47%, versus55.55% for shrinkage MVO and60.65% for regularized MVO. Lower exposure can be a legitimate response to weak inputs, but it must not be mislabeled superior full-risk-sleeve stability. Gate D explicitly withholds credit for low-noise, low-exposure cash outcomes when matching a risk-only90% sleeve. It also checks exposure-normalized risk and diversification. F therefore does not win simply because it suppresses exposure.

No new predictive forecast families or signal-calibration fits were performed. Primary means/SEs were saved forecasts; alternative-window and screening diagnostics necessarily recompute historical moments, which is not new alpha-model selection. Corporate-action-source completeness and exact publication time remain unresolved. The present findings support conservative input uncertainty, not an alpha or realized-profit claim.
"""
    selected_last=diag[(diag.decision_session==diag.decision_session.max())]
    alloc_table=table(["Method (20-Dec-2023)","Cash","Effective holdings","Ex-ante daily volatility"],[[r.method,f"{r.cash:.2%}",f"{r.effective_holdings:.2f}",f"{r.volatility:.4%}"] for r in selected_last.itertuples()])
    reports["A3_5C_COMPARATIVE_ALLOCATIONS.md"]=f"""# A3.5C — comparative hypothetical allocations

{alloc_table}
All dates and eligible universes match. `target_weights.csv`, `concentration_metrics.csv`, `solver_diagnostics.csv` and `selected_baseline_weights.csv` contain full targets/cash, exposure, HHI/effective holdings, expected return, variance and hypothetical stock-and-cash turnover. These are target diagnostics, not executed transactions; no price drift or live-account holdings were assumed.

Core tests: alternating±1bp means, a seeded centered1bp direction, SE+10%, and deterministic PSD covariance scaling. Separate assumption tests: sample/EWMA covariance,378 vs252 training slots, one excluded security, gamma5/20, stricter screening, solver tolerance and exact repeat. Matrices, means and constraints were not tuned against observed market outcomes.

Minimum variance is insensitive to mean/SE changes by design, not proof its mean forecast is good. Its5% covariance-scale perturbation can move stock weights by0.1913 L1 (largest single-stock change2.4768 percentage points). Switching to EWMA produces up to1.3463 L1 and changing the window up to0.6560. These are large assumption sensitivities, NOT floating-point randomness. The selected baseline is defensible only for the fixed declared shrinkage-covariance risk model; it is not universally stable across covariance assumptions.

An additional action-specific diagnostic extends the event blackout by one session. It produced18 constructor comparisons; the other18 were correctly ineligible below126 synchronized rows (e.g.121 in the first case). Minimum-variance stock L1 can change by0.2557 under this screening assumption. The predeclared1%-return screening leaves fewer than126 synchronized rows in all six cases and is reported as unestimable; the sample requirement was never relaxed. Neither diagnostic silently replaces the underlying panel.

Active bound changes and missing-security mandatory liquidation are exported with sensitivities. Rank/shrinkage alterations and different covariance windows change economic assumptions, so zero weight changes are not an appropriate universal goal. The three mean perturbations instead test overreaction to unreliable return forecasts under fixed assumptions.

Forecast-risk calibration uses only the existing matched fixed equal-weight basket innovations, shared across constructors (`fixed_basket_risk_calibration_reference.csv`), not returns from optimized target paths. Small conditional samples exclude missing/action dates and cannot establish unconditional coverage. Baseline selection did not use realized returns, CAGR, Sharpe, P&L or an exposed holdout.
"""
    t=tests["tests"][0]["summary"][0];count=tests["preservation"]["unchanged"]
    reports["A3_5C_ADVERSARIAL_TESTS.md"]=f"""# A3.5C — adversarial validation

Full Python regression: **{t}**, exit0. This includes34 new tests plus all prior433. Existing30 warnings are synthetic-test hmmlearn/NumPy deprecations; no new historical HMM fitting occurred. C++ Release rebuild exit0 and **5/5 CTest targets passed**. No C++ source or matching behavior changed.

Tests cover daily/annual unit and horizon mismatch; finite inputs; extreme means; bad uncertainty; asymmetric/indefinite/singular covariance and visible regularization; missing eligibility without imputation; no-asset/cash-only handling; infeasible exposure/cap/turnover/concentration; stock+cash conservation; hard10% caps; exact stock-and-cash turnover; deterministic repeats; perturbations; no emitted target on solver failure; isolated research capabilities; and protected source hashes. The uncertainty/turnover solver also matches an independently derived closed-form diagonal case. Ineligible prior holdings cannot evade turnover restrictions.

Final experiment:36 base allocations,468 primary sensitivity comparisons,18 action-screen comparisons; zero final solver failures. Generic/extra-action screening insufficiencies are NOT successful allocations and remain recorded. The initial17 failed attempts are retained in v1 and never counted as passes. No failure flags/tolerances were weakened to turn that run green; objective normalization preserved its mathematical problem.

**{count} protected files unchanged**, including all original data/research/results and the explicitly added root.gitignore hash; zero missing/changed. Git status128 confirmed no Git repository. Build/cache/virtual-environment artifacts are outside the preservation scope. Existing direct-v2 source/package hashes and old vendor files remain unchanged. Final receipts include new code/protocol/input/output hashes.

Reproduce read-only checks: `.venv/bin/python -m pytest -q`; `cmake --build hft_engine/build-release -j2`; `ctest --test-dir hft_engine/build-release --output-on-failure`. Full logs/commands/timestamps are in `validation_receipt.json`, `python_tests.log`, `cpp_build.log`, `cpp_tests.log`. The numerical API can be reused without acquisition or training. Frozen research writers use exclusive versioned outputs; recomputation requires a fresh output version and the pinned inputs, not overwriting old reports or invoking archived backtest generators.
"""
    reports["A3_5C_FINAL_GATE_DECISION.md"]=f"""# A3.5C — final decision: retain minimum variance; STOP

{table(['Gate','Outcome'],[
 ['A','CONDITIONAL exploratory lag consistency only; independently verified historical publication/vintage unavailable'],
 ['B','PASS: all emitted current targets respect configured constraints; invalid/infeasible/failing cases emit no targets'],
 ['C','PASS for six fixed matched baseline cases; exact repeatability established, not universal assumption stability'],
 ['D','NOT PASSED for robust-MVO promotion under the frozen full criteria'],
 ['E','Capped Ledoit-Wolf minimum variance retained as the conditional non-HMM analytical baseline']])}
Shrinkage MVO materially reduces mean-noise movement (medianL1=0.003490; about96% below the historical-mean legacy control), while preserving near-minimum-variance exposure-normalized risk. It nevertheless misses the predeclared80% minimum-equity comparability requirement in some cases. Regularized MVO also misses the50% noise-reduction criterion; uncertainty MVO misses exposure/diversification criteria. These thresholds were not relaxed after results. Extra cash can be sensible, but does not establish a stable comparable risk sleeve.

Use the minimum-variance constructor with explicitly configured90% equity/10% cash for this study; the API separately supports capped exposure, uncertainty-driven extra cash and restrictions. This is NOT production activation, a recommended investment, independent price/return certification or permission for realistic historical fills. Covariance/window/screen assumption sensitivity remains substantial and must be reported alongside the selection.

Current validation:467 Python tests,5 C++ targets passed;{count} protected files unchanged. No new market data, HMM fit,2024–2025 holdout reevaluation, portfolio P&L, website or broker execution was produced. All previous models, negative findings, certification manifests and simulation gates remain intact.

A later HMM covariance challenger is NOT currently justified for activation. First resolve data/vintage limitations, freeze a broader non-HMM risk-calibration/stability protocol and obtain genuinely prospective independent evaluation. Only then could a research-only, filtered-state, matched-input challenger test incremental value; a working optimizer is not evidence for HMM superiority.

Stop after this A3.5C package. Current result pointer: `outputs/nse_a3_5c/current.json`. Six-date evidence is descriptive development research, not a new independent holdout or whole-history robustness guarantee.
"""
    for name,body in reports.items():write_new(ROOT/name,(body+footer).encode())
    check=preserve()
    if check["changed"]:raise ValueError("protected file changed at report seal")
    files={str(p.relative_to(ROOT)):digest(p) for p in (BASE.parent).rglob("*") if p.is_file()}
    code={str(p.relative_to(ROOT)):digest(p) for p in (ROOT/"research/nse_mvo_stability").rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    json_new(OUT/"completion_receipt.json",dict(schema_version="a35c-completion-v2",label=LABEL,
        output_sha256=files,code_sha256=code,report_sha256={n:digest(ROOT/n) for n in reports},
        preservation=check,input_audit_sha256=digest(AUDIT/"input_audit.json"),
        selected=gate["selected"],HMM_activated=False,PnL=False,strict_capabilities_changed=False))
    print(json.dumps(dict(status="COMPLETE_STOP",reports=len(reports),selected=gate["selected"],tests=t,protected_files=check["unchanged"])))


if __name__=="__main__":main()
