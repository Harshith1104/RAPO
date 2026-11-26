"""Causal features, strict 20-session labels and constrained research utilities."""
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge
from xgboost import XGBRegressor
from research.nse_direct_a35.numerics import validate_covariance

FEATURES = ['ret1', 'ret5', 'momentum20', 'logsum60', 'vol20', 'vol60',
            'downside20', 'beta60', 'relative20', 'momentum_rank', 'volatility_rank',
            'market20', 'market_vol20', 'breadth', 'dispersion']

def inputs(r, minimum=126):
    if r.index.has_duplicates or not r.index.is_monotonic_increasing or (r.dropna(how='all') <= -1).any().any():
        raise ValueError('invalid return chronology/basis')
    log = np.log1p(r)
    market = r.mean(axis=1).where(r.count(axis=1) >= 15)
    m20 = np.expm1(log.rolling(20, min_periods=20).sum())
    v20 = r.rolling(20, min_periods=15).std()
    v60 = r.rolling(60, min_periods=50).std()
    beta = r.rolling(60, min_periods=50).cov(market).div(market.rolling(60, min_periods=50).var(), axis=0)
    market20 = np.expm1(np.log1p(market).rolling(20, min_periods=20).sum())
    def broadcast(s):
        return pd.DataFrame(np.repeat(s.to_numpy()[:, None], len(r.columns), axis=1), index=r.index, columns=r.columns)
    raw = dict(ret1=r, ret5=np.expm1(log.rolling(5, min_periods=5).sum()), momentum20=m20,
               logsum60=log.rolling(60, min_periods=50).sum(), vol20=v20, vol60=v60,
               downside20=r.clip(upper=0).pow(2).rolling(20, min_periods=15).mean().pow(.5),
               beta60=beta, relative20=m20.sub(market20, axis=0),
               momentum_rank=m20.rank(axis=1, pct=True), volatility_rank=v20.rank(axis=1, pct=True),
               market20=broadcast(market20), market_vol20=broadcast(market.rolling(20).std()),
               breadth=broadcast(r.gt(0).sum(axis=1).div(r.count(axis=1))), dispersion=broadcast(r.std(axis=1)))
    # The entire feature cross-section uses past eligibility only, not label existence.
    eligible = (r.rolling(189, min_periods=1).count() >= minimum) & r.notna() & m20.notna() & v60.notna()
    eligible = eligible.shift(1, fill_value=False)
    x = {name: frame.shift(1).where(eligible) for name, frame in raw.items()}
    return x, eligible

def labels(r, eligible, horizon=20, minimum_cross_section=15):
    if horizon != 20 or not eligible.index.equals(r.index) or not eligible.columns.equals(r.columns):
        raise ValueError('explicit 20-session aligned label contract required')
    # min_periods=horizon forbids silently bridging missing/action/identity intervals.
    y = np.expm1(np.log1p(r).rolling(horizon, min_periods=horizon).sum().shift(-(horizon-1))).where(eligible)
    y = y.where(y.count(axis=1).ge(minimum_cross_section), np.nan)
    rank = y.rank(axis=1, pct=True, method='average')
    endpoint = pd.Series(r.index, index=r.index).shift(-(horizon-1))
    return y, rank, endpoint

def training_mask(index, endpoint, first_validation):
    return (index < pd.Timestamp(first_validation)) & endpoint.lt(first_validation).to_numpy()

def build_model(kind, params, common=None):
    if kind == 'ridge':
        return make_pipeline(SimpleImputer(strategy='median', add_indicator=True), StandardScaler(), Ridge(alpha=params))
    if kind == 'xgb':
        return XGBRegressor(**common, **params)
    raise ValueError('unregistered model')

def mixture(probabilities, means, covariances):
    q, means, cs = map(lambda a: np.asarray(a, float), (probabilities, means, covariances))
    if q.ndim != 1 or (q < 0).any() or not np.isfinite(q).all() or not np.isclose(q.sum(), 1) or len(q) != len(means) or len(q) != len(cs):
        raise ValueError('invalid regime probabilities/dimensions')
    for c in cs:
        validate_covariance(c)
    mean = q @ means
    result = sum(w*(c+np.outer(m-mean, m-mean)) for w, m, c in zip(q, means, cs))
    return validate_covariance(result)

def calibrate(score, returns):
    """Training-held-out cross-sectional score -> conservative daily active mean.

    No raw rank/annual units enter MVO. 20-session arithmetic mean /20 is a
    documented first-order conversion, not expected compounded wealth.
    """
    s, y = np.asarray(score, float), np.asarray(returns, float)
    good = np.isfinite(s) & np.isfinite(y)
    if good.sum() < 1260:
        raise ValueError('insufficient held-out calibration pairs')
    slope = float(s[good] @ y[good] / (s[good] @ s[good] + 100))
    residual_sd = float(np.std(y[good]-slope*s[good]))
    return dict(slope_20=slope*.1, residual_sd_20=residual_sd, units='daily_decimal_active_price_return', shrinkage=.1, horizon=20)

def daily_mu(scores, calibration):
    if calibration.get('units') != 'daily_decimal_active_price_return' or calibration.get('horizon') != 20:
        raise ValueError('uncalibrated ranking scores are not returns')
    return np.clip(np.asarray(scores)*calibration['slope_20']/20, -.002, .002)

def require_execution(capability):
    # This research track has no executable-price or account-write capability.
    raise PermissionError('RAMA-Rank prediction evidence never authorizes fills, P&L or orders')
