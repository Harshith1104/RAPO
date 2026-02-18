import numpy as np
import pandas as pd
import yfinance as yf
import matplotlib.pyplot as plt


# 1. TICKERS


stocks = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS",
    "ICICIBANK.NS", "HINDUNILVR.NS", "ITC.NS", "SBIN.NS",
    "BHARTIARTL.NS", "KOTAKBANK.NS", "LT.NS", "SUNPHARMA.NS"
]

etfs = ["NIFTYBEES.NS", "GOLDBEES.NS"]
all_tickers = stocks + etfs

start = "2015-01-01"
end   = "2025-01-01"


# 2. DOWNLOAD DATA


print("Downloading data...")

raw = yf.download(
    all_tickers,
    start=start,
    end=end,
    auto_adjust=False,
    progress=False
)

close_prices = raw["Close"]
open_prices  = raw["Open"]

# Clean Close prices
min_required_days = 750
data = close_prices.dropna(axis=1, thresh=min_required_days)
data = data.ffill()
data = data.dropna()

print(f"\nData Range: {data.index[0].date()} to {data.index[-1].date()}")
print(f"Assets Loaded: {list(data.columns)}")


# 3. OPEN vs CLOSE PRICE GRAPHS


for etf in etfs:

    plt.figure(figsize=(14,6))

    plt.plot(close_prices.index,
             close_prices[etf],
             label="Close Price",
             linewidth=2)

    plt.plot(open_prices.index,
             open_prices[etf],
             label="Open Price",
             linewidth=1,
             alpha=0.7)

    plt.title(f"Opening vs Closing Prices - {etf}")
    plt.ylabel("Price")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.show()


# 4. LOG RETURNS


log_returns = np.log(data / data.shift(1)).dropna()

# Remove extreme spikes (>50%)
log_returns = log_returns[(log_returns.abs() < 0.5).all(axis=1)]

print("\nSanity Check: Maximum Absolute Daily Returns")
print((log_returns.abs().max() * 100).round(2), "%")


# 5. VOLATILITY CALCULATIONS


annual_vol = log_returns.std() * np.sqrt(248)

stocks_in_data = [s for s in stocks if s in annual_vol.index]
etfs_in_data = [e for e in etfs if e in annual_vol.index]

equal_weight_returns = log_returns[stocks_in_data].mean(axis=1)
equal_weight_vol = equal_weight_returns.std() * np.sqrt(248)

avg_stock_vol = annual_vol[stocks_in_data].mean()


# 6. PRINT RESULTS

print("\n" + "="*80)
print("VOLATILITY COMPARISON (Full-Period Annualized)")
print("="*80)

print(f"\nAverage Individual Stock Volatility: {avg_stock_vol:.2%}")
print(f"Equal-Weighted Stock Portfolio Volatility: {equal_weight_vol:.2%}")

if "NIFTYBEES.NS" in annual_vol.index:
    nifty_vol = annual_vol["NIFTYBEES.NS"]
    reduction = (avg_stock_vol - nifty_vol) / avg_stock_vol * 100
    print(f"\nNIFTYBEES Volatility: {nifty_vol:.2%}")
    print(f"NIFTYBEES vs Avg Stock Difference: {reduction:.1f}%")

if "GOLDBEES.NS" in annual_vol.index:
    gold_vol = annual_vol["GOLDBEES.NS"]
    print(f"\nGOLDBEES Volatility: {gold_vol:.2%}")

print("\nStock Volatility Range:")
print(f"Min: {annual_vol[stocks_in_data].min():.2%}")
print(f"Max: {annual_vol[stocks_in_data].max():.2%}")

print("="*80)


# 7. ROLLING VOLATILITY


window = 200
rolling_vol = log_returns.rolling(window).std() * np.sqrt(252)
rolling_vol = rolling_vol.dropna()

plt.figure(figsize=(14,7))

for stock in stocks_in_data:
    plt.plot(rolling_vol.index,
             rolling_vol[stock],
             color="red",
             alpha=0.15)

for etf in etfs_in_data:
    plt.plot(rolling_vol.index,
             rolling_vol[etf],
             linewidth=3,
             label=etf)

rolling_equal_weight = equal_weight_returns.rolling(window).std() * np.sqrt(252)

plt.plot(rolling_equal_weight.index,
         rolling_equal_weight,
         linestyle="--",
         linewidth=3,
         label="Equal-Weighted Portfolio")

plt.title("200-Day Rolling Annualized Volatility")
plt.ylabel("Annualized Volatility")
plt.legend()
plt.grid(True, alpha=0.3)
plt.show()


# 8. BAR CHART SUMMARY


plt.figure(figsize=(12,6))

sorted_vol = annual_vol.sort_values()
colors = ["red" if ticker in stocks else "green" for ticker in sorted_vol.index]

plt.barh(sorted_vol.index, sorted_vol.values, color=colors)
plt.xlabel("Annualized Volatility")
plt.title("ETF vs Individual Stock Volatility")
plt.grid(True, axis="x", alpha=0.3)
plt.show()


# 9. CORRELATION CHECK


print("\nCorrelation between NIFTYBEES and Equal-weight portfolio:")
print(round(log_returns["NIFTYBEES.NS"].corr(equal_weight_returns), 3))
