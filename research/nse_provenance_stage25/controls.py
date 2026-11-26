from dataclasses import dataclass
import math

import numpy as np
import pandas as pd


class ProvenanceError(ValueError):
    pass


def valid_bar(row):
    try:
        o,h,l,c = (float(row[k]) for k in ("open","high","low","close"))
        return all(math.isfinite(v) and v>0 for v in (o,h,l,c)) and l<=min(o,c)<=max(o,c)<=h
    except (KeyError,TypeError,ValueError):
        return False


def compare_units(vendor, official, tolerance=.011):
    if not valid_bar(vendor) or not valid_bar(official):
        return {"valid":False,"price_match":False,"volume_match":False,"reason":"invalid OHLC"}
    ratios=np.array([float(vendor[f])/float(official[f]) for f in ("open","high","low","close")])
    same=all(abs(float(vendor[f])-float(official[f]))<=tolerance for f in ("open","high","low","close"))
    vv,ov=float(vendor.get("volume",np.nan)),float(official.get("volume",np.nan))
    volume=math.isfinite(vv) and math.isfinite(ov) and vv>=0 and ov>=0 and abs(vv-ov)<.5
    return {"valid":True,"price_match":same,"volume_match":volume,"median_vendor_price_over_exchange":float(np.median(ratios)),"ratio_dispersion":float(np.ptp(ratios)),"volume_vendor_over_exchange":vv/ov if ov>0 else None,"reason":"cash OHLC compared; no inverse adjustment applied"}


def permit_feature(observation_session, decision_session, clock, *, ingestion_session=None, published_session=None):
    """Conservative SESSION-level convention, not an invented wall-clock release.

    Decisions occur after the decision-session close. Unattested daily data are
    admitted only at the NEXT session close; actual late publication/ingestion
    can delay this further, never make the convention earlier.
    """
    clock=pd.DatetimeIndex(clock)
    observed,decision=pd.Timestamp(observation_session),pd.Timestamp(decision_session)
    if observed not in clock or decision not in clock or clock.has_duplicates or not clock.is_monotonic_increasing:
        raise ProvenanceError("invalid/non-session clock")
    pos=clock.get_loc(observed)
    if pos+1>=len(clock):
        raise ProvenanceError("no later availability session")
    available=clock[pos+1]
    for stamp in (ingestion_session,published_session):
        if stamp is not None:
            stamp=pd.Timestamp(stamp)
            if stamp<observed or stamp not in clock:
                raise ProvenanceError("invalid publication/ingestion session")
            available=max(available,stamp)
    if decision<available:
        raise ProvenanceError("feature not yet available under delayed daily convention")
    return available


def require_order_after_decision(decision_session, execution_session, clock):
    d,e=pd.Timestamp(decision_session),pd.Timestamp(execution_session)
    if d not in clock or e not in clock or e<=d:
        raise ProvenanceError("execution must be a later valid session, with separately certified quote")


@dataclass(frozen=True)
class Action:
    kind:str
    multiplier:float=1.
    cash_per_old_share:float=0.


def action_math(shares, reference_price, action):
    """Pure unit arithmetic; never certifies a real action, quote or entitlement."""
    if action.kind not in ("split","bonus","dividend"):
        raise ProvenanceError("unsupported historical action; no guessed transformation")
    values=(shares,reference_price,action.multiplier,action.cash_per_old_share)
    if not all(math.isfinite(x) for x in values) or shares<0 or reference_price<=0 or action.multiplier<=0 or action.cash_per_old_share<0:
        raise ProvenanceError("invalid action units")
    if action.kind=="dividend" and action.multiplier!=1:
        raise ProvenanceError("combine action legs explicitly")
    if action.kind in ("split","bonus") and action.cash_per_old_share!=0:
        raise ProvenanceError("cash leg must be separate")
    theoretical=(reference_price-action.cash_per_old_share)/action.multiplier
    if theoretical<=0:
        raise ProvenanceError("invalid transformed mark")
    return {"shares":shares*action.multiplier,"theoretical_carry_mark_NOT_EXECUTABLE":theoretical,"dividend_receivable_NOT_CASH":shares*action.cash_per_old_share}


def total_return(previous_raw_close, current_raw_close, share_multiplier, cash_per_old_share):
    """One-period entitlement return only; caller must possess action/quote evidence."""
    if not all(math.isfinite(x) for x in (previous_raw_close,current_raw_close,share_multiplier,cash_per_old_share)) or min(previous_raw_close,current_raw_close,share_multiplier)<=0 or cash_per_old_share<0:
        raise ProvenanceError("invalid total return inputs")
    return (share_multiplier*current_raw_close+cash_per_old_share)/previous_raw_close-1


def resolve_symbol(symbol, session, mappings):
    matching=[m for m in mappings if m["old"]==symbol and m["start"]<=str(pd.Timestamp(session).date())<=m["end"]]
    if len(matching)!=1 or not matching[0].get("evidence") or not matching[0].get("isin"):
        raise ProvenanceError("symbol history lacks unique evidenced identity mapping")
    return matching[0]["new"]
