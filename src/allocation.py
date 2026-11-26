# ============================================================
# ALLOCATION MODULE
# Regime-Adaptive Markowitz Portfolio Optimization
# ============================================================

import numpy as np
import pandas as pd
from scipy.optimize import minimize

from src.config import (
    CONFIDENCE_THRESHOLD_2_STATE,
    CONFIDENCE_THRESHOLD_3_STATE,
    NO_TRADE_BAND,
    RISK_AVERSION,
    MIN_WEIGHT,
    MAX_WEIGHT,
    MIN_REGIME_OBSERVATIONS,
    TRADING_DAYS,
)


# ============================================================
# STATE HELPERS
# ============================================================

def get_state_series(result):
    for column in ["state", "hidden_state", "regime", "predicted_state"]:
        if column in result.columns:
            return result[column]
    raise ValueError(
        "HMM result must contain one of: "
        "'state', 'hidden_state', 'regime', 'predicted_state'."
    )


def identify_states(labels, n_states):
    found = {}

    for state, label in labels.items():
        name = str(label).strip().lower()

        if name == "bull":
            found["Bull"] = state
        elif name == "bear":
            found["Bear"] = state
        elif name == "crisis":
            found["Crisis"] = state

    required = ["Bull", "Bear"] if n_states == 2 else ["Bull", "Bear", "Crisis"]

    missing = [x for x in required if x not in found]
    if missing:
        raise ValueError(
            f"Could not identify required states: {missing}. Labels={labels}"
        )

    return found


# ============================================================
# REGIME STATISTICS
# ============================================================

def calculate_regime_statistics(asset_returns, states, state_number):
    common_index = asset_returns.index.intersection(states.index)

    aligned_returns = asset_returns.loc[common_index].dropna()
    aligned_states = states.loc[aligned_returns.index]

    regime_returns = aligned_returns.loc[
        aligned_states == state_number
    ].dropna()

    print(
        f"State {state_number}: "
        f"{len(regime_returns)} observations"
    )

    if len(regime_returns) < MIN_REGIME_OBSERVATIONS:
        print(
            f"Warning: State {state_number} has too few observations. "
            "Using overall statistics as fallback."
        )
        regime_returns = aligned_returns

    expected_returns = (
        regime_returns.mean() * TRADING_DAYS
    )

    covariance = (
        regime_returns.cov() * TRADING_DAYS
    )

    covariance = covariance.replace(
        [np.inf, -np.inf], np.nan
    ).fillna(0)

    covariance = (
        covariance.values
        + np.eye(len(covariance)) * 1e-8
    )

    covariance = pd.DataFrame(
        covariance,
        index=asset_returns.columns,
        columns=asset_returns.columns
    )

    return expected_returns, covariance


def calculate_regime_return_moments(asset_returns, states, n_states):
    """Training-only daily return moments for every numerical HMM state.

    Sparse states fall back to the training-window unconditional moments.  The
    returned arrays are ordered by the HMM's numerical state ids, which makes
    them directly compatible with ``model.transmat_`` and filtered posteriors.
    """
    common = asset_returns.index.intersection(states.index)
    returns = asset_returns.loc[common].dropna()
    state_values = states.loc[returns.index].astype(int)
    if returns.empty:
        raise ValueError("No aligned training returns for regime moments.")
    fallback_mu = returns.mean().to_numpy(dtype=float)
    fallback_cov = returns.cov().to_numpy(dtype=float)
    means, covariances, counts = [], [], []
    for state_id in range(n_states):
        sample = returns.loc[state_values == state_id]
        counts.append(len(sample))
        if len(sample) < MIN_REGIME_OBSERVATIONS:
            mu, cov = fallback_mu, fallback_cov
        else:
            mu = sample.mean().to_numpy(dtype=float)
            cov = sample.cov().to_numpy(dtype=float)
        means.append(mu)
        covariances.append(np.nan_to_num(cov, nan=0.0, posinf=0.0, neginf=0.0))
    return np.asarray(means), np.asarray(covariances), np.asarray(counts)


def predict_next_state_probabilities(filtered_probabilities, transition_matrix):
    """Return P(S[t+1] | observations through t) with strict validation."""
    posterior = np.asarray(filtered_probabilities, dtype=float)
    transition = np.asarray(transition_matrix, dtype=float)
    if posterior.ndim != 1 or transition.shape != (posterior.size, posterior.size):
        raise ValueError("Posterior and transition-matrix dimensions do not match.")
    if (posterior < 0).any() or (transition < 0).any():
        raise ValueError("HMM probabilities cannot be negative.")
    if not np.isclose(posterior.sum(), 1.0, atol=1e-7):
        raise ValueError("Filtered state probabilities must sum to one.")
    if not np.allclose(transition.sum(axis=1), 1.0, atol=1e-7):
        raise ValueError("Every transition-matrix row must sum to one.")
    predicted = posterior @ transition
    if not np.isfinite(predicted).all() or predicted.sum() <= 0:
        raise ValueError("Invalid next-state probability calculation.")
    return predicted / predicted.sum()


def predictive_return_moments(next_state_probabilities, state_means, state_covariances):
    """Mixture mean/covariance via the law of total covariance (daily units)."""
    p = np.asarray(next_state_probabilities, dtype=float)
    means = np.asarray(state_means, dtype=float)
    covs = np.asarray(state_covariances, dtype=float)
    if means.shape[0] != p.size or covs.shape[0] != p.size:
        raise ValueError("State moment arrays do not match probability vector.")
    mixture_mean = p @ means
    mixture_cov = np.zeros_like(covs[0], dtype=float)
    for probability, mean, covariance in zip(p, means, covs):
        delta = mean - mixture_mean
        mixture_cov += probability * (covariance + np.outer(delta, delta))
    mixture_cov = (mixture_cov + mixture_cov.T) / 2
    return mixture_mean, mixture_cov


def predictive_markowitz_weights(filtered_probabilities, transition_matrix,
                                  state_means, state_covariances,
                                  confidence_threshold):
    """One-day-ahead conditional expectation followed by constrained MVO."""
    next_probabilities = predict_next_state_probabilities(
        filtered_probabilities, transition_matrix
    )
    daily_mu, daily_cov = predictive_return_moments(
        next_probabilities, state_means, state_covariances
    )
    raw = markowitz_optimize(daily_mu * TRADING_DAYS,
                             daily_cov * TRADING_DAYS)
    final = confidence_adjustment(raw, float(next_probabilities.max()),
                                  confidence_threshold)
    return final, next_probabilities, daily_mu


# ============================================================
# MARKOWITZ OPTIMIZATION
# ============================================================

def markowitz_optimize(expected_returns, covariance):
    expected_returns = np.asarray(
        expected_returns, dtype=float
    )

    covariance = np.asarray(
        covariance, dtype=float
    )

    n_assets = len(expected_returns)

    expected_returns = np.nan_to_num(
        expected_returns,
        nan=0.0,
        posinf=0.0,
        neginf=0.0
    )

    covariance = np.nan_to_num(
        covariance,
        nan=0.0,
        posinf=0.0,
        neginf=0.0
    )

    covariance = (
        covariance + covariance.T
    ) / 2

    covariance += np.eye(n_assets) * 1e-8

    def objective(weights):
        portfolio_return = np.dot(
            weights,
            expected_returns
        )

        portfolio_variance = (
            weights @ covariance @ weights
        )

        utility = (
            portfolio_return
            - RISK_AVERSION * portfolio_variance
        )

        return -utility

    constraints = [
        {
            "type": "eq",
            "fun": lambda w: np.sum(w) - 1
        }
    ]

    bounds = [
        (MIN_WEIGHT, MAX_WEIGHT)
        for _ in range(n_assets)
    ]

    initial_weights = (
        np.ones(n_assets) / n_assets
    )

    try:
        result = minimize(
            objective,
            initial_weights,
            method="SLSQP",
            bounds=bounds,
            constraints=constraints,
            options={"maxiter": 1000}
        )

        if result.success:
            weights = result.x
        else:
            print(
                "Warning: Markowitz optimizer did not converge. "
                "Using equal weights."
            )
            weights = initial_weights

    except Exception as exc:
        print(
            "Warning: Markowitz optimization failed:",
            exc
        )
        weights = initial_weights

    weights = np.clip(
        weights,
        MIN_WEIGHT,
        MAX_WEIGHT
    )

    total = weights.sum()

    if total <= 0:
        return initial_weights

    return weights / total


# ============================================================
# HISTORICAL REGIME-SPECIFIC MVO PORTFOLIOS
# ============================================================

def calculate_regime_mvo_weights(
    result,
    labels,
    asset_returns,
    n_states
):
    """
    Estimate one Markowitz portfolio for each HMM regime
    using historical returns assigned to that regime.
    """

    states = get_state_series(result)

    common_index = (
        asset_returns.index
        .intersection(states.index)
    )

    aligned_returns = asset_returns.loc[
        common_index
    ].dropna()

    aligned_states = states.loc[
        aligned_returns.index
    ]

    regime_ids = identify_states(
        labels,
        n_states
    )

    regime_weights = {}

    for regime_name, state_number in regime_ids.items():

        mu, cov = calculate_regime_statistics(
            aligned_returns,
            aligned_states,
            state_number
        )

        weights = markowitz_optimize(
            mu.values,
            cov.values
        )

        regime_weights[regime_name] = weights

        print(
            f"{regime_name} MVO -> "
            f"NIFTYBEES={weights[0]:.2%}, "
            f"GOLDBEES={weights[1]:.2%}"
        )

    return regime_weights


# ============================================================
# CONFIDENCE ADJUSTMENT
# ============================================================

def confidence_adjustment(
    raw_weights,
    confidence,
    threshold
):
    neutral = np.array([0.50, 0.50])

    raw_weights = np.asarray(
        raw_weights,
        dtype=float
    )

    if confidence < threshold:
        return neutral

    strength = (
        (confidence - threshold)
        / (1 - threshold)
    )

    strength = np.clip(
        strength,
        0,
        1
    )

    adjusted = (
        neutral
        + strength
        * (raw_weights - neutral)
    )

    adjusted = np.clip(
        adjusted,
        0,
        1
    )

    total = adjusted.sum()

    if total <= 0:
        return neutral

    return adjusted / total


# ============================================================
# NO-TRADE BAND
# ============================================================

def apply_no_trade_band(weights_df):
    stable_weights = weights_df.copy()

    for i in range(1, len(stable_weights)):

        previous = (
            stable_weights.iloc[i - 1].values
        )

        current = (
            stable_weights.iloc[i].values
        )

        turnover = np.abs(
            current - previous
        ).sum()

        if turnover < NO_TRADE_BAND:
            stable_weights.iloc[i] = previous

    return stable_weights


# ============================================================
# HISTORICAL 2-STATE ALLOCATION
# ============================================================

def build_2_state_weights(
    result,
    labels,
    asset_returns
):
    """
    Historical allocation:
    regime-specific MVO + HMM probabilities + confidence adjustment.
    """

    regime_weights = calculate_regime_mvo_weights(
        result,
        labels,
        asset_returns,
        n_states=2
    )

    bull_weights = regime_weights["Bull"]
    bear_weights = regime_weights["Bear"]

    common_index = (
        asset_returns.index
        .intersection(result.index)
    )

    result = result.loc[common_index]

    state_ids = identify_states(
        labels,
        2
    )

    bull_prob = result[
        f"state_{state_ids['Bull']}_prob"
    ]

    bear_prob = result[
        f"state_{state_ids['Bear']}_prob"
    ]

    weights = []

    for date in common_index:

        p_bull = float(
            bull_prob.loc[date]
        )

        p_bear = float(
            bear_prob.loc[date]
        )

        raw_weights = (
            p_bull * bull_weights
            + p_bear * bear_weights
        )

        confidence = max(
            p_bull,
            p_bear
        )

        final_weights = confidence_adjustment(
            raw_weights,
            confidence,
            CONFIDENCE_THRESHOLD_2_STATE
        )

        weights.append(final_weights)

    weights_df = pd.DataFrame(
        weights,
        index=common_index,
        columns=[
            "NIFTYBEES_weight",
            "GOLDBEES_weight"
        ]
    )

    return apply_no_trade_band(
        weights_df
    )


# ============================================================
# HISTORICAL 3-STATE ALLOCATION
# ============================================================

def build_3_state_weights(
    result,
    labels,
    asset_returns
):
    """
    Historical allocation:
    Bull/Bear/Crisis MVO + HMM probabilities
    + confidence adjustment.
    """

    regime_weights = calculate_regime_mvo_weights(
        result,
        labels,
        asset_returns,
        n_states=3
    )

    bull_weights = regime_weights["Bull"]
    bear_weights = regime_weights["Bear"]
    crisis_weights = regime_weights["Crisis"]

    common_index = (
        asset_returns.index
        .intersection(result.index)
    )

    result = result.loc[common_index]

    state_ids = identify_states(
        labels,
        3
    )

    bull_prob = result[
        f"state_{state_ids['Bull']}_prob"
    ]

    bear_prob = result[
        f"state_{state_ids['Bear']}_prob"
    ]

    crisis_prob = result[
        f"state_{state_ids['Crisis']}_prob"
    ]

    weights = []

    for date in common_index:

        p_bull = float(
            bull_prob.loc[date]
        )

        p_bear = float(
            bear_prob.loc[date]
        )

        p_crisis = float(
            crisis_prob.loc[date]
        )

        raw_weights = (
            p_bull * bull_weights
            + p_bear * bear_weights
            + p_crisis * crisis_weights
        )

        confidence = max(
            p_bull,
            p_bear,
            p_crisis
        )

        final_weights = confidence_adjustment(
            raw_weights,
            confidence,
            CONFIDENCE_THRESHOLD_3_STATE
        )

        weights.append(final_weights)

    weights_df = pd.DataFrame(
        weights,
        index=common_index,
        columns=[
            "NIFTYBEES_weight",
            "GOLDBEES_weight"
        ]
    )

    return apply_no_trade_band(
        weights_df
    )


# ============================================================
# FUTURE 2-STATE ALLOCATION
# ============================================================

def build_future_2_state_weights(
    future_forecast,
    labels,
    regime_weights
):
    """
    Apply historical regime-specific MVO portfolios
    to future HMM regime probabilities.

    IMPORTANT:
    Future dates do not have historical HMM states, so
    historical regime statistics are NOT recalculated here.
    """

    state_ids = identify_states(
        labels,
        2
    )

    bull_weights = regime_weights["Bull"]
    bear_weights = regime_weights["Bear"]

    weights = []

    for _, row in future_forecast.iterrows():

        p_bull = float(
            row[f"state_{state_ids['Bull']}_prob"]
        )

        p_bear = float(
            row[f"state_{state_ids['Bear']}_prob"]
        )

        raw_weights = (
            p_bull * bull_weights
            + p_bear * bear_weights
        )

        confidence = max(
            p_bull,
            p_bear
        )

        final_weights = confidence_adjustment(
            raw_weights,
            confidence,
            CONFIDENCE_THRESHOLD_2_STATE
        )

        weights.append(
            final_weights
        )

    weights_df = pd.DataFrame(
        weights,
        index=future_forecast.index,
        columns=[
            "NIFTYBEES_weight",
            "GOLDBEES_weight"
        ]
    )

    return apply_no_trade_band(
        weights_df
    )


# ============================================================
# FUTURE 3-STATE ALLOCATION
# ============================================================

def build_future_3_state_weights(
    future_forecast,
    labels,
    regime_weights
):
    """
    Apply historical Bull/Bear/Crisis MVO portfolios
    to future HMM regime probabilities.
    """

    state_ids = identify_states(
        labels,
        3
    )

    bull_weights = regime_weights["Bull"]
    bear_weights = regime_weights["Bear"]
    crisis_weights = regime_weights["Crisis"]

    weights = []

    for _, row in future_forecast.iterrows():

        p_bull = float(
            row[f"state_{state_ids['Bull']}_prob"]
        )

        p_bear = float(
            row[f"state_{state_ids['Bear']}_prob"]
        )

        p_crisis = float(
            row[f"state_{state_ids['Crisis']}_prob"]
        )

        raw_weights = (
            p_bull * bull_weights
            + p_bear * bear_weights
            + p_crisis * crisis_weights
        )

        confidence = max(
            p_bull,
            p_bear,
            p_crisis
        )

        final_weights = confidence_adjustment(
            raw_weights,
            confidence,
            CONFIDENCE_THRESHOLD_3_STATE
        )

        weights.append(
            final_weights
        )

    weights_df = pd.DataFrame(
        weights,
        index=future_forecast.index,
        columns=[
            "NIFTYBEES_weight",
            "GOLDBEES_weight"
        ]
    )

    return apply_no_trade_band(
        weights_df
    )
