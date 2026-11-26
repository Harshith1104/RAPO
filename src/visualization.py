import os
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def ensure_output_folder():
    os.makedirs("outputs", exist_ok=True)


def plot_regime_probabilities(result, labels, title, filename):
    ensure_output_folder()

    plt.figure(figsize=(14, 6))

    for state, label in labels.items():
        plt.plot(
            result.index,
            result[f"state_{state}_prob"],
            label=f"{label} Probability"
        )

    plt.title(title)
    plt.xlabel("Date")
    plt.ylabel("Probability")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(f"outputs/{filename}", dpi=300)
    plt.show()


def plot_weights(weights, title, filename):
    ensure_output_folder()

    plt.figure(figsize=(14, 6))

    plt.plot(
        weights.index,
        weights["NIFTYBEES_weight"],
        label="NIFTYBEES Weight"
    )

    plt.plot(
        weights.index,
        weights["GOLDBEES_weight"],
        label="GOLDBEES Weight"
    )

    plt.title(title)
    plt.xlabel("Date")
    plt.ylabel("Portfolio Weight")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(f"outputs/{filename}", dpi=300)
    plt.show()


def plot_strategy_comparison(cum_2, cum_3, benchmarks, filename):
    ensure_output_folder()

    common_index = (
        cum_2.index
        .intersection(cum_3.index)
        .intersection(benchmarks.index)
    )

    plt.figure(figsize=(14, 6))

    plt.plot(
        common_index,
        cum_2.loc[common_index],
        label="2-State Confidence HMM"
    )

    plt.plot(
        common_index,
        cum_3.loc[common_index],
        label="3-State Confidence HMM"
    )

    plt.plot(
        common_index,
        benchmarks.loc[common_index, "Static 50-50"],
        label="Static 50-50"
    )

    plt.plot(
        common_index,
        benchmarks.loc[common_index, "NIFTY Buy & Hold"],
        label="NIFTY Buy & Hold"
    )

    plt.plot(
        common_index,
        benchmarks.loc[common_index, "GOLD Buy & Hold"],
        label="GOLD Buy & Hold"
    )

    plt.title("Portfolio Performance Comparison")
    plt.xlabel("Date")
    plt.ylabel("Growth of 1")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.tight_layout()
    plt.savefig(f"outputs/{filename}", dpi=300)
    plt.show()


def clean_plot_price_series(price_series, threshold=0.20):
    price_series = price_series.astype(float).dropna()

    returns = np.log(price_series / price_series.shift(1))
    next_returns = returns.shift(-1)
    rolling_median = price_series.rolling(window=21, center=True).median()
    price_ratio = price_series / rolling_median

    one_day_spike = (
        (returns.abs() > threshold)
        & (next_returns.abs() > threshold)
        & (np.sign(returns) != np.sign(next_returns))
    )

    bad_price_level = (
        price_series.le(0)
        | price_ratio.lt(0.50)
        | price_ratio.gt(2.00)
    )

    return price_series.mask(one_day_spike | bad_price_level).dropna()


def plot_hmm_regime_price(prices, result, labels, title, filename, price_column):
    ensure_output_folder()

    if isinstance(prices, pd.Series):
        price_series = prices.rename("price")
        ylabel = "Adjusted Close"
    else:
        price_series = prices[price_column].rename("price")
        ylabel = f"{price_column} Adjusted Close"

    price_series = clean_plot_price_series(price_series)

    plot_df = result[["state"]].join(price_series, how="inner").dropna()

    if plot_df.empty:
        print(f"No aligned data available for {title}")
        return

    colors = {
        "Bull": "green",
        "Bear": "blue",
        "Crisis": "gold"
    }

    fig, ax = plt.subplots(figsize=(15, 6))
    ax.plot(
        plot_df.index,
        plot_df["price"],
        color="black",
        linewidth=1.2,
        label="Price"
    )

    for state, label in labels.items():
        state_mask = plot_df["state"] == state

        ax.scatter(
            plot_df.index[state_mask],
            plot_df.loc[state_mask, "price"],
            label=label,
            s=14,
            color=colors.get(label, "gray"),
            alpha=0.85
        )

    ax.set_title(title)
    ax.set_xlabel("Date")
    ax.set_ylabel(ylabel)
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    plt.savefig(f"outputs/{filename}", dpi=300)
    plt.show()


def get_regime_color(label):
    colors = {
        "Bull": "green",
        "Bear": "blue",
        "Crisis": "gold"
    }

    return colors.get(label, "gray")


def build_probability_frame(result, labels):
    probabilities = {}

    for state, label in labels.items():
        probabilities[label] = result[f"state_{state}_prob"]

    return pd.DataFrame(probabilities, index=result.index).dropna()


def plot_regime_probability_area(result, labels, title, filename):
    ensure_output_folder()

    probability_df = build_probability_frame(result, labels)
    regime_labels = list(probability_df.columns)

    fig, ax = plt.subplots(figsize=(15, 6))
    ax.stackplot(
        probability_df.index,
        [probability_df[label] for label in regime_labels],
        labels=regime_labels,
        colors=[get_regime_color(label) for label in regime_labels],
        alpha=0.80
    )

    ax.set_title(title)
    ax.set_xlabel("Date")
    ax.set_ylabel("State Probability")
    ax.set_ylim(0, 1)
    ax.legend(loc="upper left")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    plt.savefig(f"outputs/{filename}", dpi=300)
    plt.show()


def plot_regime_confidence(result, labels, title, filename, threshold=None):
    ensure_output_folder()

    probability_df = build_probability_frame(result, labels)
    confidence = probability_df.max(axis=1)
    dominant_regime = probability_df.idxmax(axis=1)

    fig, ax = plt.subplots(figsize=(15, 5))
    ax.plot(
        confidence.index,
        confidence,
        color="black",
        linewidth=1.1,
        label="Model Confidence"
    )

    for label in probability_df.columns:
        regime_mask = dominant_regime == label

        ax.scatter(
            confidence.index[regime_mask],
            confidence.loc[regime_mask],
            s=13,
            color=get_regime_color(label),
            alpha=0.85,
            label=f"{label} Dominant"
        )

    if threshold is not None:
        ax.axhline(
            threshold,
            color="gray",
            linestyle="--",
            linewidth=1,
            label=f"Confidence Threshold ({threshold:.2f})"
        )

    ax.set_title(title)
    ax.set_xlabel("Date")
    ax.set_ylabel("Max State Probability")
    ax.set_ylim(0, 1.02)
    ax.legend(loc="lower left")
    ax.grid(alpha=0.25)
    fig.tight_layout()
    plt.savefig(f"outputs/{filename}", dpi=300)
    plt.show()
