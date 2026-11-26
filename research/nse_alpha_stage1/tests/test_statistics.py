import numpy as np
import pandas as pd
import pytest

from research.nse_alpha_stage1.statistics import daily_quality, hac_mean, block_mean_ci, bh_adjust
from research.nse_alpha_stage1.signals import cumulative_return, conditioning_interface
from research.nse_alpha_stage1.secondary import activity_partitions
from research.nse_alpha_stage1 import OUTPUT_LABEL


def test_daily_spearman_known_order_and_spread_is_not_execution():
    dates = pd.bdate_range("2021-01-01", periods=2)
    score = pd.DataFrame([np.arange(20), np.arange(20)], index=dates)
    target = score / 1000
    result = daily_quality(score, target)
    np.testing.assert_allclose(result.ic, 1)
    assert "NON_EXECUTABLE" in result.columns[-1]
    assert not any("nav" in c.lower() or "sharpe" in c.lower() for c in result)


def test_daily_coverage_rejects_tiny_cross_section():
    score = pd.DataFrame([[1., 2.]])
    assert daily_quality(score, score).ic.isna().all()


def test_hac_handles_missing_sessions_without_zero_substitution():
    dates = pd.bdate_range("2021-01-01", periods=100)
    values = pd.Series(np.sin(np.arange(100)) / 10 + .03, index=dates)
    values.iloc[40:50] = np.nan
    result = hac_mean(values)
    assert result["mean_ic"] == pytest.approx(values.mean())
    assert np.isfinite(result["hac_se"])


def test_block_inference_is_deterministic():
    values = pd.Series(np.random.default_rng(3).normal(size=100), index=pd.bdate_range("2021-01-01", periods=100))
    assert block_mean_ci(values, repetitions=99, seed=3) == block_mean_ci(values, repetitions=99, seed=3)


def test_bh_adjustment_correct_and_preserves_missing():
    result = bh_adjust([.01, .04, .03, np.nan])
    np.testing.assert_allclose(result[:3], [.03, .04, .04])
    assert np.isnan(result[-1])


def test_momentum_window_does_not_bridge_missing_returns():
    frame = pd.DataFrame({"A": [.01, .01, np.nan, .01, .01, .01]})
    assert pd.isna(cumulative_return(frame, 3).iloc[4, 0])
    assert cumulative_return(frame, 3).iloc[5, 0] == pytest.approx(1.01 ** 3 - 1)


def test_original_compounded_reversal_matches_price_ratio_definition():
    returns = pd.DataFrame({"A": [.01, -.02, .03, .04], "B": [.02, .01, -.03, .01]})
    prices = (1 + returns).cumprod()
    expected = prices.iloc[-1] / prices.iloc[0] - 1
    pd.testing.assert_series_equal(cumulative_return(returns, 3).iloc[-1], expected, check_names=False)


def test_activity_thresholds_use_training_only():
    dates = pd.bdate_range("2020-01-01", periods=50)
    data = {key: pd.DataFrame({"A": np.arange(50) + 1.}, index=dates)
            for key in ["traded_rank", "volume_shock", "realized_vol", "absolute_return"]}
    _, before = activity_partitions(data, str(dates[30].date()))
    altered = {key: value.copy() for key, value in data.items()}
    for value in altered.values(): value.iloc[31:] *= 1000
    _, after = activity_partitions(altered, str(dates[30].date()))
    assert before == after


def test_hmm_interface_only_aligns_and_rejects_future_clock():
    signals = pd.DataFrame({"A": [.1, .2]}, index=pd.bdate_range("2021-01-01", periods=2))
    probabilities = pd.DataFrame({"p0": [.3, .4], "p1": [.7, .6]}, index=signals.index)
    result = conditioning_interface(signals, probabilities)
    assert len(result) == 2 and OUTPUT_LABEL.startswith("NON_EXECUTABLE_FIXED_PANEL")
    with pytest.raises(ValueError):
        conditioning_interface(signals, probabilities.set_axis(pd.bdate_range("2024-01-01", periods=2)))
