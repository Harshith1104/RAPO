"""New consumers opt into this strict view; archived strategies stay unchanged."""
import pandas as pd
import numpy as np
from .controls import ProvenanceError, permit_feature

FEATURE_POLICY={
    "equity_daily_OHLC":"NSE cash daily report; exact historical final publication unverified",
    "equity_daily_volume":"NSE daily traded volume; vendor split/bonus units unverified",
    "NIFTY50_close":"price-index closing level; vendor historical release/revision clock unverified",
    "INDIA_VIX_close":"annualized percent implied volatility; daily file time unverified",
    "corporate_action_notice":"requires announcement publication vintage; ex-date/record-date alone insufficient",
    "rolling_returns_momentum_reversal":"derived from latest admitted equity inputs",
    "rolling_volatility_downside_drawdown":"derived from latest admitted market/equity returns",
    "beta_residual_returns":"market and equity inputs plus past-only fit",
    "liquidity_volume_traded_proxy":"vendor close times volume is proxy, not official turnover; share units unverified",
    "market_breadth_cross_section":"max availability over all constituents; membership vintage/survivorship unresolved",
    "market_momentum_vix_change":"latest admitted NIFTY/VIX input availability",
    "HMM_probabilities":"latest admitted features AND model fit completion; no new fit here"
}


class DailyFeatureView:
    """Session-granular conservative research view; not latency certification."""
    def __init__(self, sessions):
        self.sessions=pd.DatetimeIndex(sessions)

    def read(self, observations, observation_session, decision_session, *, ingestion_session=None,published_session=None):
        observation_session=pd.Timestamp(observation_session)
        permit_feature(observation_session,decision_session,self.sessions,ingestion_session=ingestion_session,published_session=published_session)
        if observations.index.has_duplicates or not observations.index.is_monotonic_increasing or observation_session not in observations.index:
            raise ProvenanceError("missing/nonunique observation; no forward fill")
        value=observations.loc[observation_session]
        if not np.isfinite(np.asarray(value,dtype=float)).all():
            raise ProvenanceError("unavailable feature mark")
        return value.copy() if hasattr(value,"copy") else value

    def require_vintage_action(self, effective_session, decision_session, *, notice_published_session=None,ingestion_session=None):
        if notice_published_session is None or ingestion_session is None:
            raise ProvenanceError("action effective date alone does not prove historical knowledge")
        notice=pd.Timestamp(notice_published_session)
        permit_feature(notice,decision_session,self.sessions,ingestion_session=ingestion_session,published_session=notice)
        return pd.Timestamp(effective_session)
