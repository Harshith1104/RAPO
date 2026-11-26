from __future__ import annotations

from functools import lru_cache

import pandas as pd
import pandas_market_calendars as mcal

from .models import DataFrequency, QualityMetrics, QualityStatus


# Explicit NSE weekend sessions present in this pilot.  These are retained and
# labelled, not mistaken for corrupt weekend observations.  The base calendar
# library omits some Muhurat/Budget special sessions.
NSE_SPECIAL_SESSIONS = frozenset(
    pd.to_datetime(["2010-02-06", "2019-10-27", "2020-11-14", "2025-02-01"])
)


@lru_cache(maxsize=64)
def _nse_sessions(first: str, last: str) -> pd.DatetimeIndex:
    schedule = mcal.get_calendar("NSE").schedule(first, last)
    return pd.DatetimeIndex(schedule.index).tz_localize(None).normalize()


def _row_flags(
    frame: pd.DataFrame, frequency: str, sessions: pd.DatetimeIndex
) -> tuple[pd.Series, dict[str, int]]:
    key = "timestamp" if frequency == DataFrequency.MINUTE.value else "date"
    duplicate = frame[key].duplicated(keep=False)
    weekend = frame["date"].dt.dayofweek >= 5
    special_session = weekend & frame["date"].isin(NSE_SPECIAL_SESSIONS)
    unexpected_weekend = weekend & ~special_session
    non_session = ~frame["date"].isin(sessions) & ~special_session
    numeric = frame[["open", "high", "low", "close"]]
    invalid_price = numeric.isna().any(axis=1) | (numeric <= 0).any(axis=1)
    invalid_volume = frame["volume"].isna() | (frame["volume"] < 0)
    inconsistent = (
        (frame["high"] < frame[["open", "close", "low"]].max(axis=1))
        | (frame["low"] > frame[["open", "close", "high"]].min(axis=1))
    )
    jumps = frame.sort_values(key)["close"].pct_change(fill_method=None).abs().gt(0.30)
    flags: list[str] = []
    for index in frame.index:
        current: list[str] = []
        if bool(duplicate.loc[index]): current.append("duplicate_timestamp")
        if bool(special_session.loc[index]): current.append("special_trading_session")
        if bool(unexpected_weekend.loc[index]): current.append("unexpected_weekend")
        if bool(non_session.loc[index]): current.append("unexpected_non_session")
        if bool(invalid_price.loc[index]): current.append("invalid_price")
        if bool(invalid_volume.loc[index]): current.append("invalid_volume")
        if bool(inconsistent.loc[index]): current.append("ohlc_inconsistent")
        if bool(jumps.reindex(frame.index, fill_value=False).loc[index]): current.append("extreme_price_jump")
        flags.append("|".join(current))
    frame["quality_flags"] = flags
    counts = {
        "duplicate_timestamps": int(duplicate.sum()),
        "weekend_observations": int(unexpected_weekend.sum()),
        "special_session_observations": int(special_session.sum()),
        "non_session_observations": int(non_session.sum()),
        "invalid_prices": int(invalid_price.sum()),
        "invalid_volumes": int(invalid_volume.sum()),
        "ohlc_inconsistencies": int(inconsistent.sum()),
        "extreme_jumps": int(jumps.sum()),
    }
    return frame["quality_flags"], counts


def audit_bars(
    frame: pd.DataFrame,
    *,
    source_id: str,
    symbol: str,
    qualification_start: str | None = None,
    qualification_end: str | None = None,
) -> QualityMetrics:
    if frame.empty:
        return QualityMetrics(
            source_id, symbol, "unknown", None, None, 0, 0, 0, 0, 100.0,
            0, 0, 0, 0, 0, 0, 0, 0, QualityStatus.REJECTED, ["empty dataset"]
        )
    frequency = str(frame["frequency"].iloc[0])
    date_values = frame["date"].dropna().sort_values()
    first = date_values.iloc[0]
    last = date_values.iloc[-1]
    sessions = _nse_sessions(first.strftime("%Y-%m-%d"), last.strftime("%Y-%m-%d"))
    observed_sessions = pd.DatetimeIndex(date_values.dt.normalize().unique())
    missing_sessions = sessions.difference(observed_sessions)
    expected = len(sessions)

    _, counts = _row_flags(frame, frequency, sessions)
    if frequency == DataFrequency.MINUTE.value:
        grouped = frame.dropna(subset=["timestamp"]).groupby("date")["timestamp"].nunique()
        expected_minutes = expected * 376
        observed_minutes = int(grouped.sum())
        missing_count = max(0, expected_minutes - observed_minutes)
        missing_percentage = 100.0 * missing_count / expected_minutes if expected_minutes else 100.0
    else:
        missing_count = len(missing_sessions)
        missing_percentage = 100.0 * missing_count / expected if expected else 100.0

    splits = int(pd.to_numeric(frame.get("stock_splits", 0), errors="coerce").fillna(0).ne(0).sum())
    dividends = int(pd.to_numeric(frame.get("dividends", 0), errors="coerce").fillna(0).ne(0).sum())
    action_candidates = max(0, counts["extreme_jumps"] - splits)
    structural_pattern = (
        "duplicate_timestamp|unexpected_weekend|unexpected_non_session|"
        "invalid_price|invalid_volume|ohlc_inconsistent"
    )
    invalid = frame["quality_flags"].str.contains(structural_pattern, regex=True)
    severe = int(invalid.sum())
    span_days = (last - first).days
    reasons: list[str] = []
    if severe: reasons.append(f"{severe} structurally invalid observations retained and research-gated")
    if missing_percentage > 5: reasons.append(f"{missing_percentage:.2f}% expected coverage missing")
    if span_days < 5 * 365: reasons.append("less than five years of coverage")

    observations = len(frame)
    window = frame
    if qualification_start is not None:
        window = window[window["date"] >= pd.Timestamp(qualification_start)]
    if qualification_end is not None:
        window = window[window["date"] <= pd.Timestamp(qualification_end)]
    window_invalid = window["quality_flags"].str.contains(structural_pattern, regex=True)
    window_first = window["date"].min() if not window.empty else pd.NaT
    window_last = window["date"].max() if not window.empty else pd.NaT
    window_sessions = (
        _nse_sessions(window_first.strftime("%Y-%m-%d"), window_last.strftime("%Y-%m-%d"))
        if not window.empty else pd.DatetimeIndex([])
    )
    window_observed = pd.DatetimeIndex(window["date"].dropna().dt.normalize().unique())
    window_missing = len(window_sessions.difference(window_observed))
    window_missing_pct = 100.0 * window_missing / len(window_sessions) if len(window_sessions) else 100.0
    window_span_days = (window_last - window_first).days if not window.empty else 0
    window_valid_ratio = 1.0 - (int(window_invalid.sum()) / len(window)) if len(window) else 0.0
    window_has_duplicate = window["quality_flags"].str.contains("duplicate_timestamp", regex=False).any()
    window_has_non_session = window["quality_flags"].str.contains(
        "unexpected_weekend|unexpected_non_session", regex=True
    ).any()
    if (
        len(window) >= 1250 and window_span_days >= 5 * 365 and window_missing_pct <= 5
        and window_valid_ratio >= 0.99 and not window_has_duplicate and not window_has_non_session
    ):
        status = QualityStatus.QUALIFIED
    elif observations >= 500 and missing_percentage <= 20 and severe <= max(2, observations // 1000):
        status = QualityStatus.PARTIAL
    else:
        status = QualityStatus.REJECTED
    return QualityMetrics(
        source_id=source_id,
        symbol=symbol,
        frequency=frequency,
        first_date=first.strftime("%Y-%m-%d"),
        last_date=last.strftime("%Y-%m-%d"),
        observation_count=observations,
        valid_observation_count=int((~invalid).sum()),
        expected_session_count=expected,
        missing_session_count=missing_count,
        missing_percentage=round(missing_percentage, 6),
        duplicate_timestamps=counts["duplicate_timestamps"],
        weekend_observations=counts["weekend_observations"],
        invalid_prices=counts["invalid_prices"],
        invalid_volumes=counts["invalid_volumes"],
        ohlc_inconsistencies=counts["ohlc_inconsistencies"],
        extreme_jumps=counts["extreme_jumps"],
        corporate_action_candidates=action_candidates,
        adjustment_events=splits + dividends,
        status=status,
        reasons=reasons,
        timezone="Asia/Kolkata" if frequency == DataFrequency.MINUTE.value else None,
        adjustment_convention=str(frame["adjustment_convention"].iloc[0]),
        special_session_observations=counts["special_session_observations"],
        exchange=str(frame["exchange"].iloc[0]),
        instrument_type=str(frame["instrument_type"].iloc[0]),
        trading_series=(None if pd.isna(frame["trading_series"].iloc[0]) else str(frame["trading_series"].iloc[0])),
        excluded_observation_count=int(invalid.sum()),
        non_session_observations=counts["non_session_observations"],
        qualified_start=(window_first.strftime("%Y-%m-%d") if status == QualityStatus.QUALIFIED else None),
        qualified_end=(window_last.strftime("%Y-%m-%d") if status == QualityStatus.QUALIFIED else None),
        qualified_observation_count=(int((~window_invalid).sum()) if status == QualityStatus.QUALIFIED else 0),
        qualified_missing_percentage=(round(window_missing_pct, 6) if status == QualityStatus.QUALIFIED else None),
    )
