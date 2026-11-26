import warnings
warnings.filterwarnings("ignore")

import os
import time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import yfinance as yf

from src.config import TICKERS, MARKET_TICKER, START_DATE, END_DATE
from src.features import prepare_features
from src.hmm_model import (
    train_hmm,
    get_state_statistics,
    label_2_state_model,
    label_3_state_model,
    print_hmm_report
)
from src.allocation import (
    build_2_state_weights,
    build_3_state_weights,
    calculate_regime_mvo_weights,
    build_future_2_state_weights,
    build_future_3_state_weights,
)
from src.visualization import ensure_output_folder


# ==================================================
# CONFIGURATION
# ==================================================

# Forecast the remaining calendar year after May 2026 training data.
FORECAST_START_DATE = "2026-06-01"
FORECAST_END_DATE = "2026-12-31"

INITIAL_PORTFOLIO_VALUE = 100
N_SIMULATIONS = 1000
N_PLAUSIBLE_PATHS_TO_PLOT = 30
RANDOM_SEED = 42

# Keep simulated paths realistic instead of widely dispersed.
# These settings dampen the regime volatility and drift used in Monte Carlo walks.
SIMULATION_VOL_SCALE = 0.55
SIMULATION_DRIFT_SCALE = 0.35
SIMULATION_RETURN_CAP = 0.05

PRICE_CACHE_PATH = "outputs/price_cache.csv"


# ==================================================
# SAFE PRICE DOWNLOAD WITH CACHE
# ==================================================

def safe_download_prices(max_retries=3, sleep_seconds=10):
    ensure_output_folder()

    if os.path.exists(PRICE_CACHE_PATH):
        print("\nLoading prices from local cache:", PRICE_CACHE_PATH)

        cached_prices = pd.read_csv(
            PRICE_CACHE_PATH,
            index_col=0,
            parse_dates=True
        )

        if not cached_prices.empty:
            last_cached_date = pd.to_datetime(cached_prices.index.max())
            configured_end = pd.to_datetime(END_DATE)
            print("Cached data last date:", last_cached_date.date())
            print("Configured end date:", configured_end.date())

            if last_cached_date >= configured_end:
                print("Cached data is current enough for the configured horizon.")
                print("Tickers:", list(cached_prices.columns))
                print("Total rows:", len(cached_prices))
                return cached_prices

            print("Cached data is stale. Refreshing from Yahoo Finance...")
            os.remove(PRICE_CACHE_PATH)

    print("\nNo valid local cache found.")
    print("Trying Yahoo Finance download...")

    for attempt in range(1, max_retries + 1):
        try:
            print(f"\nDownload attempt {attempt}/{max_retries}")

            data = yf.download(
                TICKERS,
                start=START_DATE,
                end=END_DATE,
                auto_adjust=True,
                progress=False,
                threads=False
            )

            if data.empty:
                print("Yahoo Finance returned empty data.")
                time.sleep(sleep_seconds)
                continue

            if isinstance(data.columns, pd.MultiIndex):
                if "Close" in data.columns.get_level_values(0):
                    prices = data["Close"]
                elif "Adj Close" in data.columns.get_level_values(0):
                    prices = data["Adj Close"]
                else:
                    raise ValueError("Could not find Close or Adj Close columns.")
            else:
                if "Close" in data.columns:
                    prices = data["Close"]
                elif "Adj Close" in data.columns:
                    prices = data["Adj Close"]
                else:
                    raise ValueError("Could not find Close or Adj Close columns.")

            if isinstance(prices, pd.Series):
                prices = prices.to_frame()

            prices = prices.dropna().sort_index()

            if prices.empty:
                print("Downloaded price data is empty after cleaning.")
                time.sleep(sleep_seconds)
                continue

            prices.to_csv(PRICE_CACHE_PATH)

            print("\nData downloaded and cached successfully")
            print("Tickers:", list(prices.columns))
            print("Total rows:", len(prices))

            return prices

        except Exception as e:
            print("Download failed:", e)
            time.sleep(sleep_seconds)

    raise RuntimeError(
        "\nCould not download price data from Yahoo Finance and no local cache exists.\n"
        "Reason: Yahoo Finance rate limit or internet issue.\n\n"
        "Fix:\n"
        "1. Run again after some time, OR\n"
        "2. Put price_cache.csv manually in outputs/ with columns:\n"
        "   NIFTYBEES.NS, GOLDBEES.NS\n"
    )


def download_comparison_prices(fallback_prices):
    comparison_start = pd.Timestamp("2026-03-01")
    comparison_end = pd.Timestamp.today().normalize() + pd.offsets.BDay(1)

    try:
        data = yf.download(
            TICKERS,
            start=comparison_start.strftime("%Y-%m-%d"),
            end=comparison_end.strftime("%Y-%m-%d"),
            auto_adjust=True,
            progress=False,
            threads=False
        )

        if isinstance(data.columns, pd.MultiIndex):
            prices = data["Close"] if "Close" in data.columns.get_level_values(0) else data["Adj Close"]
        else:
            prices = data["Close"] if "Close" in data.columns else data["Adj Close"]

        if isinstance(prices, pd.Series):
            prices = prices.to_frame()

        prices = prices.dropna().sort_index()
        if not prices.empty:
            return prices
    except Exception as error:
        print("Could not download current comparison prices:", error)

    print("Using available forecast prices for the comparison plot.")
    return fallback_prices


def validate_inputs(prices, features, asset_returns):
    if prices.empty:
        raise ValueError("Price dataframe is empty.")

    if features.empty:
        raise ValueError("Feature dataframe is empty.")

    if asset_returns.empty:
        raise ValueError("Asset returns dataframe is empty.")

    if MARKET_TICKER not in prices.columns:
        raise ValueError(
            f"{MARKET_TICKER} not found in price data. "
            f"Available columns: {list(prices.columns)}"
        )


# ==================================================
# FUTURE REGIME PROBABILITY FORECAST
# ==================================================

def get_last_probability_vector(result, n_states):
    probability_columns = [f"state_{i}_prob" for i in range(n_states)]
    return result[probability_columns].iloc[-1].values


def generate_future_dates(
    last_date,
    start_date=FORECAST_START_DATE,
    end_date=FORECAST_END_DATE
):
    first_business_day = pd.to_datetime(last_date) + pd.offsets.BDay(1)
    start_date = max(pd.to_datetime(start_date), first_business_day)
    end_date = pd.to_datetime(end_date)

    return pd.date_range(
        start=start_date,
        end=end_date,
        freq="B"
    )


def forecast_regime_probabilities(
    model,
    result,
    labels,
    n_states,
    start_date=FORECAST_START_DATE,
    end_date=FORECAST_END_DATE
):
    last_date = result.index[-1]
    future_dates = generate_future_dates(
        last_date,
        start_date=start_date,
        end_date=end_date
    )

    current_prob = get_last_probability_vector(result, n_states)
    transition_matrix = model.transmat_

    forecast_rows = []

    for date in future_dates:
        next_prob = current_prob @ transition_matrix

        row = {
            "date": date
        }

        for state in range(n_states):
            label = labels[state]
            row[f"{label}_prob"] = next_prob[state]
            row[f"state_{state}_prob"] = next_prob[state]

        most_likely_state = int(np.argmax(next_prob))

        row["most_likely_state"] = most_likely_state
        row["predicted_regime"] = labels[most_likely_state]
        row["confidence"] = float(np.max(next_prob))

        forecast_rows.append(row)

        current_prob = next_prob

    forecast_df = pd.DataFrame(forecast_rows)
    forecast_df = forecast_df.set_index("date")

    return forecast_df


def prepare_forecast_for_weight_builder(forecast_df, n_states):
    columns = [f"state_{i}_prob" for i in range(n_states)]
    return forecast_df[columns].copy()


# ==================================================
# STATE COLUMN HELPER
# ==================================================

def get_state_column(result):
    possible_state_columns = [
        "hidden_state",
        "state",
        "regime",
        "predicted_state"
    ]

    for column in possible_state_columns:
        if column in result.columns:
            return column

    raise ValueError(
        "\nCould not find HMM state column in result dataframe.\n"
        "Expected one of: hidden_state, state, regime, predicted_state"
    )


# ==================================================
# COMMON PLOTS
# ==================================================

def plot_future_probabilities(forecast_df, labels, title, filename):
    plt.figure(figsize=(12, 6))

    for state, label in labels.items():
        plt.plot(
            forecast_df.index,
            forecast_df[f"{label}_prob"],
            label=label,
            linewidth=2
        )

    plt.title(title)
    plt.xlabel("Future Date")
    plt.ylabel("Regime Probability")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(f"outputs/{filename}", dpi=300)
    plt.close()


def plot_future_weights(weights_df, title, filename):
    plt.figure(figsize=(12, 6))

    plt.plot(
        weights_df.index,
        weights_df["NIFTYBEES_weight"],
        label="NIFTYBEES Weight",
        linewidth=2
    )

    plt.plot(
        weights_df.index,
        weights_df["GOLDBEES_weight"],
        label="GOLDBEES Weight",
        linewidth=2
    )

    plt.title(title)
    plt.xlabel("Future Date")
    plt.ylabel("Portfolio Weight")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(f"outputs/{filename}", dpi=300)
    plt.close()


def build_historical_price_predictions(prices, result, n_states):
    state_column = get_state_column(result)
    prediction_start = pd.Timestamp("2026-03-01")
    prediction_end = min(pd.Timestamp.today().normalize(), prices.index.max())
    prediction_index = prices.index[
        (prices.index >= prediction_start)
        & (prices.index <= prediction_end)
    ]

    if prediction_index.empty:
        raise ValueError("No March-to-present observations available for price comparison.")

    predicted_prices = pd.DataFrame(index=prediction_index)

    for ticker in ["NIFTYBEES.NS", "GOLDBEES.NS"]:
        actual_prices = prices[ticker].reindex(prediction_index).astype(float)
        full_prices = prices[ticker].astype(float).sort_index()
        previous_prices = full_prices.reindex(prediction_index).shift(1)

        state_returns = result.groupby(state_column)["log_return"].mean()
        states = result[state_column].reindex(prediction_index)
        state_mean_returns = states.map(state_returns)
        predicted_prices[f"{ticker}_actual"] = actual_prices
        predicted_prices[f"{ticker}_predicted"] = (
            previous_prices * np.exp(state_mean_returns)
        )

    return predicted_prices


def plot_historical_price_comparison(predictions_2, predictions_3, filename):
    ensure_output_folder()

    fig, axes = plt.subplots(2, 1, figsize=(15, 10), sharex=True)
    assets = [
        ("NIFTYBEES.NS", "NIFTYBEES"),
        ("GOLDBEES.NS", "GOLDBEES")
    ]

    for axis, (ticker, label) in zip(axes, assets):
        actual_column = f"{ticker}_actual"
        predicted_column = f"{ticker}_predicted"

        axis.plot(
            predictions_2.index,
            predictions_2[actual_column],
            color="black",
            linewidth=1.8,
            label="Actual Price"
        )
        axis.plot(
            predictions_2.index,
            predictions_2[predicted_column],
            color="#1769aa",
            linewidth=1.4,
            label="2-State HMM Predicted"
        )
        axis.plot(
            predictions_3.index,
            predictions_3[predicted_column],
            color="#d1495b",
            linewidth=1.4,
            label="3-State HMM Predicted"
        )
        axis.set_title(f"{label}: Actual vs Predicted Price", loc="left")
        axis.set_ylabel("Adjusted Close")
        axis.grid(True, alpha=0.3)
        axis.legend(loc="best")

    axes[-1].set_xlabel("Date")
    fig.suptitle("Actual vs Predicted Prices: March 2026 to Present")
    fig.tight_layout()
    fig.savefig(f"outputs/{filename}", dpi=300)
    plt.close(fig)


# ==================================================
# PORTFOLIO RANDOM WALK SIMULATION
# ==================================================

def align_asset_returns_with_result(asset_returns, result):
    common_index = asset_returns.index.intersection(result.index)

    aligned_returns = asset_returns.loc[common_index].copy()
    aligned_result = result.loc[common_index].copy()

    return aligned_returns, aligned_result


def estimate_portfolio_regime_return_parameters(asset_returns, result, n_states):
    aligned_returns, aligned_result = align_asset_returns_with_result(
        asset_returns,
        result
    )

    state_column = get_state_column(aligned_result)

    regime_params = {}

    for state in range(n_states):
        state_dates = aligned_result[aligned_result[state_column] == state].index
        state_returns = aligned_returns.loc[state_dates].dropna()

        if len(state_returns) < 5:
            print(
                f"Warning: State {state} has few observations. "
                "Using full asset returns as fallback."
            )
            state_returns = aligned_returns.dropna()

        mean_vector = state_returns.mean().values
        covariance_matrix = state_returns.cov().values

        covariance_matrix = covariance_matrix + np.eye(len(mean_vector)) * 1e-8

        regime_params[state] = {
            "mean": mean_vector,
            "cov": covariance_matrix,
            "observations": len(state_returns)
        }

    return regime_params, list(aligned_returns.columns)


def find_asset_column(asset_columns, keyword):
    for column in asset_columns:
        if keyword.lower() in str(column).lower():
            return column
    return None


def get_portfolio_return_from_simulated_assets(
    simulated_asset_return,
    asset_columns,
    nifty_weight,
    gold_weight
):
    simulated_return_map = dict(zip(asset_columns, simulated_asset_return))

    nifty_column = find_asset_column(asset_columns, "NIFTYBEES")
    gold_column = find_asset_column(asset_columns, "GOLDBEES")

    if nifty_column is None or gold_column is None:
        nifty_return = simulated_asset_return[0]
        gold_return = simulated_asset_return[1]
    else:
        nifty_return = simulated_return_map[nifty_column]
        gold_return = simulated_return_map[gold_column]

    portfolio_return = (
        nifty_weight * nifty_return
        + gold_weight * gold_return
    )

    return portfolio_return


def simulate_portfolio_random_walks(
    forecast_df,
    weights_df,
    regime_params,
    n_states,
    asset_columns,
    n_simulations=1000,
    initial_value=100,
    random_seed=42
):
    np.random.seed(random_seed)

    future_dates = forecast_df.index
    probability_columns = [f"state_{i}_prob" for i in range(n_states)]

    simulated_values = pd.DataFrame(index=future_dates)
    simulated_regimes = pd.DataFrame(index=future_dates)

    for simulation in range(n_simulations):
        portfolio_value = initial_value
        path_values = []
        path_regimes = []

        for date in future_dates:
            regime_probabilities = forecast_df.loc[
                date,
                probability_columns
            ].values.astype(float)

            regime_probabilities = regime_probabilities / regime_probabilities.sum()

            sampled_state = np.random.choice(
                np.arange(n_states),
                p=regime_probabilities
            )

            mean_vector = np.asarray(
                regime_params[sampled_state]["mean"],
                dtype=float
            ) * SIMULATION_DRIFT_SCALE

            covariance_matrix = np.asarray(
                regime_params[sampled_state]["cov"],
                dtype=float
            ) * (SIMULATION_VOL_SCALE ** 2)
            covariance_matrix = covariance_matrix + np.eye(len(mean_vector)) * 1e-8

            simulated_asset_return = np.random.multivariate_normal(
                mean_vector,
                covariance_matrix
            )
            simulated_asset_return = np.clip(
                simulated_asset_return,
                -SIMULATION_RETURN_CAP,
                SIMULATION_RETURN_CAP
            )

            nifty_weight = weights_df.loc[date, "NIFTYBEES_weight"]
            gold_weight = weights_df.loc[date, "GOLDBEES_weight"]

            portfolio_return = get_portfolio_return_from_simulated_assets(
                simulated_asset_return,
                asset_columns,
                nifty_weight,
                gold_weight
            )

            portfolio_value = portfolio_value * np.exp(portfolio_return)

            path_values.append(portfolio_value)
            path_regimes.append(sampled_state)

        simulated_values[f"path_{simulation + 1}"] = path_values
        simulated_regimes[f"path_{simulation + 1}"] = path_regimes

    return simulated_values, simulated_regimes


def select_most_plausible_paths(simulated_values, n_paths=30):
    final_values = simulated_values.iloc[-1]
    median_final_value = final_values.median()

    distance_from_median = (final_values - median_final_value).abs()
    selected_columns = distance_from_median.sort_values().head(n_paths).index

    return simulated_values[selected_columns]


def summarize_random_walks(simulated_values, value_name):
    return pd.DataFrame({
        f"median_{value_name}": simulated_values.median(axis=1),
        f"mean_{value_name}": simulated_values.mean(axis=1),
        f"p10_{value_name}": simulated_values.quantile(0.10, axis=1),
        f"p25_{value_name}": simulated_values.quantile(0.25, axis=1),
        f"p75_{value_name}": simulated_values.quantile(0.75, axis=1),
        f"p90_{value_name}": simulated_values.quantile(0.90, axis=1),
        f"min_{value_name}": simulated_values.min(axis=1),
        f"max_{value_name}": simulated_values.max(axis=1)
    })


def plot_portfolio_random_walks(simulated_values, title, filename):
    plausible_paths = select_most_plausible_paths(
        simulated_values,
        n_paths=N_PLAUSIBLE_PATHS_TO_PLOT
    )

    median_path = simulated_values.median(axis=1)
    lower_band = simulated_values.quantile(0.10, axis=1)
    upper_band = simulated_values.quantile(0.90, axis=1)

    plt.figure(figsize=(12, 6))

    for column in plausible_paths.columns:
        plt.plot(
            plausible_paths.index,
            plausible_paths[column],
            linewidth=1,
            alpha=0.45
        )

    plt.plot(
        median_path.index,
        median_path,
        label="Median Path",
        linewidth=3
    )

    plt.fill_between(
        simulated_values.index,
        lower_band,
        upper_band,
        alpha=0.2,
        label="10% to 90% Simulation Range"
    )

    plt.axhline(
        y=INITIAL_PORTFOLIO_VALUE,
        linestyle="--",
        linewidth=1,
        label="Initial Portfolio Value"
    )

    plt.title(title)
    plt.xlabel("Future Date")
    plt.ylabel("Simulated Portfolio Value")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(f"outputs/{filename}", dpi=300)
    plt.close()


# ==================================================
# NIFTYBEES DIRECT RANDOM WALK SIMULATION
# ==================================================

def estimate_niftybees_regime_return_parameters(prices, result, n_states):
    nifty_prices = prices[MARKET_TICKER].dropna()

    nifty_log_returns = np.log(
        nifty_prices / nifty_prices.shift(1)
    ).dropna()

    common_index = nifty_log_returns.index.intersection(result.index)

    aligned_returns = nifty_log_returns.loc[common_index].copy()
    aligned_result = result.loc[common_index].copy()

    state_column = get_state_column(aligned_result)

    regime_params = {}

    for state in range(n_states):
        state_dates = aligned_result[aligned_result[state_column] == state].index
        state_returns = aligned_returns.loc[state_dates].dropna()

        if len(state_returns) < 5:
            print(
                f"Warning: State {state} has few observations for NIFTYBEES. "
                "Using full NIFTYBEES returns as fallback."
            )
            state_returns = aligned_returns.dropna()

        mean_return = float(state_returns.mean())
        std_return = float(state_returns.std())

        if np.isnan(std_return) or std_return == 0:
            std_return = float(aligned_returns.std())

        regime_params[state] = {
            "mean": mean_return,
            "std": std_return,
            "observations": len(state_returns)
        }

    return regime_params


def print_nifty_regime_params(regime_params, labels):
    print("\nNIFTYBEES regime-wise return parameters:")

    for state, params in regime_params.items():
        print(
            f"State {state} ({labels[state]}) | "
            f"Mean Daily Log Return: {params['mean']:.6f} | "
            f"Std Daily Log Return: {params['std']:.6f} | "
            f"Observations: {params['observations']}"
        )


def get_last_niftybees_price(prices):
    nifty_prices = prices[MARKET_TICKER].dropna()

    if nifty_prices.empty:
        raise ValueError(f"No valid prices found for {MARKET_TICKER}")

    return float(nifty_prices.iloc[-1])


def simulate_niftybees_random_walks(
    forecast_df,
    regime_params,
    n_states,
    initial_price,
    n_simulations=1000,
    random_seed=42
):
    np.random.seed(random_seed)

    future_dates = forecast_df.index
    probability_columns = [f"state_{i}_prob" for i in range(n_states)]

    simulated_prices = pd.DataFrame(index=future_dates)
    sampled_regimes = pd.DataFrame(index=future_dates)

    for simulation in range(n_simulations):
        current_price = initial_price
        path_prices = []
        path_regimes = []

        for date in future_dates:
            regime_probabilities = forecast_df.loc[
                date,
                probability_columns
            ].values.astype(float)

            regime_probabilities = regime_probabilities / regime_probabilities.sum()

            sampled_state = np.random.choice(
                np.arange(n_states),
                p=regime_probabilities
            )

            mean_return = regime_params[sampled_state]["mean"] * SIMULATION_DRIFT_SCALE
            std_return = regime_params[sampled_state]["std"] * SIMULATION_VOL_SCALE

            simulated_log_return = np.random.normal(
                loc=mean_return,
                scale=std_return
            )
            simulated_log_return = np.clip(
                simulated_log_return,
                -SIMULATION_RETURN_CAP,
                SIMULATION_RETURN_CAP
            )

            current_price = current_price * np.exp(simulated_log_return)

            path_prices.append(current_price)
            path_regimes.append(sampled_state)

        simulated_prices[f"path_{simulation + 1}"] = path_prices
        sampled_regimes[f"path_{simulation + 1}"] = path_regimes

    return simulated_prices, sampled_regimes


def plot_niftybees_random_walks(
    simulated_prices,
    initial_price,
    title,
    filename
):
    plausible_paths = select_most_plausible_paths(
        simulated_prices,
        n_paths=N_PLAUSIBLE_PATHS_TO_PLOT
    )

    median_path = simulated_prices.median(axis=1)
    lower_band = simulated_prices.quantile(0.10, axis=1)
    upper_band = simulated_prices.quantile(0.90, axis=1)

    plt.figure(figsize=(12, 6))

    for column in plausible_paths.columns:
        plt.plot(
            plausible_paths.index,
            plausible_paths[column],
            linewidth=1,
            alpha=0.45
        )

    plt.plot(
        median_path.index,
        median_path,
        label="Median Predicted Path",
        linewidth=3
    )

    plt.fill_between(
        simulated_prices.index,
        lower_band,
        upper_band,
        alpha=0.2,
        label="10% to 90% Simulation Range"
    )

    plt.axhline(
        y=initial_price,
        linestyle="--",
        linewidth=1,
        label="Last Known NIFTYBEES Price"
    )

    plt.title(title)
    plt.xlabel("Future Date")
    plt.ylabel("Predicted NIFTYBEES ETF Price")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(f"outputs/{filename}", dpi=300)
    plt.close()


def plot_niftybees_prediction_range(
    summary,
    initial_price,
    title,
    filename
):
    plt.figure(figsize=(12, 6))

    plt.plot(
        summary.index,
        summary["median_price"],
        label="Median Predicted Price",
        linewidth=3
    )

    plt.fill_between(
        summary.index,
        summary["p10_price"],
        summary["p90_price"],
        alpha=0.2,
        label="10% to 90% Range"
    )

    plt.fill_between(
        summary.index,
        summary["p25_price"],
        summary["p75_price"],
        alpha=0.3,
        label="25% to 75% Range"
    )

    plt.axhline(
        y=initial_price,
        linestyle="--",
        linewidth=1,
        label="Last Known Price"
    )

    plt.title(title)
    plt.xlabel("Future Date")
    plt.ylabel("Predicted NIFTYBEES ETF Price")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(f"outputs/{filename}", dpi=300)
    plt.close()


# ==================================================
# GOLDBEES DIRECT RANDOM WALK SIMULATION
# ==================================================

def estimate_goldbees_regime_return_parameters(prices, result, n_states):
    gold_ticker = "GOLDBEES.NS"
    gold_prices = prices[gold_ticker].dropna()

    gold_log_returns = np.log(
        gold_prices / gold_prices.shift(1)
    ).dropna()

    common_index = gold_log_returns.index.intersection(result.index)

    aligned_returns = gold_log_returns.loc[common_index].copy()
    aligned_result = result.loc[common_index].copy()

    state_column = get_state_column(aligned_result)

    regime_params = {}

    for state in range(n_states):
        state_dates = aligned_result[aligned_result[state_column] == state].index
        state_returns = aligned_returns.loc[state_dates].dropna()

        if len(state_returns) < 5:
            print(
                f"Warning: State {state} has few observations for GOLDBEES. "
                "Using full GOLDBEES returns as fallback."
            )
            state_returns = aligned_returns.dropna()

        mean_return = float(state_returns.mean())
        std_return = float(state_returns.std())

        if np.isnan(std_return) or std_return == 0:
            std_return = float(aligned_returns.std())

        regime_params[state] = {
            "mean": mean_return,
            "std": std_return,
            "observations": len(state_returns)
        }

    return regime_params


def print_goldbees_regime_params(regime_params, labels):
    print("\nGOLDBEES regime-wise return parameters:")

    for state, params in regime_params.items():
        print(
            f"State {state} ({labels[state]}) | "
            f"Mean Daily Log Return: {params['mean']:.6f} | "
            f"Std Daily Log Return: {params['std']:.6f} | "
            f"Observations: {params['observations']}"
        )


def get_last_goldbees_price(prices):
    gold_ticker = "GOLDBEES.NS"
    gold_prices = prices[gold_ticker].dropna()

    if gold_prices.empty:
        raise ValueError(f"No valid prices found for {gold_ticker}")

    return float(gold_prices.iloc[-1])


def simulate_goldbees_random_walks(
    forecast_df,
    regime_params,
    n_states,
    initial_price,
    n_simulations=1000,
    random_seed=42
):
    np.random.seed(random_seed)

    future_dates = forecast_df.index
    probability_columns = [f"state_{i}_prob" for i in range(n_states)]

    simulated_prices = pd.DataFrame(index=future_dates)
    sampled_regimes = pd.DataFrame(index=future_dates)

    for simulation in range(n_simulations):
        current_price = initial_price
        path_prices = []
        path_regimes = []

        for date in future_dates:
            regime_probabilities = forecast_df.loc[
                date,
                probability_columns
            ].values.astype(float)

            regime_probabilities = regime_probabilities / regime_probabilities.sum()

            sampled_state = np.random.choice(
                np.arange(n_states),
                p=regime_probabilities
            )

            mean_return = regime_params[sampled_state]["mean"] * SIMULATION_DRIFT_SCALE
            std_return = regime_params[sampled_state]["std"] * SIMULATION_VOL_SCALE

            simulated_log_return = np.random.normal(
                loc=mean_return,
                scale=std_return
            )
            simulated_log_return = np.clip(
                simulated_log_return,
                -SIMULATION_RETURN_CAP,
                SIMULATION_RETURN_CAP
            )

            current_price = current_price * np.exp(simulated_log_return)

            path_prices.append(current_price)
            path_regimes.append(sampled_state)

        simulated_prices[f"path_{simulation + 1}"] = path_prices
        sampled_regimes[f"path_{simulation + 1}"] = path_regimes

    return simulated_prices, sampled_regimes


def plot_goldbees_random_walks(
    simulated_prices,
    initial_price,
    title,
    filename
):
    plausible_paths = select_most_plausible_paths(
        simulated_prices,
        n_paths=N_PLAUSIBLE_PATHS_TO_PLOT
    )

    median_path = simulated_prices.median(axis=1)
    lower_band = simulated_prices.quantile(0.10, axis=1)
    upper_band = simulated_prices.quantile(0.90, axis=1)

    plt.figure(figsize=(12, 6))

    for column in plausible_paths.columns:
        plt.plot(
            plausible_paths.index,
            plausible_paths[column],
            linewidth=1,
            alpha=0.45
        )

    plt.plot(
        median_path.index,
        median_path,
        label="Median Predicted Path",
        linewidth=3
    )

    plt.fill_between(
        simulated_prices.index,
        lower_band,
        upper_band,
        alpha=0.2,
        label="10% to 90% Simulation Range"
    )

    plt.axhline(
        y=initial_price,
        linestyle="--",
        linewidth=1,
        label="Last Known GOLDBEES Price"
    )

    plt.title(title)
    plt.xlabel("Future Date")
    plt.ylabel("Predicted GOLDBEES ETF Price")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(f"outputs/{filename}", dpi=300)
    plt.close()


def plot_goldbees_prediction_range(
    summary,
    initial_price,
    title,
    filename
):
    plt.figure(figsize=(12, 6))

    plt.plot(
        summary.index,
        summary["median_price"],
        label="Median Predicted Price",
        linewidth=3
    )

    plt.fill_between(
        summary.index,
        summary["p10_price"],
        summary["p90_price"],
        alpha=0.2,
        label="10% to 90% Range"
    )

    plt.fill_between(
        summary.index,
        summary["p25_price"],
        summary["p75_price"],
        alpha=0.3,
        label="25% to 75% Range"
    )

    plt.axhline(
        y=initial_price,
        linestyle="--",
        linewidth=1,
        label="Last Known Price"
    )

    plt.title(title)
    plt.xlabel("Future Date")
    plt.ylabel("Predicted GOLDBEES ETF Price")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(f"outputs/{filename}", dpi=300)
    plt.close()


# ==================================================
# FULL PIPELINE FOR ONE MODEL
# ==================================================

def run_forecast_for_model(
    model_name,
    model,
    result,
    labels,
    n_states,
    prices,
    asset_returns
):
    print(f"\nRunning forecast for {model_name.upper()} HMM...")

    # -----------------------------
    # 1. Regime probability forecast
    # -----------------------------

    future_forecast = forecast_regime_probabilities(
        model=model,
        result=result,
        labels=labels,
        n_states=n_states,
        start_date=FORECAST_START_DATE,
        end_date=FORECAST_END_DATE
    )

    future_forecast.to_csv(
        f"outputs/future_{model_name}_regime_forecast.csv"
    )

    plot_future_probabilities(
        future_forecast,
        labels,
        f"Future 12-Month Regime Probability Forecast: {model_name.upper()} HMM",
        f"future_{model_name}_regime_probabilities.png"
    )

    # -----------------------------
    # 2. Portfolio weights
    # -----------------------------

    future_for_weights = prepare_forecast_for_weight_builder(
        future_forecast,
        n_states
    )

    regime_weights = calculate_regime_mvo_weights(
        result,
        labels,
        asset_returns,
        n_states=n_states
    )

    if n_states == 2:
        future_weights = build_future_2_state_weights(
            future_forecast,
            labels,
            regime_weights
        )
    else:
        future_weights = build_future_3_state_weights(
            future_forecast,
            labels,
            regime_weights
        )

    future_weights.to_csv(
        f"outputs/future_{model_name}_portfolio_weights.csv"
    )

    plot_future_weights(
        future_weights,
        f"Future 12-Month NIFTYBEES/GOLDBEES Weights: {model_name.upper()} HMM",
        f"future_{model_name}_portfolio_weights.png"
    )

    # -----------------------------
    # 3. Portfolio random walks
    # -----------------------------

    portfolio_regime_params, asset_columns = estimate_portfolio_regime_return_parameters(
        asset_returns,
        result,
        n_states
    )

    portfolio_walks, portfolio_sampled_regimes = simulate_portfolio_random_walks(
        forecast_df=future_forecast,
        weights_df=future_weights,
        regime_params=portfolio_regime_params,
        n_states=n_states,
        asset_columns=asset_columns,
        n_simulations=N_SIMULATIONS,
        initial_value=INITIAL_PORTFOLIO_VALUE,
        random_seed=RANDOM_SEED
    )

    portfolio_summary = summarize_random_walks(
        portfolio_walks,
        value_name="portfolio_value"
    )

    portfolio_walks.to_csv(
        f"outputs/future_{model_name}_portfolio_random_walks.csv"
    )

    portfolio_sampled_regimes.to_csv(
        f"outputs/future_{model_name}_portfolio_sampled_regimes.csv"
    )

    portfolio_summary.to_csv(
        f"outputs/future_{model_name}_portfolio_random_walk_summary.csv"
    )

    plot_portfolio_random_walks(
        portfolio_walks,
        f"Most Plausible Future Portfolio Random Walks: {model_name.upper()} HMM",
        f"future_{model_name}_portfolio_random_walks.png"
    )

    # -----------------------------
    # 4. NIFTYBEES direct random walks
    # -----------------------------

    nifty_regime_params = estimate_niftybees_regime_return_parameters(
        prices,
        result,
        n_states
    )

    print_nifty_regime_params(nifty_regime_params, labels)

    initial_nifty_price = get_last_niftybees_price(prices)

    print(f"\nLast known {MARKET_TICKER} price: {initial_nifty_price:.4f}")

    nifty_walks, nifty_sampled_regimes = simulate_niftybees_random_walks(
        forecast_df=future_forecast,
        regime_params=nifty_regime_params,
        n_states=n_states,
        initial_price=initial_nifty_price,
        n_simulations=N_SIMULATIONS,
        random_seed=RANDOM_SEED
    )

    nifty_summary_raw = summarize_random_walks(
        nifty_walks,
        value_name="price"
    )

    nifty_summary = nifty_summary_raw.rename(columns={
        "median_price": "median_price",
        "mean_price": "mean_price",
        "p10_price": "p10_price",
        "p25_price": "p25_price",
        "p75_price": "p75_price",
        "p90_price": "p90_price",
        "min_price": "min_price",
        "max_price": "max_price"
    })

    nifty_walks.to_csv(
        f"outputs/future_{model_name}_niftybees_random_walks.csv"
    )

    nifty_sampled_regimes.to_csv(
        f"outputs/future_{model_name}_niftybees_sampled_regimes.csv"
    )

    nifty_summary.to_csv(
        f"outputs/future_{model_name}_niftybees_prediction_summary.csv"
    )

    plot_niftybees_random_walks(
        nifty_walks,
        initial_nifty_price,
        f"Most Plausible Future NIFTYBEES Price Random Walks: {model_name.upper()} HMM",
        f"future_{model_name}_niftybees_random_walks.png"
    )

    plot_niftybees_prediction_range(
        nifty_summary,
        initial_nifty_price,
        f"NIFTYBEES 12-Month Prediction Range: {model_name.upper()} HMM",
        f"future_{model_name}_niftybees_prediction_range.png"
    )

    # -----------------------------
    # 5. Final summary
    # -----------------------------

    final_portfolio_value = portfolio_summary["median_portfolio_value"].iloc[-1]
    final_nifty_price = nifty_summary["median_price"].iloc[-1]

    # -----------------------------
    # 5. GOLDBEES direct random walks
    # -----------------------------

    gold_regime_params = estimate_goldbees_regime_return_parameters(
        prices,
        result,
        n_states
    )

    print_goldbees_regime_params(gold_regime_params, labels)

    initial_gold_price = get_last_goldbees_price(prices)

    print(f"\nLast known GOLDBEES price: {initial_gold_price:.4f}")

    gold_walks, gold_sampled_regimes = simulate_goldbees_random_walks(
        forecast_df=future_forecast,
        regime_params=gold_regime_params,
        n_states=n_states,
        initial_price=initial_gold_price,
        n_simulations=N_SIMULATIONS,
        random_seed=RANDOM_SEED
    )

    gold_summary_raw = summarize_random_walks(
        gold_walks,
        value_name="price"
    )

    gold_summary = gold_summary_raw.rename(columns={
        "median_price": "median_price",
        "mean_price": "mean_price",
        "p10_price": "p10_price",
        "p25_price": "p25_price",
        "p75_price": "p75_price",
        "p90_price": "p90_price",
        "min_price": "min_price",
        "max_price": "max_price"
    })

    gold_walks.to_csv(
        f"outputs/future_{model_name}_goldbees_random_walks.csv"
    )

    gold_sampled_regimes.to_csv(
        f"outputs/future_{model_name}_goldbees_sampled_regimes.csv"
    )

    gold_summary.to_csv(
        f"outputs/future_{model_name}_goldbees_prediction_summary.csv"
    )

    plot_goldbees_random_walks(
        gold_walks,
        initial_gold_price,
        f"Most Plausible Future GOLDBEES Price Random Walks: {model_name.upper()} HMM",
        f"future_{model_name}_goldbees_random_walks.png"
    )

    plot_goldbees_prediction_range(
        gold_summary,
        initial_gold_price,
        f"GOLDBEES 12-Month Prediction Range: {model_name.upper()} HMM",
        f"future_{model_name}_goldbees_prediction_range.png"
    )

    # -----------------------------
    # 6. Final summary
    # -----------------------------

    final_gold_price = gold_summary["median_price"].iloc[-1]

    final_summary = {
        "model": model_name,
        "initial_portfolio_value": INITIAL_PORTFOLIO_VALUE,
        "median_final_portfolio_value": final_portfolio_value,
        "portfolio_median_return_percent": (
            final_portfolio_value / INITIAL_PORTFOLIO_VALUE - 1
        ) * 100,
        "initial_niftybees_price": initial_nifty_price,
        "median_final_niftybees_price": final_nifty_price,
        "niftybees_median_return_percent": (
            final_nifty_price / initial_nifty_price - 1
        ) * 100,
        "niftybees_p10_final_price": nifty_summary["p10_price"].iloc[-1],
        "niftybees_p90_final_price": nifty_summary["p90_price"].iloc[-1],
        "initial_goldbees_price": initial_gold_price,
        "median_final_goldbees_price": final_gold_price,
        "goldbees_median_return_percent": (
            final_gold_price / initial_gold_price - 1
        ) * 100,
        "goldbees_p10_final_price": gold_summary["p10_price"].iloc[-1],
        "goldbees_p90_final_price": gold_summary["p90_price"].iloc[-1]
    }

    print(f"\n{model_name.upper()} final forecast summary:")
    print(f"Median final portfolio value: {final_portfolio_value:.4f}")
    print(f"Median final NIFTYBEES price: {final_nifty_price:.4f}")
    print(f"Median final GOLDBEES price: {final_gold_price:.4f}")

    return {
        "future_forecast": future_forecast,
        "future_weights": future_weights,
        "portfolio_walks": portfolio_walks,
        "portfolio_summary": portfolio_summary,
        "nifty_walks": nifty_walks,
        "nifty_summary": nifty_summary,
        "gold_walks": gold_walks,
        "gold_summary": gold_summary,
        "final_summary": final_summary
    }


# ==================================================
# MAIN
# ==================================================

def main():
    print("\nStarting 12-Month Future Forecast with Portfolio + NIFTYBEES Random Walks...")

    ensure_output_folder()

    prices = safe_download_prices()
    comparison_prices = download_comparison_prices(prices)

    features, asset_returns = prepare_features(prices)

    validate_inputs(prices, features, asset_returns)

    print("\nData and features prepared successfully.")
    print("Market ticker used for HMM:", MARKET_TICKER)
    print("Training data starts on:", features.index[0].date())
    print("Training data ends on:", features.index[-1].date())
    print("Total feature rows:", len(features))

    # ==================================================
    # 2-STATE HMM
    # ==================================================

    print("\nTraining 2-State HMM...")

    model_2, result_2 = train_hmm(
        features,
        n_states=2
    )

    summary_2 = get_state_statistics(result_2)
    labels_2 = label_2_state_model(summary_2)

    print_hmm_report(
        "2-State HMM: Bull vs Bear",
        model_2,
        result_2,
        labels_2
    )

    outputs_2 = run_forecast_for_model(
        model_name="2_state",
        model=model_2,
        result=result_2,
        labels=labels_2,
        n_states=2,
        prices=prices,
        asset_returns=asset_returns
    )

    # ==================================================
    # 3-STATE HMM
    # ==================================================

    print("\nTraining 3-State HMM...")

    model_3, result_3 = train_hmm(
        features,
        n_states=3
    )

    summary_3 = get_state_statistics(result_3)
    labels_3 = label_3_state_model(summary_3)

    print_hmm_report(
        "3-State HMM: Bull vs Bear vs Crisis",
        model_3,
        result_3,
        labels_3
    )

    outputs_3 = run_forecast_for_model(
        model_name="3_state",
        model=model_3,
        result=result_3,
        labels=labels_3,
        n_states=3,
        prices=prices,
        asset_returns=asset_returns
    )

    comparison_features, _ = prepare_features(comparison_prices)
    _, comparison_result_2 = train_hmm(comparison_features, n_states=2)
    _, comparison_result_3 = train_hmm(comparison_features, n_states=3)

    historical_predictions_2 = build_historical_price_predictions(
        comparison_prices,
        comparison_result_2,
        n_states=2
    )
    historical_predictions_3 = build_historical_price_predictions(
        comparison_prices,
        comparison_result_3,
        n_states=3
    )
    plot_historical_price_comparison(
        historical_predictions_2,
        historical_predictions_3,
        "predicted_vs_actual_prices_march_to_present.png"
    )

    # ==================================================
    # FINAL COMPARISON
    # ==================================================

    final_comparison = pd.DataFrame([
        outputs_2["final_summary"],
        outputs_3["final_summary"]
    ])

    final_comparison.to_csv(
        "outputs/future_final_forecast_comparison.csv",
        index=False
    )

    daily_comparison = pd.DataFrame({
        "2_state_portfolio_median": outputs_2["portfolio_summary"]["median_portfolio_value"],
        "2_state_portfolio_p10": outputs_2["portfolio_summary"]["p10_portfolio_value"],
        "2_state_portfolio_p90": outputs_2["portfolio_summary"]["p90_portfolio_value"],

        "3_state_portfolio_median": outputs_3["portfolio_summary"]["median_portfolio_value"],
        "3_state_portfolio_p10": outputs_3["portfolio_summary"]["p10_portfolio_value"],
        "3_state_portfolio_p90": outputs_3["portfolio_summary"]["p90_portfolio_value"],

        "2_state_niftybees_median_price": outputs_2["nifty_summary"]["median_price"],
        "2_state_niftybees_p10_price": outputs_2["nifty_summary"]["p10_price"],
        "2_state_niftybees_p90_price": outputs_2["nifty_summary"]["p90_price"],

        "3_state_niftybees_median_price": outputs_3["nifty_summary"]["median_price"],
        "3_state_niftybees_p10_price": outputs_3["nifty_summary"]["p10_price"],
        "3_state_niftybees_p90_price": outputs_3["nifty_summary"]["p90_price"],

        "2_state_goldbees_median_price": outputs_2["gold_summary"]["median_price"],
        "2_state_goldbees_p10_price": outputs_2["gold_summary"]["p10_price"],
        "2_state_goldbees_p90_price": outputs_2["gold_summary"]["p90_price"],

        "3_state_goldbees_median_price": outputs_3["gold_summary"]["median_price"],
        "3_state_goldbees_p10_price": outputs_3["gold_summary"]["p10_price"],
        "3_state_goldbees_p90_price": outputs_3["gold_summary"]["p90_price"]
    })

    daily_comparison.to_csv(
        "outputs/future_daily_forecast_comparison.csv"
    )

    print("\nFuture 12-month forecast completed successfully.")

    print("\nMain portfolio plots saved:")
    print("outputs/future_2_state_portfolio_random_walks.png")
    print("outputs/future_3_state_portfolio_random_walks.png")

    print("\nMain NIFTYBEES plots saved:")
    print("outputs/future_2_state_niftybees_random_walks.png")
    print("outputs/future_3_state_niftybees_random_walks.png")
    print("outputs/future_2_state_niftybees_prediction_range.png")
    print("outputs/future_3_state_niftybees_prediction_range.png")

    print("\nMain GOLDBEES plots saved:")
    print("outputs/future_2_state_goldbees_random_walks.png")
    print("outputs/future_3_state_goldbees_random_walks.png")
    print("outputs/future_2_state_goldbees_prediction_range.png")
    print("outputs/future_3_state_goldbees_prediction_range.png")

    print("\nOther useful plots saved:")
    print("outputs/future_2_state_regime_probabilities.png")
    print("outputs/future_3_state_regime_probabilities.png")
    print("outputs/future_2_state_portfolio_weights.png")
    print("outputs/future_3_state_portfolio_weights.png")
    print("outputs/predicted_vs_actual_prices_march_to_present.png")

    print("\nFinal comparison files:")
    print("outputs/future_final_forecast_comparison.csv")
    print("outputs/future_daily_forecast_comparison.csv")

    print("\nImportant Note:")
    print("Portfolio random walk = future value of dynamic NIFTYBEES + GOLDBEES portfolio.")
    print("NIFTYBEES random walk = direct future price simulation of NIFTYBEES only.")
    print("GOLDBEES random walk = direct future price simulation of GOLDBEES only.")
    print("All are probabilistic simulations, not guaranteed exact future predictions.")


if __name__ == "__main__":
    main()