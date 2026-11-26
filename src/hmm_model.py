import pandas as pd
import numpy as np
from hmmlearn.hmm import GaussianHMM
from sklearn.preprocessing import StandardScaler

from src.config import RANDOM_STATE


def train_hmm(features, n_states, n_initializations=10, max_iterations=1000):
    features = features.copy()
    training_columns = [
        "log_return",
        "rolling_vol",
        "trend"
    ]
    training_columns = [
        column for column in training_columns
        if column in features.columns
    ]
    result_columns = list(
        dict.fromkeys(training_columns + ["drawdown"])
    )
    result_columns = [
        column for column in result_columns
        if column in features.columns
    ]
    features = features[result_columns].dropna()

    if features.empty:
        raise ValueError("No valid feature data available for HMM training.")

    scaler = StandardScaler()
    x = scaler.fit_transform(features[training_columns])

    best_model = None
    best_score = -np.inf

    for seed_offset in range(n_initializations):
        candidate = GaussianHMM(
            n_components=n_states,
            covariance_type="diag",
            n_iter=max_iterations,
            tol=1e-4,
            min_covar=1e-4,
            random_state=RANDOM_STATE + seed_offset
        )

        try:
            candidate.fit(x)
            score = candidate.score(x)
        except ValueError:
            continue

        if np.isfinite(score) and score > best_score:
            best_model = candidate
            best_score = score

    if best_model is None:
        raise ValueError("HMM training failed for all initializations.")

    hidden_states = best_model.predict(x)
    state_probs = best_model.predict_proba(x)

    result = features.copy()
    result["state"] = hidden_states

    for i in range(n_states):
        result[f"state_{i}_prob"] = state_probs[:, i]

    return best_model, result


def get_state_statistics(result):
    aggregations = {
        "count": ("log_return", "count"),
        "mean_return": ("log_return", "mean"),
        "volatility": ("log_return", "std"),
        "avg_rolling_vol": ("rolling_vol", "mean")
    }

    if "trend" in result.columns:
        aggregations["avg_trend"] = ("trend", "mean")

    if "drawdown" in result.columns:
        aggregations["avg_drawdown"] = ("drawdown", "mean")

    summary = result.groupby("state").agg(**aggregations).reset_index()

    return add_regime_scores(summary)


def normalized_rank(series, higher_is_better=True):
    ranks = series.rank(method="average", ascending=True)

    if len(ranks) == 1:
        return ranks * 0

    normalized = (ranks - 1) / (len(ranks) - 1)

    if higher_is_better:
        return normalized

    return 1 - normalized


def add_regime_scores(summary):
    scored = summary.copy()

    trend = (
        scored["avg_trend"]
        if "avg_trend" in scored.columns
        else scored["mean_return"]
    )
    drawdown = (
        scored["avg_drawdown"]
        if "avg_drawdown" in scored.columns
        else scored["mean_return"] * 0
    )

    scored["bull_score"] = (
        2 * normalized_rank(scored["mean_return"], higher_is_better=True)
        + 2 * normalized_rank(trend, higher_is_better=True)
        + normalized_rank(drawdown, higher_is_better=True)
        + normalized_rank(scored["avg_rolling_vol"], higher_is_better=False)
    )

    scored["crisis_score"] = (
        2 * normalized_rank(scored["avg_rolling_vol"], higher_is_better=True)
        + 2 * normalized_rank(drawdown, higher_is_better=False)
        + normalized_rank(trend, higher_is_better=False)
        + normalized_rank(scored["mean_return"], higher_is_better=False)
    )

    return scored


def label_2_state_model(summary):
    bull_state = int(summary.sort_values("bull_score").iloc[-1]["state"])
    bear_state = int(summary[summary["state"] != bull_state]["state"].iloc[0])

    return {
        bull_state: "Bull",
        bear_state: "Bear"
    }


def label_3_state_model(summary):
    crisis_state = int(summary.sort_values("crisis_score").iloc[-1]["state"])

    remaining = summary[summary["state"] != crisis_state]

    bull_state = int(remaining.sort_values("bull_score").iloc[-1]["state"])
    bear_state = int(remaining[remaining["state"] != bull_state]["state"].iloc[0])

    return {
        bull_state: "Bull",
        bear_state: "Bear",
        crisis_state: "Crisis"
    }


def print_hmm_report(model_name, model, result, labels):
    summary = get_state_statistics(result)
    summary["label"] = summary["state"].map(labels)

    display = summary.copy()
    display["mean_return"] = (display["mean_return"] * 100).round(4)
    display["volatility"] = (display["volatility"] * 100).round(4)
    display["avg_rolling_vol"] = (display["avg_rolling_vol"] * 100).round(4)

    report_columns = [
        "state",
        "label",
        "count",
        "mean_return",
        "volatility",
        "avg_rolling_vol"
    ]

    if "avg_trend" in display.columns:
        display["avg_trend"] = (display["avg_trend"] * 100).round(4)
        report_columns.append("avg_trend")

    if "avg_drawdown" in display.columns:
        display["avg_drawdown"] = (display["avg_drawdown"] * 100).round(2)
        report_columns.append("avg_drawdown")

    display["bull_score"] = display["bull_score"].round(3)
    display["crisis_score"] = display["crisis_score"].round(3)
    report_columns.extend(["bull_score", "crisis_score"])

    print("\n" + "=" * 90)
    print(model_name)
    print("=" * 90)

    print("\nState Statistics:")
    print(display[report_columns].to_string(index=False))

    ordered_states = list(labels.keys())
    ordered_labels = [labels[s] for s in ordered_states]

    transition_matrix = pd.DataFrame(
        model.transmat_[ordered_states][:, ordered_states],
        index=ordered_labels,
        columns=ordered_labels
    )

    print("\nTransition Matrix:")
    print(transition_matrix.round(4).to_string())

    return summary, transition_matrix
