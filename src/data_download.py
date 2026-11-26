import yfinance as yf
import pandas as pd
import os

TICKERS = ["NIFTYBEES.NS", "GOLDBEES.NS"]

START_DATE = "2015-01-01"
END_DATE = "2026-05-31"

print("=" * 60)
print("DOWNLOADING HISTORICAL DATA")
print("=" * 60)

print("Tickers:", TICKERS)
print("Period:", START_DATE, "to", END_DATE)

data = yf.download(
    TICKERS,
    start=START_DATE,
    end=END_DATE,
    auto_adjust=True,
    progress=True
)

if data.empty:
    print("\n❌ Yahoo Finance returned no data.")
    print("You are still rate-limited. Do not keep retrying.")
    exit()

# Get Close prices
if isinstance(data.columns, pd.MultiIndex):
    prices = data["Close"]
else:
    prices = data["Close"]

prices = prices.dropna()

# Create outputs directory if needed
os.makedirs("outputs", exist_ok=True)

output_file = "outputs/historical_prices.csv"

prices.to_csv(output_file)

print("\n✅ Historical data downloaded successfully!")
print("Rows:", len(prices))
print("Columns:", list(prices.columns))
print("Saved to:", output_file)

print("\nFirst 5 rows:")
print(prices.head())

print("\nLast 5 rows:")
print(prices.tail())