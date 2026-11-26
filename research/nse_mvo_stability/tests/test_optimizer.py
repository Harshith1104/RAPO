from dataclasses import replace
import json
from pathlib import Path
import numpy as np
import pytest
from research.nse_mvo_stability.optimizer import allocate,Constraints,target_turnover,METHODS
from research.nse_direct_a35.data import FreeSourceStore


def inputs(n=12):
    return (np.linspace(-.0001,.001,n),np.diag(np.linspace(.0001,.0004,n)),
            np.full(n,.0005),np.full(n,.9/n),np.ones(n,bool))


@pytest.mark.parametrize("method",METHODS)
def test_all_constructors_cash_caps_finite_and_labels(method):
    w,d=allocate(*inputs(),method=method)
    assert np.isfinite(w).all() and w.min()>=-1e-10 and w.max()<=.1+1e-9
    assert abs(w.sum()+d["cash"]-1)<1e-9 and d["cash"]>=0
    assert w.sum()<=.9+1e-8 and d["constraint_violation"]<=1e-7
    assert d["label"]=="EXPLORATORY_ANALYTICAL_ALLOCATIONS_NOT_EXECUTED_TRADES"


@pytest.mark.parametrize("kw",[{"expected_units":"annual"},{"covariance_units":"annual_squared"},{"horizon":5}])
def test_unit_horizon_mismatch(kw):
    with pytest.raises(ValueError):allocate(*inputs(),method="regularized_mvo",**kw)


@pytest.mark.parametrize("where",["mu","se","cov","prior","mask"])
def test_bad_values_fail(where):
    m,c,s,p,e=inputs()
    if where=="mu":m[0]=.03
    if where=="se":s[0]=-1
    if where=="cov":c[0,0]=np.nan
    if where=="prior":p[0]=-1
    if where=="mask":e=e.astype(int)
    with pytest.raises(ValueError):allocate(m,c,s,p,e,method="regularized_mvo")


def test_asymmetry_and_indefinite_covariance_reject():
    m,c,s,p,e=inputs();c[0,1]=.01
    with pytest.raises(ValueError):allocate(m,c,s,p,e,method="regularized_mvo")
    c=np.eye(12);c[0,0]=-1
    with pytest.raises(ValueError):allocate(m,c,s,p,e,method="regularized_mvo")


def test_singular_covariance_regularization_is_visible():
    m,c,s,p,e=inputs();c=np.ones((12,12))*.0001
    w,d=allocate(m,c,s,p,e,method="regularized_mvo")
    assert d["ridge"]>0 and d["equity"]<=.9+1e-8


def test_missing_stock_excluded_without_forecast_imputation():
    m,c,s,p,e=inputs();e[-1]=False;m[-1]=np.nan;s[-1]=np.nan;c[-1,:]=np.nan;c[:,-1]=np.nan
    w,d=allocate(m,c,s,p,e,method="shrinkage_mvo")
    assert w[-1]==0 and np.isfinite(w).all() and d["turnover"]>=p[-1]-1e-9


def test_cash_permitted_under_unreliable_expected_returns():
    m,c,s,p,e=inputs();m[:]=.0001;s[:]=.02
    w,d=allocate(m,c,s,p,e,method="uncertainty_mvo")
    assert d["cash"]>.99 and w.sum()<.01


def test_zero_exposure_and_no_eligible_cash():
    m,c,s,p,e=inputs()
    for mask,cfg in [(np.zeros(12,bool),Constraints()),(e,Constraints(max_exposure=0,risk_only_exposure=0))]:
        w,d=allocate(m,c,s,p,mask,cfg,method="regularized_mvo")
        assert not w.any() and d["cash"]==1


def test_infeasible_constraints_and_no_silent_liquidation():
    m,c,s,p,e=inputs()
    with pytest.raises(ValueError):allocate(m,c,s,p,e,Constraints(min_exposure=.9,max_weight=.01),method="regularized_mvo")
    with pytest.raises(ValueError):allocate(m,c,s,p,np.zeros(12,bool),Constraints(max_turnover=.1),method="regularized_mvo")
    with pytest.raises(ValueError):allocate(m,c,s,p,e,Constraints(min_exposure=.9,max_stock_hhi=.001),method="regularized_mvo")


def test_hard_turnover_constraint_exact_cash_inclusion():
    w,d=allocate(*inputs(),Constraints(max_turnover=.02),method="regularized_mvo")
    assert d["turnover"]<=.02+1e-7
    assert target_turnover(np.array([.5,0]),np.array([0,0]))==.5
    assert target_turnover(np.array([.5,0]),np.array([0,.5]))==.5


def test_convex_concentration_limit():
    w,d=allocate(*inputs(),Constraints(max_stock_hhi=.05),method="regularized_mvo")
    assert w@w<=.05+1e-7


def test_solver_determinism_and_fixed_perturbation():
    m,c,s,p,e=inputs()
    w,d=allocate(m,c,s,p,e,method="shrinkage_mvo")
    other,_=allocate(m,c,s,p,e,method="shrinkage_mvo")
    np.testing.assert_array_equal(w,other)
    delta=np.where(np.arange(12)%2==0,1,-1)*.0001
    changed,_=allocate(m+delta,c,s,p,e,method="shrinkage_mvo")
    assert abs(changed-w).sum()<.1


def test_solver_failure_produces_no_target():
    with pytest.raises(ValueError,match="solver"):
        allocate(*inputs(),Constraints(maxiter=1),method="regularized_mvo")


def test_invalid_configurations():
    for cfg in [Constraints(gamma=0),Constraints(l2=-1),Constraints(shrinkage=2),Constraints(max_turnover=-1),Constraints(max_exposure=2)]:
        with pytest.raises(ValueError):allocate(*inputs(),cfg,method="regularized_mvo")


@pytest.mark.parametrize("cap",["VERIFIED_ANALYTICAL_RETURN","execution","simulated_fill","certified_performance"])
def test_research_capability_isolation(cap):
    with pytest.raises(PermissionError):FreeSourceStore().load_returns(capability=cap,as_of="2023-12-31")


def test_reconciliation_counts_and_restored_exclusion_reasons():
    root=Path(__file__).resolve().parents[3]
    p=root/"outputs/nse_a3_5c/v1/reconciliation_v2/panel_reconciliation_summary.json"
    d=json.loads(p.read_text());counts=d["membership_counts"]
    assert counts["OLD_ONLY"]==924 and counts["NEW_ONLY"]==161
    assert counts["BOTH"]+counts["OLD_ONLY"]==68099
    assert counts["BOTH"]+counts["NEW_ONLY"]==67336


def test_uncertainty_turnover_solution_against_closed_form():
    n=12;mu=np.full(n,.0008);cov=np.eye(n)*.0002;se=np.full(n,.001);previous=np.full(n,.075)
    w,d=allocate(mu,cov,se,previous,np.ones(n,bool),method="uncertainty_mvo")
    # Here every stock decreases, so stock+cash turnover=.9-sum(w).
    expected=(.0008-1.96*.001+2*.02*.075+.00005)/(2*(10*.0002+.02))
    np.testing.assert_allclose(w,expected,atol=2e-6)


def test_actual_emitted_weights_and_conservative_gate():
    import pandas as pd
    root=Path(__file__).resolve().parents[3];out=root/"outputs/nse_a3_5c/v2"
    weights=pd.read_csv(out/"target_weights.csv")
    assert weights.groupby(["date","method"]).weight.sum().between(1-1e-9,1+1e-9).all()
    assert weights[weights.symbol!="CASH"].weight.between(-1e-10,.1+1e-9).all()
    gate=json.loads((out/"gate_decision.json").read_text())
    assert gate["selected"]=="minimum_variance" and not gate["robust_candidates_passing"]
    assert gate["A_independently_verified_PIT"] is False


def test_gate_rejects_cash_only_stability_credit():
    import pandas as pd
    root=Path(__file__).resolve().parents[3]
    comparison=pd.read_csv(root/"outputs/nse_a3_5c/v2/model_comparison.csv").set_index("method")
    assert not comparison.loc["uncertainty_mvo","gate_D"]
    assert "comparable_exposure" in comparison.loc["uncertainty_mvo","failed_checks"]


def test_old_research_and_source_hashes_preserved():
    from research.nse_data_recovery.controls import digest
    root=Path(__file__).resolve().parents[3]
    frozen=json.loads((root/"outputs/nse_a3_5c/v1/protected_before.json").read_text())["files"]
    for name,h in frozen.items():assert (root/name).is_file() and digest(root/name)==h
