import pandas as pd
import yfinance as yf

from src.config import (
    TICKERS,
    START_DATE,
    END_DATE
)


def download_prices():

    print("\nDownloading market data...")
    print("Tickers:", TICKERS)

    try:

        data = yf.download(
            TICKERS,
            start=START_DATE,
            end=END_DATE,
            auto_adjust=True,
            progress=False,
            group_by="column"
        )

    except Exception as e:

        raise RuntimeError(
            f"Yahoo Finance download failed: {e}"
        )

    if data.empty:

        raise RuntimeError(
            "\n❌ No market data downloaded.\n"
            "Yahoo Finance may be rate-limiting the request.\n"
            "Wait and try again later."
        )

    # --------------------------------------------------------
    # Extract Close
    # --------------------------------------------------------

    if isinstance(data.columns, pd.MultiIndex):

        if "Close" in data.columns.get_level_values(0):

            data = data["Close"]

        else:

            raise RuntimeError(
                "Close prices were not found."
            )

    else:

        if "Close" in data.columns:

            data = data[["Close"]]

        else:

            raise RuntimeError(
                "Close prices were not found."
            )

    # --------------------------------------------------------
    # Check required tickers
    # --------------------------------------------------------

    missing = [
        ticker
        for ticker in TICKERS
        if ticker not in data.columns
    ]

    if missing:

        raise RuntimeError(
            f"Missing ticker data: {missing}"
        )

    data = data[
        TICKERS
    ]

    data = data.dropna().sort_index()

    if data.empty:

        raise RuntimeError(
            "Data became empty after removing missing values."
        )

    print("✅ Data downloaded successfully")
    print("Tickers:", list(data.columns))
    print("Total rows:", len(data))

    return data