import numpy as np
import pandas as pd
import yfinance as yf
import matplotlib.pyplot as plt
from hmmlearn.hmm import GaussianHMM
from sklearn.preprocessing import StandardScaler
import warnings

warnings.filterwarnings("ignore")

print("Starting HMM script...")

ticker = "GOLDBEES.NS"
data = yf.download(
    ticker,
    start="2014-01-01",
    end="2024-12-31",
    auto_adjust=True,
    progress=False
)

if data.empty:
    print("Data not downloaded. Check internet.")
    exit()

def get_price_series(downloaded_data, price_column="Close"):
    if isinstance(downloaded_data.columns, pd.MultiIndex):
        if price_column in downloaded_data.columns.get_level_values(0):
            series = downloaded_data[price_column]
        else:
            series = downloaded_data["Close"]

        if isinstance(series, pd.DataFrame):
            series = series.iloc[:, 0]
    else:
        column = price_column if price_column in downloaded_data.columns else "Close"
        series = downloaded_data[column]

    return series.astype(float).dropna().rename("price")


def remove_price_outliers(price_series, threshold=0.20):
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

    outliers = one_day_spike | bad_price_level
    cleaned = price_series.mask(outliers).dropna()
    removed = int(outliers.sum())

    if removed:
        print(f"Removed {removed} one-day price outlier(s)")

    return cleaned


prices = remove_price_outliers(get_price_series(data))

print("Data loaded:", len(prices))


log_returns = np.log(prices / prices.shift(1)).dropna()
log_returns = log_returns[log_returns.abs() < 0.20]
rolling_vol = log_returns.rolling(window=20).std()
trend = log_returns.rolling(window=20).mean()
drawdown = prices / prices.rolling(window=60).max() - 1

features = pd.concat([log_returns, rolling_vol, trend, drawdown], axis=1)
features.columns = ["log_return", "volatility", "trend", "drawdown"]
features = features.dropna()

if len(features) == 0:
    print("No valid features calculated")
    exit()


features["log_return"] = features["log_return"].clip(
    lower=features["log_return"].quantile(0.01),
    upper=features["log_return"].quantile(0.99)
)
features["volatility"] = features["volatility"].clip(
    lower=features["volatility"].quantile(0.01),
    upper=features["volatility"].quantile(0.99)
)
features["trend"] = features["trend"].clip(
    lower=features["trend"].quantile(0.01),
    upper=features["trend"].quantile(0.99)
)
features["drawdown"] = features["drawdown"].clip(
    lower=features["drawdown"].quantile(0.01),
    upper=features["drawdown"].quantile(0.99)
)

model_features = features[["trend", "drawdown", "volatility"]]
X_raw = model_features.values

print("Features ready:", X_raw.shape)


scaler = StandardScaler()
X = scaler.fit_transform(X_raw)


model = GaussianHMM(
    n_components=2,
    covariance_type="full",
    n_iter=300,
    tol=1e-3,
    min_covar=1e-4,
    random_state=42
)

model.fit(X)

print("Model trained")


hidden_states = model.predict(X)
features["state"] = hidden_states


state_summary = features.groupby("state").agg(
    count=("log_return", "count"),
    mean_return=("log_return", "mean"),
    mean_volatility=("volatility", "mean"),
    mean_trend=("trend", "mean"),
    mean_drawdown=("drawdown", "mean")
)

state_summary["regime_score"] = (
    state_summary["mean_trend"] + state_summary["mean_return"]
)

bull_state = int(state_summary["regime_score"].idxmax())
bear_state = int(state_summary["regime_score"].idxmin())

print(f"\nBull state: {bull_state}")
print(f"Bear state: {bear_state}")

print("\nState Statistics:")
for i in range(model.n_components):
    mean_return = state_summary.loc[i, "mean_return"]
    mean_volatility = state_summary.loc[i, "mean_volatility"]
    mean_trend = state_summary.loc[i, "mean_trend"]
    mean_drawdown = state_summary.loc[i, "mean_drawdown"]
    regime_score = state_summary.loc[i, "regime_score"]
    count = int(state_summary.loc[i, "count"])
    percentage = count / len(features) * 100
    print(
        f"State {i}: Count = {count} ({percentage:.1f}%), "
        f"Mean Return = {mean_return:.6f}, "
        f"Mean Volatility = {mean_volatility:.6f}, "
        f"Mean Trend = {mean_trend:.6f}, "
        f"Mean Drawdown = {mean_drawdown:.6f}, "
        f"Regime Score = {regime_score:.6f}"
    )


ordered_states = [bull_state, bear_state]
ordered_labels = ["Bull Regime", "Bear Regime"]

transition_matrix = pd.DataFrame(
    model.transmat_[np.ix_(ordered_states, ordered_states)],
    index=ordered_labels,
    columns=ordered_labels
)

print("\nTransition Matrix:")
print(transition_matrix.round(4).to_string())


plot_df = features.join(prices, how="inner")
plot_df = plot_df[["price", "state"]].dropna()

if plot_df.empty:
    print("No aligned data available for plotting")
    exit()

fig, ax = plt.subplots(figsize=(15, 6))
ax.plot(plot_df.index, plot_df["price"], color="black", linewidth=1.2, label="Price")

bull_mask = plot_df["state"] == bull_state
bear_mask = plot_df["state"] == bear_state

ax.scatter(
    plot_df.index[bull_mask],
    plot_df.loc[bull_mask, "price"],
    label="Bull",
    s=14,
    color="green",
    alpha=0.85
)

ax.scatter(
    plot_df.index[bear_mask],
    plot_df.loc[bear_mask, "price"],
    label="Bear",
    s=14,
    color="blue",
    alpha=0.85
)

ax.set_title(f"2-State HMM Regime Detection: {ticker}")
ax.set_xlabel("Date")
ax.set_ylabel("Adjusted Close")
ax.legend()
ax.grid(alpha=0.3)
fig.tight_layout()
plt.show()

print("Done!")
