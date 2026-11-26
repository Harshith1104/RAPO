# ============================================================
# BTP CONFIGURATION
# Regime-Adaptive Portfolio Optimization
# ============================================================


# ============================================================
# ASSETS
# ============================================================

TICKERS = [
    "NIFTYBEES.NS",
    "GOLDBEES.NS"
]

MARKET_TICKER = "NIFTYBEES.NS"

ROLLING_VOL_WINDOW = 20


# ============================================================
# HISTORICAL DATA PERIOD
# ============================================================

START_DATE = "2015-01-01"
END_DATE = "2026-05-31"


# ============================================================
# TRANSACTION COST
# ============================================================

# 0.1% transaction cost
TRANSACTION_COST = 0.001

# Annual risk-free rate used by the standard (arithmetic-return) Sharpe ratio.
# Keep this explicit so reported results are reproducible.
RISK_FREE_RATE = 0.06


# ============================================================
# HMM CONFIDENCE THRESHOLDS
# ============================================================

# If HMM confidence is below the threshold,
# allocation moves toward a neutral 50-50 portfolio.

CONFIDENCE_THRESHOLD_2_STATE = 0.60

CONFIDENCE_THRESHOLD_3_STATE = 0.60


# ============================================================
# NO-TRADE BAND
# ============================================================

# Small portfolio changes below 5% are ignored
# to reduce unnecessary rebalancing.

NO_TRADE_BAND = 0.05

# Walk-forward defaults (fixed before inspecting each outer test fold).
INITIAL_TRAIN_END = "2017-12-31"
RETRAIN_EVERY = 126


# ============================================================
# MARKOWITZ MEAN-VARIANCE OPTIMIZATION
# ============================================================

# Risk-aversion parameter.
#
# Higher value:
#     More importance given to reducing risk.
#
# Lower value:
#     More importance given to expected return.

RISK_AVERSION = 5.0


# ------------------------------------------------------------
# Portfolio constraints
# ------------------------------------------------------------

# No short selling
MIN_WEIGHT = 0.0

# Maximum allocation to one asset
MAX_WEIGHT = 1.0


# ============================================================
# REGIME DATA REQUIREMENT
# ============================================================

# Minimum observations required for estimating
# regime-specific return and covariance.

MIN_REGIME_OBSERVATIONS = 20


# ============================================================
# ANNUALIZATION
# ============================================================

# Number of trading days used for annualization.

TRADING_DAYS = 252

RANDOM_STATE = 42

# ============================================================
# MODEL SELECTION SCORE WEIGHTS
# ============================================================

MODEL_SCORE_WEIGHTS = {
    "sharpe": 0.50,
    "return": 0.30,
    "drawdown": 0.20
}

# ============================================================
# PHASE 6: deliberately small, predeclared nested-validation grids
# ============================================================

PHASE6_INNER_VALIDATION_DAYS = 126
PHASE6_DRAWDOWN_LIMIT = -0.30

PHASE6_REBALANCE_FREQUENCIES = ("daily", "weekly", "monthly")
PHASE6_NO_TRADE_BANDS = (0.0, 0.05, 0.10, 0.15)
PHASE6_TURNOVER_PENALTIES = (0.0, 0.002)

PHASE6_RETURN_SHRINKAGES = (0.0, 0.25, 0.50)
PHASE6_COVARIANCE_SHRINKAGES = (0.0, 0.25, 0.50)
PHASE6_WEIGHT_BOUNDS = ((0.0, 1.0), (0.05, 0.95),
                        (0.10, 0.90), (0.20, 0.80))
PHASE6_RISK_AVERSIONS = (2.5, 5.0, 10.0)

PHASE6_FIXED_HYBRID_STRENGTHS = (0.0, 0.25, 0.50, 0.75, 1.0)
PHASE6_CONFIDENCE_QUANTILE = 0.70
PHASE6_UTILITY_UNCERTAINTY_Z = 1.0
