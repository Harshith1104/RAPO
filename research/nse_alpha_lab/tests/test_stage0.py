from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest
from hmmlearn.hmm import GaussianHMM
from sklearn.preprocessing import StandardScaler

from research.nse_alpha.config import ResearchConfig
from research.nse_alpha_repair.filtering import SessionClock, filter_segment as _filter_segment
from research.nse_alpha_repair.provenance import PriceConvention, PriceEvidence
from research.nse_alpha_repair.valuation import ShareAccount, ValuationError
from research.nse_alpha.backtest import run_backtest
from research.nse_alpha.tests.test_a3_3 import synthetic_panel, small_config
from research.nse_alpha_lab.audit import (
    EXPOSED_LABEL, contained_label_mask, entropy, future_volatility, period_label,
    pnl_attribution, require_stage_one_clearance, sha256,
)


def fixture_hmm():
    model = GaussianHMM(n_components=2, covariance_type="diag")
    model.n_features = 1
    model.startprob_ = np.array([1.0, 0.0])
    model.transmat_ = np.array([[0.8, 0.2], [0.1, 0.9]])
    model.means_ = np.array([[0.0], [0.0]])
    model.covars_ = np.array([[1.0], [1.0]])
    scaler = StandardScaler().fit(pd.DataFrame({"x": [-1.0, 1.0]}))
    return model, scaler


def test_legacy_missing_features_must_advance_markov_chain():
    model, scaler = fixture_hmm()
    frame = pd.DataFrame({"x": [np.nan, np.nan, np.nan]}, index=pd.bdate_range("2020-01-01", periods=3))
    observed = _filter_segment(model, scaler, frame, np.array([0, 1]),
                               clock=SessionClock(frame.index, "synthetic_admitted_sessions"))
    assert not np.allclose(observed.iloc[0, :2].astype(float), observed.iloc[1, :2].astype(float))


def test_legacy_segment_initialization_uses_training_terminal_state():
    model, scaler = fixture_hmm()
    frame = pd.DataFrame({"x": [0.0]}, index=pd.bdate_range("2020-01-01", periods=1))
    # Suppose historical filtering ended with probability [0,1]. Identical
    # emissions preserve the predicted prior; then one more step forecasts t+1.
    expected = np.array([0.0, 1.0]) @ model.transmat_ @ model.transmat_
    clock = SessionClock(pd.DatetimeIndex([pd.Timestamp("2019-12-31"), *frame.index]), "synthetic_refit_boundary")
    observed = _filter_segment(model, scaler, frame, np.array([0, 1]), clock=clock,
                               terminal=np.array([0.0, 1.0]), terminal_session="2019-12-31")
    np.testing.assert_allclose(observed.iloc[0, :2].astype(float), expected)


def test_legacy_reporting_refresh_must_not_evaluate_final_period(tmp_path):
    from research.nse_alpha import experiment
    from research.nse_alpha_repair.reporting import record_evaluation, render_report
    run = record_evaluation(tmp_path, {"summary.json": b'{"nav":100}'}, dataset_sha256="a" * 64,
                            configuration={"fixture": True}, code_version="synthetic_v2",
                            start="2024-01-01", end="2025-12-31", kind="imported_legacy")
    with patch.object(experiment, "expanding_hmm_probabilities", side_effect=AssertionError("report refit")) as fit, \
         patch.object(experiment, "build_targets", side_effect=AssertionError("report signal recomputation")) as signals, \
         patch.object(experiment, "_backtest_set", side_effect=AssertionError("report evaluation")) as backtest:
        render_report(tmp_path, run, tmp_path / "reports/summary.md")
    fit.assert_not_called()
    signals.assert_not_called()
    backtest.assert_not_called()


def test_legacy_missing_held_price_requires_explicit_rejection():
    panel = synthetic_panel(10)
    dates = panel.adjusted_close.index
    targets = pd.DataFrame(0.0, index=dates, columns=panel.symbols)
    targets["A"] = 0.5
    panel.adjusted_open.loc[dates[3], "A"] = np.nan
    account = ShareAccount(100_000, SessionClock(dates, "synthetic_fixture"))
    evidence = PriceEvidence("A", "a" * 64, PriceConvention.SYNTHETIC, True,
                             "synthetic_fixture", str(dates[0].date()), str(dates[-1].date()))
    account.trade("A", 1, panel.adjusted_open.loc[dates[2], "A"], dates[2], decision_session=dates[1],
                  evidence=evidence, dataset_sha256="a" * 64, synthetic=True)
    with pytest.raises(ValuationError):
        account.mark(dates[3], {"A": panel.adjusted_open.loc[dates[3], "A"]})


def test_entropy_uniform_and_certain():
    np.testing.assert_allclose(entropy(np.array([[0.5, 0.5], [1.0, 0.0]])), [1.0, 0.0])


@pytest.mark.parametrize("bad", [np.array([[np.nan, 1.0]]), np.array([[-0.1, 1.1]]), np.array([[0.1, 0.1]])])
def test_entropy_rejects_invalid_probabilities(bad):
    with pytest.raises(ValueError):
        entropy(bad)


def test_forward_target_uses_exact_next_five_sessions():
    returns = pd.Series([0.9, 0.01, 0.02, 0.03, 0.04, 0.05, 0.99])
    target = future_volatility(returns, 5)
    assert target.iloc[0] == pytest.approx(np.sqrt(np.mean(np.square([.01, .02, .03, .04, .05])) * 252))
    assert target.iloc[-5:].isna().all()


def test_target_construction_does_not_feed_new_features():
    returns = pd.Series(np.arange(20) / 1000, index=pd.bdate_range("2020-01-01", periods=20))
    saved = returns.copy()
    future_volatility(returns)
    pd.testing.assert_series_equal(returns, saved)


def test_stage_one_stops_on_critical_findings():
    with pytest.raises(RuntimeError, match="STAGE_1_BLOCKED"):
        require_stage_one_clearance({"stage_0_status": "STOP_CORRECTNESS_FINDINGS", "critical_findings": 4})
    with pytest.raises(RuntimeError):
        require_stage_one_clearance({"stage_0_status": "PASS", "critical_findings": 1})
    require_stage_one_clearance({"stage_0_status": "PASS", "critical_findings": 0})


def test_exposed_history_always_labeled_non_pristine():
    for year in [2024, 2025]:
        assert period_label(pd.Timestamp(f"{year}-01-01")) == EXPOSED_LABEL
    assert period_label(pd.Timestamp("2026-01-01")) == "UNQUALIFIED_POST_2025_NOT_EVALUATED"


def test_overlapping_labels_purged_at_research_boundary():
    dates = pd.bdate_range("2023-12-18", "2024-01-15")
    mask = contained_label_mask(dates, 5, "2024-01-01")
    assert not mask.loc["2023-12-25":"2023-12-29"].any()
    assert mask.loc["2024-01-01"]
    assert not mask.iloc[-5:].any()


def test_attribution_reconciles_synthetic_archive():
    panel = synthetic_panel(15)
    dates = panel.adjusted_close.index
    target = pd.DataFrame(0.0, index=dates, columns=panel.symbols)
    target[["A", "B"]] = 0.5
    result = run_backtest("fixture", target, panel, small_config(), start=str(dates[0].date()),
                          end=str(dates[-1].date()), rebalance_dates=pd.DatetimeIndex([dates[2]]))
    daily, aggregate = pnl_attribution(result.daily.nav.to_frame("fixture"), result.daily.net_return.to_frame("fixture"),
                                     result.holdings, result.trades, panel, small_config().initial_cash_inr)
    assert aggregate.maximum_daily_reconciliation_error.max() < 1e-12
    reconstructed = daily[["market_exposure_level", "market_exposure_timing", "stock_selection_residual", "fee_contribution"]].sum(axis=1)
    np.testing.assert_allclose(reconstructed, daily.net_return, atol=1e-12)


def test_file_hash_detects_change(tmp_path):
    path = tmp_path / "fixture"
    path.write_text("first")
    old = sha256(path)
    path.write_text("second")
    assert sha256(path) != old
