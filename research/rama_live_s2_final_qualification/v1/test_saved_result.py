"""Replay saved arithmetic and bindings; never repeat current estimation/solve."""
from datetime import datetime
import numpy as np
import pandas as pd
from .core import ROOT,OUT,RANK,read,digest


def test_one_calculation_receipt_and_all_source_times_precede_actual_solve():
    r=read(OUT/'CURRENT_S2_CALCULATION.json');seal=read(OUT/'S2_CALCULATION_RECEIPT.json')
    for p,h in seal['sha256'].items():assert digest(ROOT/p)==h
    assert seal['current_estimator_calls']==seal['current_optimizer_calls']==1
    assert not seal['committed_to_genuine_ledger']and seal['new_Ridge_inference']==seal['orders']==0
    assert datetime.fromisoformat(r['source_available_at'])<datetime.fromisoformat(r['actual_computation_start'])<datetime.fromisoformat('2026-11-02T09:15:00+05:30')


def test_saved_mean_vector_exact_frozen_formula_no_Ridge_rerun():
    r=read(OUT/'CURRENT_S2_CALCULATION.json');rank=read(RANK/'current_ridge_result.json')
    row=read(OUT/'frozen_calibration_admission.json')['candidate'];scores=pd.Series(rank['scores']).reindex(rank['eligible_symbols'])
    expected=np.clip((scores.rank(pct=True).to_numpy()-.5)*row['slope_20']/20,-.002,.002)
    np.testing.assert_array_equal(expected,r['mu'])
    assert r['rank_inference_reused_from']==rank['evaluated_at']


def test_saved_covariance_weights_and_common_model_comparison_replay():
    r=read(OUT/'CURRENT_S2_CALCULATION.json');rank=read(RANK/'current_ridge_result.json');names=rank['eligible_symbols']
    c=np.asarray(r['covariance']);w=np.array([r['weights'][s]for s in names]);mu=np.array(r['mu'])
    v=np.array([r['comparison']['rank_target_weights'][s]for s in names])
    assert np.isfinite(c).all()and np.allclose(c,c.T,atol=1e-12)and np.linalg.eigvalsh(c).min()>0
    assert min(w)>=0 and max(w)<=.10000001 and abs(w.sum()-.9)<1e-7 and abs(r['cash']-.1)<1e-7
    assert np.isclose(np.sqrt(w@c@w),r['risk_daily'])and np.isclose(mu@w,r['expected_daily_active_return'])
    assert np.isclose(np.sqrt(v@c@v),r['comparison']['common_covariance_risk_Rank'])
    assert np.isclose(mu@v,r['comparison']['same_mu_active_return_Rank'])
    assert r['covariance_diagnostics']['training_rows']==537 and r['solver']['constraint_violation']==0


def test_qualified_csv_is_shadow_target_not_order_or_account():
    r=pd.read_csv(OUT/'CURRENT_S2_PORTFOLIO.csv');s=read(OUT/'CURRENT_S2_CALCULATION.json')
    assert len(r)==16 and abs(r.weight.sum()-1)<1e-7 and not r.executed.any()
    assert r.status.eq('SHADOW_ONLY').all()and s['orders']==0 and not s['genuine_record_committed']
    assert not s['operational_order_guard']['can_execute_under_unchanged20percent_guard']


def test_reinvocation_returns_saved_result_without_estimator_or_optimizer(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('SECOND_CURRENT_COMPUTATION_FORBIDDEN')
    monkeypatch.setattr('research.nse_direct_a35.numerics.estimate',forbidden)
    monkeypatch.setattr('research.nse_mvo_stability.optimizer.allocate',forbidden)
    from . import calculate
    monkeypatch.setattr(calculate,'estimate_and_allocate',forbidden)
    before=digest(OUT/'CURRENT_S2_CALCULATION.json');calculate.main()
    assert digest(OUT/'CURRENT_S2_CALCULATION.json')==before
