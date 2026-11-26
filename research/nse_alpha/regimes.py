from __future__ import annotations

from dataclasses import dataclass
import warnings

import numpy as np
import pandas as pd
from hmmlearn.hmm import GaussianHMM
from scipy.special import logsumexp
from sklearn.preprocessing import StandardScaler


FEATURE_COLUMNS = (
    "nifty_return_lag1",
    "realized_vol_21_lag1",
    "vix_change_lag1",
    "market_momentum_63_lag1",
    "downside_vol_21_lag1",
)


@dataclass
class RegimeResult:
    probabilities: pd.DataFrame
    diagnostics: pd.DataFrame
    features: pd.DataFrame
    state_statistics: pd.DataFrame
    transition_matrices: pd.DataFrame
    model_kind: str
    no_smoothing: bool = True


def market_features(nifty: pd.Series, vix: pd.Series) -> pd.DataFrame:
    """Features known after the prior close; no backward filling is allowed."""
    nifty = nifty.sort_index().astype(float)
    vix = vix.sort_index().astype(float).reindex(nifty.index)
    returns = nifty.pct_change(fill_method=None)
    downside = returns.clip(upper=0)
    features = pd.DataFrame(index=nifty.index)
    features["nifty_return_lag1"] = returns.shift(1)
    features["realized_vol_21_lag1"] = returns.rolling(21, min_periods=21).std().shift(1)
    features["vix_change_lag1"] = vix.pct_change(fill_method=None).shift(1)
    features["market_momentum_63_lag1"] = nifty.pct_change(63, fill_method=None).shift(1)
    features["downside_vol_21_lag1"] = downside.rolling(21, min_periods=21).std().shift(1)
    return features.replace([np.inf, -np.inf], np.nan)


def _fit_best_hmm(x: np.ndarray, n_states: int, seed: int, initializations: int) -> tuple[GaussianHMM, float]:
    best_model: GaussianHMM | None = None
    best_score = -np.inf
    for offset in range(initializations):
        candidate = GaussianHMM(
            n_components=n_states,
            covariance_type="diag",
            n_iter=500,
            tol=1e-4,
            min_covar=1e-5,
            random_state=seed + offset,
        )
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            try:
                candidate.fit(x)
                score = float(candidate.score(x))
            except (ValueError, FloatingPointError):
                continue
        if np.isfinite(score) and score > best_score:
            best_model, best_score = candidate, score
    if best_model is None:
        raise RuntimeError("all HMM initializations failed")
    return best_model, best_score


def _risk_order(model: GaussianHMM, training: pd.DataFrame, scaler: StandardScaler) -> np.ndarray:
    """Training-only stable alignment from calm/bullish to defensive/crisis."""
    states = model.predict(scaler.transform(training))
    stats = []
    for state in range(model.n_components):
        sample = training.iloc[states == state]
        if sample.empty:
            risk = np.inf
        else:
            risk = (
                sample["realized_vol_21_lag1"].mean()
                + sample["downside_vol_21_lag1"].mean()
                - sample["nifty_return_lag1"].mean()
                - 0.25 * sample["market_momentum_63_lag1"].mean()
            )
        stats.append(risk)
    return np.argsort(np.asarray(stats), kind="stable")


def _log_emission(model: GaussianHMM, observation: np.ndarray) -> np.ndarray:
    means = np.asarray(model.means_)
    covars = np.asarray(model.covars_)
    if covars.ndim == 3:
        variances = np.diagonal(covars, axis1=1, axis2=2)
    else:
        variances = covars
    variances = np.maximum(variances, model.min_covar)
    delta = observation[None, :] - means
    return -0.5 * np.sum(np.log(2 * np.pi * variances) + delta * delta / variances, axis=1)


def _filter_segment(
    model: GaussianHMM,
    scaler: StandardScaler,
    segment: pd.DataFrame,
    state_order: np.ndarray,
) -> pd.DataFrame:
    """Forward recursion only; never calls predict_proba on a test sequence."""
    posterior = np.asarray(model.startprob_, dtype=float)
    rows = []
    for date, values in segment.iterrows():
        missing = bool(values.isna().any())
        if not missing:
            observation = scaler.transform(values.to_frame().T)[0]
            prior = posterior @ model.transmat_
            log_joint = np.log(np.maximum(prior, 1e-300)) + _log_emission(model, observation)
            posterior = np.exp(log_joint - logsumexp(log_joint))
        next_probability = posterior @ model.transmat_
        aligned = next_probability[state_order]
        aligned = aligned / aligned.sum()
        rows.append((date, *aligned, missing))
    columns = [f"p_state_{i}" for i in range(model.n_components)] + ["feature_missing"]
    return pd.DataFrame([row[1:] for row in rows], index=[row[0] for row in rows], columns=columns)


def expanding_hmm_probabilities(
    features: pd.DataFrame,
    *,
    n_states: int,
    min_train: int = 504,
    seed: int = 20250303,
    initializations: int = 4,
    first_prediction: str = "2019-01-01",
) -> RegimeResult:
    if n_states not in {2, 3}:
        raise ValueError("only two- and three-state models are supported")
    features = features.loc[:, FEATURE_COLUMNS].sort_index()
    probabilities, logs, state_rows, transition_rows = [], [], [], []
    years = sorted(set(features.loc[first_prediction:].index.year))
    for year in years:
        segment = features[features.index.year == year]
        if segment.empty:
            continue
        train = features[features.index < segment.index.min()].dropna()
        if len(train) < min_train:
            continue
        scaler = StandardScaler().fit(train)
        x_train = scaler.transform(train)
        try:
            model, score = _fit_best_hmm(x_train, n_states, seed + year, initializations)
            order = _risk_order(model, train, scaler)
            filtered = _filter_segment(model, scaler, segment, order)
            probabilities.append(filtered)
            converged = bool(model.monitor_.converged)
            iterations = int(model.monitor_.iter)
            for aligned_state, original_state in enumerate(order):
                assigned = model.predict(x_train) == original_state
                sample = train.loc[assigned]
                state_rows.append({
                    "refit_year": year,
                    "aligned_state": aligned_state,
                    "original_state": int(original_state),
                    "label": ("Calm/Bull" if aligned_state == 0 else
                              "Defensive/Crisis" if aligned_state == n_states - 1 else "Neutral"),
                    "observations": int(assigned.sum()),
                    "mean_nifty_return": float(sample["nifty_return_lag1"].mean()),
                    "mean_realized_vol": float(sample["realized_vol_21_lag1"].mean()),
                    "mean_vix_change": float(sample["vix_change_lag1"].mean()),
                })
            aligned_transition = model.transmat_[order][:, order]
            for i in range(n_states):
                for j in range(n_states):
                    transition_rows.append({
                        "refit_year": year, "from_state": i, "to_state": j,
                        "probability": float(aligned_transition[i, j]),
                    })
            logs.append({
                "refit_year": year,
                "train_start": str(train.index.min().date()),
                "train_end": str(train.index.max().date()),
                "train_observations": len(train),
                "score": score,
                "converged": converged,
                "iterations": iterations,
                "status": "ok" if converged else "not_converged",
                "state_order": ",".join(map(str, order)),
            })
        except Exception as exc:
            logs.append({
                "refit_year": year, "train_start": str(train.index.min().date()),
                "train_end": str(train.index.max().date()), "train_observations": len(train),
                "score": np.nan, "converged": False, "iterations": 0,
                "status": f"failed: {type(exc).__name__}: {exc}", "state_order": "",
            })
    if not probabilities:
        raise RuntimeError("no HMM segment had sufficient training history")
    result = pd.concat(probabilities).sort_index()
    return RegimeResult(
        probabilities=result,
        diagnostics=pd.DataFrame(logs),
        features=features,
        state_statistics=pd.DataFrame(state_rows),
        transition_matrices=pd.DataFrame(transition_rows),
        model_kind=f"gaussian_hmm_{n_states}_state",
    )


def expanding_volatility_regime(
    features: pd.DataFrame,
    *,
    first_prediction: str = "2019-01-01",
    min_train: int = 504,
) -> RegimeResult:
    features = features.loc[:, FEATURE_COLUMNS].sort_index()
    rows, logs = [], []
    for year in sorted(set(features.loc[first_prediction:].index.year)):
        segment = features[features.index.year == year]
        train = features[features.index < segment.index.min()].dropna()
        if len(train) < min_train:
            continue
        low, high = train["realized_vol_21_lag1"].quantile([1 / 3, 2 / 3])
        for date, value in segment["realized_vol_21_lag1"].items():
            probs = [0.0, 0.0, 0.0]
            if pd.isna(value):
                probs = [np.nan, np.nan, np.nan]
            else:
                probs[0 if value <= low else 2 if value > high else 1] = 1.0
            rows.append((date, *probs, pd.isna(value)))
        logs.append({
            "refit_year": year, "train_start": str(train.index.min().date()),
            "train_end": str(train.index.max().date()), "train_observations": len(train),
            "low_threshold": float(low), "high_threshold": float(high), "status": "ok",
        })
    probabilities = pd.DataFrame(
        [row[1:] for row in rows], index=[row[0] for row in rows],
        columns=["p_state_0", "p_state_1", "p_state_2", "feature_missing"],
    )
    return RegimeResult(
        probabilities=probabilities,
        diagnostics=pd.DataFrame(logs),
        features=features,
        state_statistics=pd.DataFrame(),
        transition_matrices=pd.DataFrame(),
        model_kind="expanding_volatility_terciles",
    )


def equity_exposure(probabilities: pd.DataFrame, exposures: tuple[float, ...]) -> pd.Series:
    columns = [f"p_state_{i}" for i in range(len(exposures))]
    aligned = probabilities.reindex(columns=columns)
    result = aligned.mul(np.asarray(exposures), axis=1).sum(axis=1, min_count=1)
    return result.clip(0, 1).rename("equity_exposure")
