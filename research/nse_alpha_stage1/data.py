from dataclasses import dataclass
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from research_pipeline.loader import ResearchDataStore
from research_pipeline.quality import _nse_sessions, NSE_SPECIAL_SESSIONS


@dataclass
class PredictiveData:
    prices: pd.DataFrame
    returns: pd.DataFrame
    market_returns: pd.Series
    volume: pd.DataFrame
    traded_proxy: pd.DataFrame
    corporate_actions: pd.DataFrame
    audit: pd.DataFrame
    provenance: pd.DataFrame
    observation_flags: pd.DataFrame


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_adjusted_bars(frame, index, tolerance=1e-5, outlier_limit=.30):
    """Validate supplier return arithmetic; never certify executable quotes."""
    if frame.index.has_duplicates or not frame.index.is_monotonic_increasing:
        raise ValueError("duplicate/unordered daily observations")
    d = frame.reindex(index)
    factor = d.adjusted_close / d.close
    divisor = 1 - d.dividends / d.close.shift()
    expected = 1 / divisor
    error = (factor.div(factor.shift()).div(expected) - 1).abs()
    returns = d.adjusted_close.pct_change(fill_method=None)
    valid_prices = np.isfinite(d.adjusted_close) & (d.adjusted_close > 0) & np.isfinite(d.close) & (d.close > 0)
    valid = valid_prices & valid_prices.shift(fill_value=False) & error.le(tolerance) & returns.abs().le(outlier_limit) & divisor.gt(0)
    flags = pd.DataFrame(index=index)
    flags["missing_observation"] = d.adjusted_close.isna()
    flags["adjustment_mismatch"] = error.gt(tolerance)
    flags["extreme_return"] = returns.abs().gt(outlier_limit)
    flags["invalid_return"] = ~valid
    flags["corporate_action"] = d.dividends.fillna(0).ne(0) | d.stock_splits.fillna(0).ne(0)
    flags["adjustment_relative_error"] = error
    return returns.where(valid), flags


def load_predictive_data(root, protocol):
    root = Path(root)
    store = ResearchDataStore(root / "FREE_NSE_DATA_MANIFEST.json")
    entries = [e for e in store.available(qualified_only=True) if e["frequency"] == "1d" and e.get("instrument_type") == "equity"]
    if len(entries) != 40:
        raise ValueError("expected the 40 qualified equities")
    start, end = protocol["research_start"], protocol["research_end"]
    clock = _nse_sessions(start, end)
    extras = pd.DatetimeIndex([d for d in NSE_SPECIAL_SESSIONS if pd.Timestamp(start) <= d <= pd.Timestamp(end)])
    clock = clock.union(extras).sort_values()
    master = pd.read_parquet(root / "research_data/raw/indian_daily/CORPORATE_ACTIONS/corporate_actions.parquet")
    master["event_date"] = pd.to_datetime(master.Ex_Date, errors="coerce")
    master = master[master.event_date.between(start, end)]
    prices, returns, volume, proxies, actions = {}, {}, {}, {}, {}
    audits, provenance, observation_flags = [], [], []
    market = None
    for symbol in sorted([entry["symbol"] for entry in entries] + ["NIFTY_50"]):
        d = store.load_bars(symbol, start=start, end=end, as_of=end).set_index("date").sort_index()
        if d.empty or d.index.max() > pd.Timestamp(end) or not d.index.isin(clock).all():
            raise ValueError("unqualified research observations")
        r, flags = validate_adjusted_bars(d, clock, protocol["adjustment_relative_tolerance"], protocol["extreme_return_abs_limit"])
        symbol_events = master[master.Symbol == symbol]
        known_dates = pd.DatetimeIndex(symbol_events.event_date.dropna()).intersection(clock)
        flags.loc[known_dates, "corporate_action"] = True
        unresolved_dates = pd.DatetimeIndex(symbol_events.loc[symbol_events.Action_Type.isin(["RIGHTS", "DEMERGER", "CAPITAL_REDUCTION"]), "event_date"]).intersection(clock)
        flags["unverified_non_cash_action"] = flags.index.isin(unresolved_dates)
        flags.loc[unresolved_dates, "invalid_return"] = True
        r.loc[unresolved_dates] = np.nan
        joined = d.reindex(clock)
        meta = store.metadata(symbol)
        provenance.append({"symbol": symbol, "source_id": meta["source_id"], "source_sha256_as_catalogued": meta["sha256"],
                           "normalized_file_sha256": digest(meta["normalized_path"]), "normalized_path": meta["normalized_path"],
                           "permission": meta.get("research_permission"), "return_convention": "internally_reconciled_vendor_adjusted",
                           "execution_convention": "UNVERIFIED_BLOCKED"})
        audits.append({"symbol": symbol, "admitted_sessions": len(clock), "observations": len(d),
                       "missing_observations": int(flags.missing_observation.sum()),
                       "adjustment_mismatches": int(flags.adjustment_mismatch.sum()), "extreme_returns": int(flags.extreme_return.sum()),
                       "valid_daily_returns": int(r.notna().sum()), "max_adjustment_relative_error": flags.adjustment_relative_error.max(),
                       "corporate_action_dates": int(flags.corporate_action.sum()),
                       "unverified_non_cash_action_returns_rejected": len(unresolved_dates),
                       "return_research_status": "ADMITTED_INTERNAL_RETURN_ARITHMETIC_ONLY"})
        observation_flags.append(flags.assign(symbol=symbol))
        if symbol == "NIFTY_50":
            market = r.rename("NIFTY_50_PRICE_RETURN")
        else:
            prices[symbol], returns[symbol] = joined.adjusted_close, r
            volume[symbol] = joined.volume.where(joined.volume > 0)
            proxies[symbol] = (joined.close * joined.volume).where(joined.volume > 0)
            actions[symbol] = flags.corporate_action
    if market is None:
        raise ValueError("qualified market series unavailable")
    return PredictiveData(pd.DataFrame(prices), pd.DataFrame(returns), market, pd.DataFrame(volume),
                          pd.DataFrame(proxies), pd.DataFrame(actions), pd.DataFrame(audits), pd.DataFrame(provenance),
                          pd.concat(observation_flags).rename_axis("session"))
