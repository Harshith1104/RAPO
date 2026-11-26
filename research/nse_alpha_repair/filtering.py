"""Forward inference on an explicit admitted trading-session clock."""
from dataclasses import dataclass
import hashlib

import numpy as np
import pandas as pd
from scipy.special import logsumexp
from scipy.stats import multivariate_normal
from sklearn.preprocessing import StandardScaler

from . import ENGINE_VERSION


@dataclass(frozen=True)
class SessionClock:
    sessions: pd.DatetimeIndex
    source: str

    def __post_init__(self):
        index = pd.DatetimeIndex(self.sessions)
        if not self.source or index.empty or index.hasnans or index.has_duplicates or not index.is_monotonic_increasing:
            raise ValueError("a named, ordered, unique admitted session calendar is required")
        if not (index == index.normalize()).all():
            raise ValueError("daily HMM clock requires session dates, not intraday times")
        object.__setattr__(self, "sessions", index)

    @property
    def checksum(self):
        return hashlib.sha256((self.source + "|" + "|".join(map(str, self.sessions))).encode()).hexdigest()

    def next_session(self, date):
        location = self.sessions.get_loc(pd.Timestamp(date))
        return self.sessions[location + 1] if location + 1 < len(self.sessions) else pd.NaT


def validate_model(model):
    start = np.asarray(model.startprob_, dtype=float)
    transition = np.asarray(model.transmat_, dtype=float)
    means = np.asarray(model.means_, dtype=float)
    covariance = np.asarray(model.covars_, dtype=float)
    n = len(start)
    if start.ndim != 1 or n < 1 or means.ndim != 2 or means.shape[0] != n or transition.shape != (n, n):
        raise ValueError("inconsistent HMM dimensions")
    if covariance.ndim == 2 and covariance.shape == means.shape:
        covariance = np.asarray([np.diag(row) for row in covariance])
    if covariance.shape != (n, means.shape[1], means.shape[1]):
        raise ValueError("unsupported emission covariance dimensions")
    for values in [start, transition, means, covariance]:
        if not np.isfinite(values).all():
            raise ValueError("nonfinite HMM parameters")
    if (start < 0).any() or (transition < 0).any() or not np.isclose(start.sum(), 1) or not np.allclose(transition.sum(axis=1), 1):
        raise ValueError("invalid HMM probability parameters")
    for matrix in covariance:
        if not np.allclose(matrix, matrix.T) or np.linalg.eigvalsh(matrix).min() <= 0:
            raise ValueError("covariance must be symmetric positive definite")
    return start, transition, means, covariance


def normalize_probability(values, n):
    values = np.asarray(values, dtype=float)
    if values.shape != (n,) or not np.isfinite(values).all() or (values < 0).any() or not np.isclose(values.sum(), 1, atol=1e-8):
        raise ValueError("invalid posterior")
    return values / values.sum()


def forward_filter(model, scaler, observations, clock, *, terminal=None,
                   terminal_session=None, end=None, state_order=None):
    """Return filtered_t and forecast_(t+1) with partial Gaussian marginalization.

    Startprob is the distribution at the first training session (no preceding
    transition). A supplied terminal is a same-model posterior after the named
    previous session. Production refits obtain it via refilter_refit below.
    Dataset gaps are explicit missing emissions on the provided session clock;
    holidays absent from that clock do not consume transitions.
    """
    start, transition, means, covariances = validate_model(model)
    n, dimensions = means.shape
    frame = observations.copy()
    if frame.empty or frame.shape[1] != dimensions or frame.index.has_duplicates or not frame.index.is_monotonic_increasing:
        raise ValueError("ordered nonempty feature observations with correct dimensions required")
    if not frame.index.isin(clock.sessions).all():
        raise ValueError("observation on a non-admitted trading session")
    values = frame.to_numpy(dtype=float)
    if np.isinf(values).any():
        raise ValueError("infinite feature value")
    if scaler is None:
        center, scale = np.zeros(dimensions), np.ones(dimensions)
    else:
        center, scale = np.asarray(scaler.mean_), np.asarray(scaler.scale_)
        if center.shape != (dimensions,) or scale.shape != (dimensions,) or not np.isfinite(center).all() or not np.isfinite(scale).all() or (scale <= 0).any():
            raise ValueError("invalid training scaler")
    state_order = np.arange(n) if state_order is None else np.asarray(state_order)
    if state_order.shape != (n,) or state_order.dtype.kind not in "iu" or set(state_order.tolist()) != set(range(n)):
        raise ValueError("state alignment must be a permutation")
    if terminal is None:
        if terminal_session is not None:
            raise ValueError("terminal session requires a same-model posterior")
        posterior, beginning, first = start.copy(), frame.index.min(), True
    else:
        if terminal_session is None or pd.Timestamp(terminal_session) not in clock.sessions:
            raise ValueError("terminal posterior requires an admitted session timestamp")
        if frame.index.min() <= pd.Timestamp(terminal_session):
            raise ValueError("terminal observation must not be reused")
        posterior = normalize_probability(terminal, n)
        beginning, first = clock.next_session(terminal_session), False
    ending = pd.Timestamp(end) if end is not None else frame.index.max()
    if pd.isna(beginning) or ending not in clock.sessions or ending < beginning or frame.index.max() > ending:
        raise ValueError("invalid filtering boundary")
    sessions = clock.sessions[(clock.sessions >= beginning) & (clock.sessions <= ending)]
    aligned = frame.reindex(sessions)
    rows = []
    for date, observation in aligned.iterrows():
        prior = posterior.copy() if first else posterior @ transition
        first = False
        observed = observation.notna().to_numpy()
        if observed.any():
            x = (observation.to_numpy(dtype=float)[observed] - center[observed]) / scale[observed]
            log_emission = np.asarray([
                multivariate_normal.logpdf(x, mean=mu[observed], cov=cov[np.ix_(observed, observed)])
                for mu, cov in zip(means, covariances)
            ])
            with np.errstate(divide="ignore"):
                log_joint = np.log(prior) + log_emission
            normalizer = logsumexp(log_joint)
            if not np.isfinite(normalizer):
                raise ValueError("nonfinite emission update")
            posterior = np.exp(log_joint - normalizer)
        else:
            posterior = prior
        posterior = normalize_probability(posterior, n)
        prediction = normalize_probability(posterior @ transition, n)
        row = {"session": date, "information_through": date, "forecast_session": clock.next_session(date),
               "observed_features": int(observed.sum()), "dataset_gap": date not in frame.index,
               "emission_policy": "full" if observed.all() else "gaussian_marginal" if observed.any() else "transition_only"}
        row.update({f"filtered_{i}": posterior[state] for i, state in enumerate(state_order)})
        row.update({f"forecast_{i}": prediction[state] for i, state in enumerate(state_order)})
        rows.append(row)
    return pd.DataFrame(rows).set_index("session")


def filter_segment(model, scaler, segment, state_order, *, clock=None,
                   terminal=None, terminal_session=None):
    """Versioned compatibility surface for the original minimal regressions."""
    if clock is None:
        raise ValueError("explicit admitted session clock required")
    result = forward_filter(model, scaler, segment, clock, terminal=terminal,
                            terminal_session=terminal_session, state_order=state_order)
    output = result[[f"forecast_{i}" for i in range(model.n_components)]].rename(
        columns={f"forecast_{i}": f"p_state_{i}" for i in range(model.n_components)})
    output["feature_missing"] = result.observed_features < model.means_.shape[1]
    return output


def refilter_refit(model, scaler, training, evaluation, clock, *, model_version, state_order=None):
    """Replay training under newly fitted parameters; never transfer old states."""
    if training.empty or evaluation.empty or training.index.max() >= evaluation.index.min():
        raise ValueError("strictly separated historical training/evaluation required")
    n = len(model.startprob_)
    order = np.arange(n) if state_order is None else np.asarray(state_order)
    historical = forward_filter(model, scaler, training, clock)
    terminal = historical.iloc[-1][[f"filtered_{i}" for i in range(n)]].to_numpy(dtype=float)
    filtered = forward_filter(model, scaler, evaluation, clock, terminal=terminal,
                              terminal_session=training.index.max(), state_order=order)
    diagnostics = {"engine_version": ENGINE_VERSION, "model_version": model_version,
                   "train_start": str(training.index.min()), "train_end": str(training.index.max()),
                   "terminal_posterior_model_order": terminal.tolist(),
                   "next_session_probability_model_order": (terminal @ model.transmat_).tolist(),
                   "first_evaluation_session": str(filtered.index.min()),
                   "state_order": order.tolist(), "clock_source": clock.source,
                   "clock_sha256": clock.checksum, "uses_smoothing": False}
    return filtered, diagnostics


def fit_refit(model, training, evaluation, clock, *, model_version, risk_feature=0):
    """Fit a supplied Gaussian model on a complete contiguous training window.

    Missing training rows/features are rejected rather than silently compressing
    time for hmmlearn. Missing evaluation emissions are marginalized/propagated.
    This API is exercised only on synthetic fixtures in A3.4.1.
    """
    if training.empty or evaluation.empty or training.index.max() >= evaluation.index.min():
        raise ValueError("training must end before evaluation begins")
    expected = clock.sessions[(clock.sessions >= training.index.min()) & (clock.sessions <= training.index.max())]
    if not training.index.equals(expected) or not np.isfinite(training.to_numpy()).all():
        raise ValueError("fit requires complete contiguous training; no silent time compression")
    if not 0 <= risk_feature < training.shape[1]:
        raise ValueError("invalid training-only risk alignment feature")
    scaler = StandardScaler().fit(training)
    model.fit(scaler.transform(training))
    order = np.argsort(model.means_[:, risk_feature], kind="stable")
    result, diagnostics = refilter_refit(model, scaler, training, evaluation, clock,
                                        model_version=model_version, state_order=order)
    diagnostics["converged"] = bool(model.monitor_.converged)
    diagnostics["iterations"] = int(model.monitor_.iter)
    diagnostics["scaler_mean"] = scaler.mean_.tolist()
    diagnostics["scaler_scale"] = scaler.scale_.tolist()
    diagnostics["state_alignment_training_means"] = model.means_.tolist()
    return model, scaler, result, diagnostics
