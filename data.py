import pandas as pd
import yfinance as yf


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


# 2. DOWNLOAD DATAimport pandas as pd
import yfinance as yf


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

# extract Open and Close
open_prices  = raw["Open"]
close_prices = raw["Close"]


# 3. CLEAN DATA


min_required_days = 750

open_clean  = open_prices.dropna(axis=1, thresh=min_required_days).ffill().dropna()
close_clean = close_prices.dropna(axis=1, thresh=min_required_days).ffill().dropna()

print("Data cleaned.")


# 4. COMBINE OPEN + CLOSE


# create multi-level columns
combined = pd.concat(
    {"Open": open_clean, "Close": close_clean},
    axis=1
)

# sort column levels nicely
combined = combined.sort_index(axis=1)


# 5. SAVE TO CSV


combined.to_csv("clean_open_close_prices.csv")

print("Saved: clean_open_close_prices.csv")
print("Date range:", combined.index[0].date(), "to", combined.index[-1].date())
print("Assets:", list(open_clean.columns))



print("Downloading data...")

raw = yf.download(
    all_tickers,
    start=start,
    end=end,
    auto_adjust=False,
    progress=False
)

# extract Open and Close
open_prices  = raw["Open"]
close_prices = raw["Close"]


# 3. CLEAN DATA


min_required_days = 750

open_clean  = open_prices.dropna(axis=1, thresh=min_required_days).ffill().dropna()
close_clean = close_prices.dropna(axis=1, thresh=min_required_days).ffill().dropna()

print("Data cleaned.")


# 4. COMBINE OPEN + CLOSE


# create multi-level columns
combined = pd.concat(
    {"Open": open_clean, "Close": close_clean},
    axis=1
)

# sort column levels nicely
combined = combined.sort_index(axis=1)


# 5. SAVE TO CSV


combined.to_csv("clean_open_close_prices.csv")

print("Saved: clean_open_close_prices.csv")
print("Date range:", combined.index[0].date(), "to", combined.index[-1].date())
print("Assets:", list(open_clean.columns))
