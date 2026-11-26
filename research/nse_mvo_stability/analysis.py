"""Prespecified descriptive gates; no realized returns enter baseline choice."""
import json
import numpy as np
import pandas as pd
from research.nse_data_recovery.audit import csv_new
from research.nse_data_recovery.controls import json_new
from .audit import OUT as BASE
from .optimizer import METHODS
from . import LABEL


def assess(base,perturb,legacy,attempts,limits):
    summaries=[];bycase=[]
    ref=base[base.method.eq("minimum_variance")].set_index("decision_session")
    failure_counts=pd.Series([a["method"] for a in attempts if a["status"]=="FAILED_NO_TARGET"]).value_counts()
    legacy_median=float(legacy.historical_mu_noise_L1.median())
    for method in METHODS:
        b=base[base.method.eq(method)].set_index("decision_session").join(ref[["variance","equity","effective_holdings"]],rsuffix="_reference")
        vol_ratio=np.sqrt(b.variance/b.equity.pow(2))/np.sqrt(b.variance_reference/b.equity_reference.pow(2))
        eff_ratio=b.effective_holdings/b.effective_holdings_reference
        p=perturb[perturb.method.eq(method)];mu=p[p.scenario.str.startswith("mu_")];core=p[p.category.eq("CORE")]
        median=float(mu.L1_stock_distance.median())
        reduced=1-median/legacy_median
        failure=int(failure_counts.get(method,0))
        complete=len(b)==6 and len(mu)==18 and len(core)==30
        checks=dict(complete_cases=complete,mean_shock_L1=median<=limits["mu_median_L1_at_most"],
            mean_shock_reduction=reduced>=limits["mu_L1_reduction_vs_legacy_at_least"],
            core_max_change=bool(core.max_absolute_weight_change.max()<=limits["core_max_absolute_change_at_most"]),
            unit_exposure_risk=bool(vol_ratio.le(limits["unit_exposure_volatility_ratio_to_minvar_at_most"]).all()),
            diversification=bool(eff_ratio.ge(limits["effective_holdings_ratio_to_minvar_at_least"]).all()),
            comparable_exposure=bool(b.equity.ge(limits["minimum_equity_for_matched_gate"]).all()),solver_failures=failure==0)
        passed=all(checks.values())
        summaries.append(dict(method=method,cases=len(b),mu_median_L1=median,reduction_vs_legacy=reduced,
            core_max_absolute_change=float(core.max_absolute_weight_change.max()),min_equity=float(b.equity.min()),
            max_unit_exposure_volatility_ratio=float(vol_ratio.max()),min_effective_holdings_ratio=float(eff_ratio.min()),
            maximum_constraint_violation=float(max(b.constraint_violation.max(),p.constraint_violation.max())),
            exact_repeat_max_L1=float(p[p.scenario.eq("exact_repeat")].L1_stock_distance.max()),
            tolerance_change_max_L1=float(p[p.scenario.eq("solver_ftol_1e-8")].L1_stock_distance.max()),
            failures=failure,gate_D=passed,failed_checks=";".join(k for k,v in checks.items() if not v),label=LABEL))
        for date in b.index:bycase.append(dict(method=method,date=date,unit_exposure_volatility_ratio=float(vol_ratio.loc[date]),effective_holdings_ratio=float(eff_ratio.loc[date]),equity=float(b.loc[date,"equity"]),label=LABEL))
    return pd.DataFrame(summaries),pd.DataFrame(bycase)


def main():
    out=BASE.parent/"v2"
    b=pd.read_csv(out/"solver_diagnostics.csv");p=pd.read_csv(out/"weight_perturbations.csv");l=pd.read_csv(out/"legacy_sensitivity.csv")
    reg=json.loads((out/"attempt_registry.json").read_text());protocol=json.loads((out/"frozen_protocol.json").read_text())["protocol"]
    summary,case=assess(b,p,l,reg["attempts"],protocol["gate_D"])
    csv_new(out/"model_comparison.csv",summary.to_dict("records"));csv_new(out/"matched_risk_diversification.csv",case.to_dict("records"))
    candidates=[m for m in ["shrinkage_mvo","regularized_mvo"] if summary.set_index("method").loc[m,"gate_D"]]
    selected=candidates[0] if candidates else "minimum_variance"
    failures=[a for a in reg["attempts"] if a["status"]=="FAILED_NO_TARGET"]
    gates=dict(schema_version="a35c-gates-v2",label=LABEL,
        A="CONDITIONAL_EXPLORATORY_LAG_ONLY; exact historical publication/vintage remains unverified",
        A_independently_verified_PIT=False,
        B="PASS_ALL_EMITTED_TARGETS_VALID; fail-closed invalid/infeasible input policy",
        C="PASS_SIX_MATCHED_BASELINE_CASES; no claim of full-distribution validation",
        D="PASS" if candidates else "NOT_PASSED_FOR_ROBUST_MVO_PROMOTION; preserve simpler risk baseline",
        E="SELECTED_EXPLORATORY_NON_HMM_BASELINE",selected=selected,
        robust_candidates_passing=candidates,failed_solver_attempts=len(failures),
        maximum_constraint_violation=float(summary.maximum_constraint_violation.max()),
        HMM="NOT_JUSTIFIED_FOR_ACTIVATION; prior incremental-value gate still failed",
        execution_and_PnL="BLOCKED_UNCHANGED",strict_return_certification="UNCHANGED_ZERO_INDEPENDENT_RETURNS",
        scope="small fixed development-case stability study, not alpha/holdout validation or permission to trade")
    json_new(out/"gate_decision.json",gates)
    print(summary.to_string(index=False),flush=True);print(json.dumps(gates,indent=2),flush=True)


if __name__=="__main__":main()
