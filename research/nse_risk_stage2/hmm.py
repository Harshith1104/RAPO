import warnings

import numpy as np
import pandas as pd
from hmmlearn.hmm import GaussianHMM
from sklearn.preprocessing import StandardScaler

from research.nse_alpha_repair.filtering import SessionClock, forward_filter, refilter_refit
from .core import training_mask, validate_forecast


class FitFailure(RuntimeError):
    pass


def complete_sequences(training):
    """Separate complete runs: never invent transitions across missing sessions.

    EM uses independent observed runs. Refiltering subsequently uses every real
    session, including marginal/transition-only emissions. This is explicitly
    not an exact missing-data EM likelihood.
    """
    good = np.isfinite(training.to_numpy()).all(axis=1)
    ids = np.flatnonzero(good)
    runs = np.split(ids, np.flatnonzero(np.diff(ids) != 1) + 1)
    runs = [r for r in runs if len(r) >= 2]
    if not runs:
        raise FitFailure("no complete contiguous training runs")
    rows = np.concatenate(runs)
    return training.iloc[rows], [len(r) for r in runs]


def check_convergence(model, max_iterations):
    history = list(model.monitor_.history)
    if (not model.monitor_.converged or model.monitor_.iter >= max_iterations or
            not history or not np.isfinite(history).all() or
            (len(history) >= 2 and history[-1] - history[-2] < -1e-3)):
        raise FitFailure(f"nonconverged/nonmonotone numerical fit: iterations={model.monitor_.iter}, history={history[-2:]}")
    return history


def state_moments(filtered, label, train_end, states, config):
    result, details = {}, {}
    # State at FIRST future session; the full outcome must finish in training.
    weights = filtered[[f"filtered_{s}" for s in range(states)]].shift(-1)
    for h in (1, 5):
        for kind in ("variance", "event"):
            name = f"{kind}_{h}"
            ok = training_mask(label.index, label, train_end, h) & label[name].notna()
            w = weights.reindex(label.index).loc[ok]
            valid = w.notna().all(axis=1)
            w = w.loc[valid].to_numpy()
            y = label.loc[ok, name].loc[valid].to_numpy()
            if len(y) < 100:
                raise FitFailure("insufficient completed state-risk labels")
            mass = w.sum(axis=0)
            prior = config["hmm_state_moment_prior_observations"]
            result[name] = (w.T @ y + prior * y.mean()) / (mass + prior)
            details[name] = {"state_estimates": result[name].tolist(), "soft_mass": mass.tolist(), "completed_label_count": len(y), "last_label_end": str(label.loc[ok].loc[valid, f"end_{h}"].max()), "prior_observations_per_state": prior}
    return result, details


def mixture_forecasts(probabilities, moments):
    q = np.asarray(probabilities, float)
    if not np.isfinite(q).all() or (q < 0).any() or not np.allclose(q.sum(axis=1), 1):
        raise ValueError("invalid forecast state probabilities")
    result = {}
    for name, values in moments.items():
        forecast = q @ np.asarray(values)
        validate_forecast(forecast, event=name.startswith("event"))
        result[name] = forecast
    return result


def fit_forecast(x, label, year, states, config):
    clock = SessionClock(x.index, "qualified_NSE_calendar_plus_documented_special_sessions")
    train_end = pd.Timestamp(f"{year - 1}-12-31")
    train = x.loc[x.index <= train_end]
    evaluate = x.loc[x.index.year == year]
    complete, lengths = complete_sequences(train)
    scaler = StandardScaler().fit(complete)
    model = GaussianHMM(n_components=states, covariance_type=config["hmm_covariance"], n_iter=config["hmm_iterations"], tol=config["hmm_tolerance"], min_covar=1e-3, random_state=config["seed"])
    with warnings.catch_warnings(record=True) as caught:
        model.fit(scaler.transform(complete), lengths=lengths)
    history = check_convergence(model, config["hmm_iterations"])
    order = np.argsort(model.means_[:, 1], kind="stable")
    filtered = forward_filter(model, scaler, train, clock, state_order=order)
    evaluated, refit = refilter_refit(model, scaler, train, evaluate, clock, model_version=f"H{states-1}:{year}", state_order=order)
    moments, moment_details = state_moments(filtered, label, train_end, states, config)
    q = evaluated[[f"forecast_{s}" for s in range(states)]].to_numpy()
    f = pd.DataFrame(mixture_forecasts(q, moments), index=evaluate.index)
    p = evaluated[[f"filtered_{s}" for s in range(states)]].to_numpy()
    f["entropy"] = -(p * np.log(p.clip(1e-300))).sum(axis=1) / np.log(states)
    f["high_risk_probability"] = q[:, -1]
    f["fallback"] = False
    transition = model.transmat_[np.ix_(order, order)]
    diagnostic = {"fold": year, "states": states, "status": "CONVERGED", "iterations": model.monitor_.iter, "log_likelihood_history": history, "complete_sequence_lengths": lengths, "fitted_observations": len(complete), "training_sessions": len(train), "training_missing_feature_rows": int(train.isna().any(axis=1).sum()), "scaler_mean": scaler.mean_.tolist(), "scaler_scale": scaler.scale_.tolist(), "state_order": order.tolist(), "state_means_standardized": model.means_[order].tolist(), "state_covariances_standardized": model.covars_[order].tolist(), "startprob": model.startprob_[order].tolist(), "transition": transition.tolist(), "state_expected_duration_sessions": (1 / (1 - transition.diagonal())).tolist(), "refit": refit, "moments": moment_details, "warnings": [str(w.message) for w in caught]}
    return f, evaluated, diagnostic
