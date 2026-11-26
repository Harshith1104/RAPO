from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from hmmlearn.hmm import GaussianHMM
from scipy.stats import norm

from research.nse_alpha_repair.filtering import SessionClock, forward_filter, refilter_refit, fit_refit


def model(dimensions=1):
    return SimpleNamespace(startprob_=np.array([0.4, 0.6]), transmat_=np.array([[0.9, 0.1], [0.2, 0.8]]),
                           means_=np.array([[-1.] * dimensions, [1.] * dimensions]),
                           covars_=np.array([np.eye(dimensions), np.eye(dimensions)]))


def frame(values):
    return pd.DataFrame(np.asarray(values, dtype=float), index=pd.bdate_range("2020-01-01", periods=len(values)))


def probabilities(result, prefix="filtered"):
    return result[[prefix + "_0", prefix + "_1"]].to_numpy()


def test_full_observation_bayes_manual():
    m = model()
    obs = frame([[0.5]])
    result = forward_filter(m, None, obs, SessionClock(obs.index, "synthetic"))
    expected = m.startprob_ * norm.pdf(.5, [-1, 1])
    expected /= expected.sum()
    np.testing.assert_allclose(probabilities(result)[0], expected)
    np.testing.assert_allclose(probabilities(result, "forecast")[0], expected @ m.transmat_)


def test_partial_gaussian_uses_observed_marginal():
    m = model(2)
    m.covars_[0] = [[1, .7], [.7, 1]]
    m.covars_[1] = [[1, -.2], [-.2, 1]]
    obs = frame([[.5, np.nan]])
    result = forward_filter(m, None, obs, SessionClock(obs.index, "synthetic"))
    expected = m.startprob_ * norm.pdf(.5, [-1, 1])
    expected /= expected.sum()
    np.testing.assert_allclose(probabilities(result)[0], expected)
    assert result.iloc[0].emission_policy == "gaussian_marginal"


def test_consecutive_missing_equals_transition_powers():
    m = model()
    obs = frame([[np.nan]] * 5)
    result = forward_filter(m, None, obs, SessionClock(obs.index, "synthetic"))
    for i in range(5):
        np.testing.assert_allclose(probabilities(result)[i], m.startprob_ @ np.linalg.matrix_power(m.transmat_, i))
        np.testing.assert_allclose(probabilities(result, "forecast")[i], m.startprob_ @ np.linalg.matrix_power(m.transmat_, i + 1))
    assert np.isfinite(probabilities(result)).all()
    np.testing.assert_allclose(probabilities(result).sum(axis=1), 1)


def test_holiday_does_not_advance_time():
    dates = pd.DatetimeIndex(["2024-01-25", "2024-01-29", "2024-01-30"])
    obs = pd.DataFrame({"x": [np.nan, np.nan]}, index=dates[:2])
    m = model()
    result = forward_filter(m, None, obs, SessionClock(dates, "fixture_Jan26_excluded"))
    np.testing.assert_allclose(probabilities(result)[1], m.startprob_ @ m.transmat_)
    assert result.iloc[0].forecast_session == dates[1]
    with pytest.raises(ValueError, match="non-admitted"):
        forward_filter(m, None, pd.DataFrame({"x": [1.]}, index=pd.DatetimeIndex(["2024-01-26"])), SessionClock(dates, "fixture"))


def test_dataset_gap_is_missing_session_not_removed():
    dates = pd.bdate_range("2020-01-01", periods=4)
    obs = pd.DataFrame({"x": [np.nan, np.nan]}, index=dates[[0, 2]])
    result = forward_filter(model(), None, obs, SessionClock(dates, "synthetic"))
    assert len(result) == 3 and result.loc[dates[1], "dataset_gap"]
    np.testing.assert_allclose(probabilities(result)[2], model().startprob_ @ np.linalg.matrix_power(model().transmat_, 2))


def test_long_gap_counts_only_admitted_sessions():
    dates = pd.DatetimeIndex(["2020-01-01", "2020-01-20", "2020-02-10"])
    obs = pd.DataFrame({"x": [np.nan, np.nan]}, index=dates[[0, 2]])
    result = forward_filter(model(), None, obs, SessionClock(dates, "synthetic_irregular"))
    np.testing.assert_allclose(probabilities(result)[2], model().startprob_ @ np.linalg.matrix_power(model().transmat_, 2))


def test_no_future_observations_or_smoothing_change_prefix():
    obs = frame([[.1], [-.2], [.3], [-.4]])
    clock = SessionClock(obs.index, "synthetic")
    first = forward_filter(model(), None, obs, clock)
    obs.iloc[-1] = 1000
    second = forward_filter(model(), None, obs, clock)
    pd.testing.assert_frame_equal(first.iloc[:-1], second.iloc[:-1])


def test_new_refit_replays_new_model_training_not_old_posterior():
    dates = pd.bdate_range("2019-12-27", periods=6)
    training = pd.DataFrame({"x": [-1., -1., 1.]}, index=dates[:3])
    evaluation = pd.DataFrame({"x": [.5, np.nan]}, index=dates[3:5])
    m = model()
    result, diagnostics = refilter_refit(m, None, training, evaluation, SessionClock(dates, "synthetic"), model_version="new_parameters")
    prior = m.startprob_.copy()
    for i, value in enumerate(training.x):
        if i:
            prior = prior @ m.transmat_
        prior *= norm.pdf(value, [-1, 1])
        prior /= prior.sum()
    expected = prior @ m.transmat_ * norm.pdf(.5, [-1, 1])
    expected /= expected.sum()
    np.testing.assert_allclose(diagnostics["terminal_posterior_model_order"], prior)
    np.testing.assert_allclose(probabilities(result)[0], expected)
    assert result.index[0] == dates[3]
    assert result.iloc[0].forecast_session == dates[4]
    assert not diagnostics["uses_smoothing"]


def test_refit_boundary_rejects_reusing_training_observation():
    obs = frame([[1.], [2.], [3.]])
    with pytest.raises(ValueError, match="separated"):
        refilter_refit(model(), None, obs.iloc[:2], obs.iloc[1:], SessionClock(obs.index, "synthetic"), model_version="v2")


def test_label_permutation_changes_columns_not_inference():
    obs = frame([[-1.], [.2], [.1]])
    clock = SessionClock(obs.index, "synthetic")
    first = forward_filter(model(), None, obs, clock)
    swapped = forward_filter(model(), None, obs, clock, state_order=[1, 0])
    np.testing.assert_allclose(probabilities(first), probabilities(swapped)[:, ::-1])


@pytest.mark.parametrize("bad", ["negative", "nan", "unnormalized", "bad_covariance"])
def test_invalid_model_rejected(bad):
    m = model()
    if bad == "negative": m.transmat_[0] = [-.1, 1.1]
    if bad == "nan": m.means_[0, 0] = np.nan
    if bad == "unnormalized": m.startprob_[:] = .1
    if bad == "bad_covariance": m.covars_[0, 0, 0] = -1
    obs = frame([[1.]])
    with pytest.raises(ValueError):
        forward_filter(m, None, obs, SessionClock(obs.index, "synthetic"))


def test_refit_scaling_and_fit_are_training_only_and_deterministic():
    rng = np.random.default_rng(19)
    obs = frame(rng.normal(size=(100, 2)))
    train, test = obs.iloc[:80], obs.iloc[80:90]
    clock = SessionClock(obs.index, "synthetic")
    def run(test_rows):
        m = GaussianHMM(n_components=2, covariance_type="diag", n_iter=50, random_state=19)
        return fit_refit(m, train, test_rows, clock, model_version="synthetic_refit_v2", risk_feature=1)
    a = run(test)
    b = run(test * 100)
    np.testing.assert_allclose(a[0].means_, b[0].means_)
    np.testing.assert_allclose(a[1].mean_, train.mean())
    np.testing.assert_allclose(a[3]["terminal_posterior_model_order"], b[3]["terminal_posterior_model_order"])
    pd.testing.assert_frame_equal(a[2], run(test)[2])
    assert a[3]["train_end"] < a[3]["first_evaluation_session"]


def test_fit_rejects_missing_training_time_instead_of_compressing():
    obs = frame([[1.], [2.], [3.], [4.]])
    with pytest.raises(ValueError, match="contiguous"):
        fit_refit(GaussianHMM(n_components=2), obs.iloc[[0, 2]], obs.iloc[3:],
                  SessionClock(obs.index, "synthetic"), model_version="v2")


def test_explicit_clock_required():
    with pytest.raises(ValueError):
        SessionClock(pd.DatetimeIndex(["2020-01-02", "2020-01-01"]), "bad_order")


@pytest.mark.parametrize("order", [[0, 1, 1], [0., 1.], [True, False], [0, 0]])
def test_invalid_state_permutations_are_rejected(order):
    obs = frame([[1.]])
    with pytest.raises(ValueError, match="permutation"):
        forward_filter(model(), None, obs, SessionClock(obs.index, "synthetic"), state_order=order)
