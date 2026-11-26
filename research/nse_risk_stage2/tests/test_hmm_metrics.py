import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from research.nse_alpha_repair.filtering import SessionClock, forward_filter, refilter_refit
from research.nse_risk_stage2.core import targets
from research.nse_risk_stage2.hmm import complete_sequences, check_convergence, FitFailure, mixture_forecasts, state_moments
from research.nse_risk_stage2.metrics import comparison_family, paired_inference, primary_loss, reliability, scores


def configuration():
    return json.loads((Path(__file__).parents[1] / "protocol.json").read_text())


def fixture():
    idx = pd.bdate_range("2019-01-01", periods=400)
    x = pd.DataFrame({"a": np.zeros(400), "b": np.ones(400)}, index=idx)
    m = SimpleNamespace(startprob_=np.array([.4, .6]), transmat_=np.array([[.9, .1], [.2, .8]]), means_=np.array([[-1., 0.], [1., 0.]]), covars_=np.array([np.eye(2), np.eye(2)]))
    return idx, x, m, SessionClock(idx, "synthetic")


def test_missing_training_never_compresses_transitions():
    _, x, _, _ = fixture()
    x.iloc[10:12] = np.nan
    complete, lengths = complete_sequences(x)
    assert lengths == [10, 388]
    assert len(complete) == sum(lengths)
    assert not complete.isna().any().any()


def test_all_missing_training_fails():
    _, x, _, _ = fixture()
    with pytest.raises(FitFailure):
        complete_sequences(x * np.nan)


@pytest.mark.parametrize("converged,iteration,history", [(False, 3, [1., 2.]), (True, 200, [1., 2.]), (True, 3, [1., np.nan]), (True, 3, [2., 1.])])
def test_convergence_failures(converged, iteration, history):
    m = SimpleNamespace(monitor_=SimpleNamespace(converged=converged, iter=iteration, history=history))
    with pytest.raises(FitFailure):
        check_convergence(m, 200)


def test_valid_convergence():
    m = SimpleNamespace(monitor_=SimpleNamespace(converged=True, iter=3, history=[1., 1.001]))
    assert check_convergence(m, 200) == [1., 1.001]


def test_forward_missing_transition_and_partial():
    idx, x, m, clock = fixture()
    x.iloc[:3] = np.nan
    x.iloc[3, 1] = np.nan
    x.iloc[3, 0] = .2
    f = forward_filter(m, None, x.iloc[:4], clock)
    np.testing.assert_allclose(f.iloc[2][["forecast_0", "forecast_1"]].to_numpy(float), m.startprob_ @ np.linalg.matrix_power(m.transmat_, 3))
    assert f.iloc[3].emission_policy == "gaussian_marginal"
    np.testing.assert_allclose(f[["filtered_0", "filtered_1"]].sum(axis=1), 1)
    assert (f.information_through < f.forecast_session).all()


def test_state_switching_and_mixture_equivariance():
    _, x, m, clock = fixture()
    f = forward_filter(m, None, x.iloc[:4], clock)
    perm = [1, 0]
    switched = SimpleNamespace(startprob_=m.startprob_[perm], transmat_=m.transmat_[np.ix_(perm, perm)], means_=m.means_[perm], covars_=m.covars_[perm])
    g = forward_filter(switched, None, x.iloc[:4], clock, state_order=perm)
    np.testing.assert_allclose(f[["forecast_0", "forecast_1"]], g[["forecast_0", "forecast_1"]])
    q = np.array([[.2, .8]])
    moments = {"variance_1": np.array([.0001, .0004]), "event_1": np.array([.01, .2])}
    a = mixture_forecasts(q, moments)
    b = mixture_forecasts(q[:, perm], {k:v[perm] for k,v in moments.items()})
    for k in a:
        np.testing.assert_allclose(a[k], b[k])


def test_refit_replay_not_old_posterior_and_no_double_count():
    _, x, m, clock = fixture()
    train, test = x.iloc[:300], x.iloc[300:305]
    f, diag = refilter_refit(m, None, train, test, clock, model_version="new")
    whole = forward_filter(m, None, x.iloc[:305], clock)
    pd.testing.assert_frame_equal(f, whole.iloc[300:])
    assert not diag["uses_smoothing"]
    with pytest.raises(ValueError):
        refilter_refit(m, None, train, x.iloc[299:305], clock, model_version="bad")


def test_hmm_risk_moments_no_future_label_leakage():
    idx, x, m, clock = fixture()
    cfg = configuration()
    r = pd.Series(np.random.default_rng(2).normal(0, .01, len(idx)), index=idx)
    labels = targets(r, cfg)
    end = idx[299]
    f = forward_filter(m, None, x.iloc[:300], clock)
    a, details = state_moments(f, labels, end, 2, cfg)
    mutated = labels.copy()
    mutated.loc[mutated.index >= idx[300], ["variance_1", "variance_5", "event_1", "event_5"]] = 999
    b, _ = state_moments(f, mutated, end, 2, cfg)
    for key in a:
        np.testing.assert_equal(a[key], b[key])
        assert pd.Timestamp(details[key]["last_label_end"]) <= end


def test_invalid_probability_normalization():
    with pytest.raises(ValueError):
        mixture_forecasts([[.2, .2]], {"variance_1": [.01, .02]})


def test_units_no_annualized_variance_confusion():
    f = mixture_forecasts([[.25, .75]], {"variance_5": [.0001, .0004]})
    assert f["variance_5"][0] == pytest.approx(.000325)
    assert np.sqrt(252 * f["variance_5"])[0] == pytest.approx(.2861817604250837)


def test_brier_and_logscore():
    s = scores([0, 1], [.1, .7], event=True)
    assert s["primary_loss"] == pytest.approx(.05)
    assert s["events"] == 1 and s["true_positive"] == 1
    assert s["precision"] == 1 and s["recall"] == 1


def test_reliability_exact_and_empty_bins():
    bins = reliability([0, 1, 1], [.15, .15, 1.])
    assert bins[0]["n"] == 2 and bins[0]["event_rate"] == .5
    assert bins[1]["bin"] == 9 and bins[1]["events"] == 1
    assert sum(b["n"] for b in bins) == 3


def test_qlike_proper_expected_optimum():
    y = np.array([.0001, .0003])
    assert primary_loss(y, [.0002]*2).mean() < primary_loss(y, [.0004]*2).mean()


def test_registry_integrity():
    cfg = configuration()
    family = comparison_family(cfg["models"])
    assert len(family) == len(set(family)) == cfg["comparison_family_size"]
    with pytest.raises(ValueError):
        comparison_family(cfg["models"] + ["posthoc"])


def test_block_inference_deterministic():
    cfg = configuration()
    idx = pd.bdate_range("2021-01-01", "2022-12-31")
    difference = pd.Series(np.random.default_rng(3).normal(-.1, .01, len(idx)), index=idx)
    difference.iloc[30] = np.nan
    a = paired_inference(difference, cfg)
    assert a == paired_inference(difference, cfg)
    assert a["block_ci_high"] < 0


def test_report_mask_readonly_pandas_and_matching_boundaries():
    from research.nse_risk_stage2.reporting import eligible_prediction_mask
    cfg = configuration()
    idx = pd.bdate_range("2021-01-01", "2021-12-31")
    y = targets(pd.Series(.001, index=idx), cfg)
    prediction = pd.DataFrame(index=idx)
    mask = eligible_prediction_mask(prediction, y, cfg, "event_5")
    assert mask.sum() == len(idx) - 5
    assert not mask[-5:].any()
