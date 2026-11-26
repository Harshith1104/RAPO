# Do Market Regimes Improve Machine-Learning Stock Ranking?

This repository contains the replication code for the paper:

**Do Market Regimes Improve Machine-Learning Stock Ranking?**

The project studies whether market regime information improves machine-learning-based stock ranking and portfolio construction. The main model is an XGBoost regressor trained to predict 20-trading-day cross-sectional return rank percentiles for approximately 206 large U.S. stocks. The main portfolio strategy rebalances monthly into an equal-weight portfolio of the ten highest-ranked stocks.

The main empirical result is that the machine-learning stock-ranking model performs strongly out of sample, while direct regime-aware extensions and portfolio optimization methods do not improve the simple equal-weight Top10 strategy.

## 1. Data availability

The raw data used in the paper come from Bloomberg and cannot be redistributed in this repository because of licensing restrictions.

To reproduce the results, users need access to equivalent Bloomberg data and must place the input files in the expected folder structure described below.

The required data include:

- Adjusted daily OHLCV data for the stock universe.
- Adjusted daily SPY data.
- VIX data.
- Cross-asset market data, including bond, dollar, gold, and oil returns.
- Bloomberg fundamentals, including market capitalization, price-to-earnings ratio, price-to-book ratio, return on equity, and debt-to-equity.
- Market-level data used for HMM regime detection, including S&P 500 close, VIX, U.S. 10-year yield, and U.S. 2-year yield.

The empirical sample covers 2005--2025. The main train-validation-test split is:

- Training period: 2005-01-01 to 2018-12-31
- Validation period: 2019-01-01 to 2020-12-31
- Test period: 2021-01-01 to 2025-12-31

## 2. Software requirements

The code was developed in Python 3.12. Main Python packages:

numpy
pandas
scipy
scikit-learn
xgboost
hmmlearn
lightgbm
matplotlib
openpyxl

Creating a virtual environment is recommended. 

## 3. Replication workflow

Step 1: Estimate expanding-window HMM regimes
Step 2: Run the main XGBoost stock-ranking baseline
Step 3: Run HMM regime-aware forecasting tests
Step 4: Run portfolio optimization experiments
Step 5: Run robustness tests

## 4. Reproducibility notes

Several details are important for replication:

- The raw data must be adjusted consistently.
- Features must be computed using only information available at or before the prediction date.
- The future return target must use a 20-trading-day forward return.
- The rank-percentile target must be computed cross-sectionally within each date.
- The train-validation-test split must not be changed unless explicitly running a robustness test.
- The HMM regime file must be generated using an expanding-window procedure to avoid look-ahead bias.
- Portfolio formation uses the first available trading day of each month.
- Statistical tests are based on monthly return spreads or monthly information coefficients.

## 5. Citation

If you use this repository, please cite the accompanying paper:

Pascual Miralles, Carlos ; Alfeus, Mesias. (2026). Do Market Regimes Improve Machine-Learning Stock Ranking?
  
