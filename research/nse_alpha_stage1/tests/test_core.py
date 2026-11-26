from pathlib import Path
import json

import numpy as np
import pandas as pd
import pytest

from research.nse_alpha_stage1.data import validate_adjusted_bars
from research.nse_alpha_stage1.signals import market_residuals, residual_reversal, ranks, forward_labels, fold_mask


def fixture(n=350):
    rng = np.random.default_rng(11)
    dates = pd.bdate_range("2019-01-01", periods=n)
    market = pd.Series(rng.normal(.0002, .01, n), index=dates)
    stocks = pd.DataFrame({"A": .001 + 1.5 * market + rng.normal(0, .002, n), "B": -.001 + .6 * market + rng.normal(0, .004, n)}, index=dates)
    return stocks, market


def test_beta_is_fitted_through_previous_session_only():
    stocks, market = fixture()
    before = market_residuals(stocks, market)
    changed = stocks.copy()
    changed.iloc[200:] *= 100
    after = market_residuals(changed, market)
    pd.testing.assert_frame_equal(before[0].iloc[:201], after[0].iloc[:201])
    pd.testing.assert_frame_equal(before[1].iloc[:201], after[1].iloc[:201])


def test_residual_ols_closed_form():
    stocks, market = fixture()
    stocks["A"] = .001 + 1.5 * market
    beta, intercept, residual = market_residuals(stocks, market)
    np.testing.assert_allclose(beta.A.dropna(), 1.5, atol=1e-10)
    np.testing.assert_allclose(intercept.A.dropna(), .001, atol=1e-10)
    np.testing.assert_allclose(residual.A.dropna(), 0, atol=1e-10)


def test_future_signal_information_does_not_change_prefix():
    stocks, market = fixture()
    residual = market_residuals(stocks, market)[2]
    score = residual_reversal(residual, 3)[0]
    altered = stocks.copy(); altered.iloc[300:] = 100
    other = residual_reversal(market_residuals(altered, market)[2], 3)[0]
    pd.testing.assert_frame_equal(score.iloc[:300], other.iloc[:300])


def test_insufficient_history_does_not_create_zero_signal():
    stocks, market = fixture(50)
    assert market_residuals(stocks, market)[0].isna().all().all()
    assert residual_reversal(market_residuals(stocks, market)[2], 3)[0].isna().all().all()


def test_cross_sectional_normalization_preserves_missing():
    x = pd.DataFrame([[5., np.nan, 1.]])
    y = ranks(x)
    assert y.iloc[0, 0] == 1 and np.isnan(y.iloc[0, 1]) and y.iloc[0, 2] == .5


def test_forward_target_uses_only_next_sessions_and_no_current_return():
    x = pd.DataFrame({"A": [.9, .01, .02, .03, .04, .05, .5]}, index=pd.bdate_range("2020-01-01", periods=7))
    y, end = forward_labels(x, 5)
    assert y.iloc[0, 0] == pytest.approx(np.prod([1.01, 1.02, 1.03, 1.04, 1.05]) - 1)
    assert end.iloc[0] == x.index[5]
    assert y.iloc[-5:].isna().all().all()


def test_missing_future_return_invalidates_target_not_zero_filled():
    x = pd.DataFrame({"A": [0., .01, np.nan, .01, .01, .01]})
    assert pd.isna(forward_labels(x, 5)[0].iloc[0, 0])


def test_overlapping_year_end_labels_are_purged():
    dates = pd.bdate_range("2021-12-01", "2022-01-15")
    x = pd.DataFrame({"A": .01}, index=dates)
    y, end = forward_labels(x, 5)
    mask = fold_mask(dates, end, 2021)
    assert not mask.loc["2021-12-27":"2021-12-31"].any()
    assert end.loc[mask].max() <= pd.Timestamp("2021-12-31")


def test_adjustment_dividend_identity_and_inconsistent_factor_flags():
    dates = pd.bdate_range("2020-01-01", periods=3)
    d = pd.DataFrame({"close": [100., 99., 100.], "adjusted_close": [99., 99., 100.],
                      "dividends": [0., 1., 0.], "stock_splits": 0.}, index=dates)
    r, flags = validate_adjusted_bars(d, dates)
    assert r.iloc[1] == 0 and not flags.adjustment_mismatch.iloc[1]
    d.iloc[1, 1] = 120
    r, flags = validate_adjusted_bars(d, dates)
    assert flags.adjustment_mismatch.iloc[1] and pd.isna(r.iloc[1])


def test_split_adjusted_prices_are_not_multiplied_by_split_again():
    dates = pd.bdate_range("2020-01-01", periods=3)
    d = pd.DataFrame({"close": [50., 51., 52.], "adjusted_close": [45., 45.9, 46.8],
                      "dividends": 0., "stock_splits": [0., 2., 0.]}, index=dates)
    r, flags = validate_adjusted_bars(d, dates)
    assert r.iloc[1] == pytest.approx(.02) and flags.corporate_action.iloc[1]


def test_dataset_gap_has_no_implicit_return_fill():
    dates = pd.bdate_range("2020-01-01", periods=4)
    d = pd.DataFrame({"close": [100., 102., 103.], "adjusted_close": [100., 102., 103.], "dividends": 0., "stock_splits": 0.}, index=dates[[0, 2, 3]])
    r, flags = validate_adjusted_bars(d, dates)
    assert flags.missing_observation.iloc[1] and pd.isna(r.iloc[2])


def test_protocol_is_small_and_excludes_exposed_period():
    path = Path(__file__).parents[1] / "configs/protocol_v1.json"
    config = json.loads(path.read_text())
    assert config["evaluation_years"] == [2021, 2022, 2023]
    assert config["research_end"] == "2023-12-31"
    assert len(config["primary_signals"]) == 6 and config["selection_procedure"].startswith("none")
