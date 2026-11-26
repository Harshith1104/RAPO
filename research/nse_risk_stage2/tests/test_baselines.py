import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from research.nse_risk_stage2.core import (EventCalibrator, baseline_forecasts, evaluation_mask, features, targets, training_mask, validate_forecast, verify_inventory, digest)


@pytest.fixture
def config():
    return json.loads((Path(__file__).parents[1] / "protocol.json").read_text())


@pytest.fixture
def data():
    idx = pd.bdate_range("2019-01-01", "2021-12-31", name="session")
    r = pd.Series(np.random.default_rng(19).normal(0, .012, len(idx)), index=idx)
    return pd.DataFrame({"return": r, "NIFTY_50": 100 * (1 + r).cumprod(), "INDIA_VIX": 20 + 200 * r.abs()}, index=idx)


def test_target_alignment(data, config):
    y = targets(data["return"], config)
    assert y.variance_1.iloc[0] == data["return"].iloc[1] ** 2
    assert y.variance_5.iloc[0] == pytest.approx(data["return"].iloc[1:6].pow(2).mean())
    assert (y.forecast_session.dropna().index < y.forecast_session.dropna()).all()
    assert y.event_5.iloc[-5:].isna().all()


def test_units_and_thresholds(config):
    r = pd.Series([0., -.01, -.01001, 0., 0., 0., 0.], index=pd.bdate_range("2020-01-01", periods=7))
    y = targets(r, config)
    assert y.event_1.iloc[0] == 0  # strict inequality, not <=
    assert y.event_1.iloc[1] == 1
    assert y.volatility_5.iloc[0] == pytest.approx(np.sqrt(252 * y.variance_5.iloc[0]))


def test_compounding(config):
    r = pd.Series([0.] + [-.0041] * 5, index=pd.bdate_range("2020-01-01", periods=6))
    assert targets(r, config).event_5.iloc[0] == 1


def test_missing_target_not_zero(data, config):
    data.loc[data.index[300], "return"] = np.nan
    y = targets(data["return"], config)
    assert y.variance_5.iloc[295:300].isna().all()
    assert np.isnan(y.variance_1.iloc[299])


def test_lagged_features(data):
    x, _ = features(data)
    assert x.log_vix_lag1.iloc[50] == np.log(data.INDIA_VIX.iloc[49])
    mutated = data.copy()
    mutated.loc[mutated.index[301]:, :] *= 10
    pd.testing.assert_frame_equal(x.iloc[:301], features(mutated)[0].iloc[:301])


@pytest.mark.parametrize("h", [1, 5])
def test_purge_and_fold_boundaries(data, config, h):
    y = targets(data["return"], config)
    train = training_mask(data.index, y, "2020-12-31", h)
    test = evaluation_mask(data.index, y, 2021, h)
    assert (y.loc[train, f"end_{h}"] <= pd.Timestamp("2020-12-31")).all()
    assert (y.loc[test, f"end_{h}"] <= pd.Timestamp("2021-12-31")).all()
    assert not (train & test).any()
    assert y.loc[train, f"end_{h}"].max() < data.index[test].min()


@pytest.mark.parametrize("values,event", [([-1.], False), ([0.], False), ([np.nan], False), ([1.01], True), ([-.1], True)])
def test_invalid_forecasts(values, event):
    with pytest.raises(ValueError):
        validate_forecast(values, event)


def test_valid_probabilities():
    np.testing.assert_equal(validate_forecast([0, 1], True), [0, 1])


def test_baseline_future_mutation(data, config):
    y = targets(data["return"], config)
    _, c = features(data)
    a, d1 = baseline_forecasts(data, y, c, 2021, config)
    # Change both post-origin observations AND all future labels.
    cutoff = pd.Timestamp("2021-06-01")
    altered = data.copy()
    altered.loc[altered.index > cutoff, "return"] = .09
    altered.loc[altered.index > cutoff, "INDIA_VIX"] = 100
    _, c2 = features(altered)
    b, d2 = baseline_forecasts(altered, targets(altered["return"], config), c2, 2021, config)
    for name in a:
        pd.testing.assert_frame_equal(a[name].loc["2021-01-01":cutoff], b[name].loc["2021-01-01":cutoff])
    assert d1 == d2


def test_baseline_deterministic_and_model_family(data, config):
    y = targets(data["return"], config)
    _, c = features(data)
    a, _ = baseline_forecasts(data, y, c, 2021, config)
    b, _ = baseline_forecasts(data, y, c, 2021, config)
    assert set(a) == set(config["models"]) - {"H1", "H2"}
    for name in a:
        pd.testing.assert_frame_equal(a[name], b[name])


def test_classifier_constant_class():
    cal = EventCalibrator().fit(np.ones((40, 2)), np.zeros(40))
    assert np.all(cal.predict(np.ones((3, 2))) == 1 / 42)


def test_hash_preservation(tmp_path):
    p = tmp_path / "old.txt"
    p.write_text("negative result")
    before = {"old.txt": digest(p)}
    assert verify_inventory(tmp_path, before) == 1
    p.write_text("overwritten")
    with pytest.raises(RuntimeError, match="protected"):
        verify_inventory(tmp_path, before)
