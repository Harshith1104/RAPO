"""Dated eligibility diagnostics only: no factor computation or model fitting.

Facts must carry effective AND independently evidenced availability times. This
component consumes hash-verified records; it does not authenticate source claims.
"""
from datetime import date
import json
from pathlib import Path
import re

import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[3]


def aware(value):
    if value is None:return None
    t=pd.Timestamp(value)
    if pd.isna(t):return None
    if t.tzinfo is None:raise ValueError('TIMEZONE_REQUIRED')
    return t.tz_convert('UTC')


def available(row):
    direct=aware(row.get('observed_at'));upper=aware(row.get('availability_upper_bound'))
    if row.get('bound_documented') is not True or row.get('contemporaneous_version_supported') is not True:upper=None
    candidates=[t for t in [direct,upper] if t is not None]
    return min(candidates) if candidates else None


def qualification(row,cutoff,required=()):
    cut=aware(cutoff);seen=available(row);end=aware(row.get('completed_at'));reasons=[]
    if not row.get('source_hash_verified') is True:reasons.append('SOURCE_HASH_NOT_VERIFIED')
    if not re.fullmatch('[a-f0-9]{64}',row.get('source_sha256','')):reasons.append('SOURCE_HASH_MISSING')
    if not row.get('source_version'):reasons.append('SOURCE_VERSION_MISSING')
    if seen is None:reasons.append('AVAILABILITY_UNKNOWN')
    elif cut is None or seen>=cut:reasons.append('NOT_AVAILABLE_BEFORE_CUTOFF')
    if end is None:reasons.append('COMPLETION_UNKNOWN')
    elif seen is not None and end>seen:reasons.append('COMPLETION_AFTER_AVAILABILITY')
    for field in required:
        if row.get(field) is not True:reasons.append(field.upper())
    return dict(eligible=not reasons,reasons=reasons,availability=seen.isoformat() if seen is not None else None)


def membership_at(records,session,cutoff):
    day=date.fromisoformat(session);bysecurity={};rejected=[]
    for row in records:
        sid=row.get('security_id')
        if not sid:raise ValueError('STABLE_SECURITY_ID_REQUIRED')
        q=qualification(row,cutoff,required=('identity_scope_supported',))
        if not q['eligible']:rejected.append(dict(security_id=sid,reason=q['reasons']));continue
        first=date.fromisoformat(row['valid_from'])
        if first>day:continue  # A future effective announcement never hides present membership.
        bysecurity.setdefault(sid,[]).append((pd.Timestamp(q['availability']),first,row))
    active={}
    for sid,versions in bysecurity.items():
        versions.sort(key=lambda x:(x[1],x[0]));latest=versions[-1]
        ties=[x for x in versions if x[:2]==latest[:2]]
        if len({json.dumps(x[2],sort_keys=True) for x in ties})>1:raise ValueError('AMBIGUOUS_MEMBERSHIP_VERSION')
        r=latest[2];last=date.fromisoformat(r['valid_to']) if r.get('valid_to') else None
        if last is not None and day>=last:continue
        if r['status']=='ACTIVE' and r['series']=='EQ' and r['instrument_type']=='ORDINARY_FULLY_PAID_EQUITY':active[sid]=r
    symbols=[r['symbol'] for r in active.values()]
    if len(symbols)!=len(set(symbols)):raise ValueError('AMBIGUOUS_LIVE_SYMBOL_IDENTITY')
    return active,rejected


def liquid_universe(records,bars,*,decision_session,cutoff,information_session,lookback_sessions,universe_scope=None,top_k=100,min_listing_sessions=252,minimum_turnover_inr=20000000):
    sessions=pd.DatetimeIndex(lookback_sessions)
    if len(sessions)!=60 or sessions.has_duplicates or not sessions.is_monotonic_increasing:raise ValueError('EXACT60_CANONICAL_SESSIONS_REQUIRED')
    if sessions[-1]!=pd.Timestamp(information_session) or sessions[-1]>=pd.Timestamp(decision_session):raise ValueError('ASOF_SESSION_ORDER')
    scope=qualification(universe_scope or {},cutoff,required=('membership_export_complete',))
    if not scope['eligible']:
        return dict(selected=[],rejections=[dict(security_id='ENTIRE_CANDIDATE_POOL',reason=['COMPLETE_DATED_UNIVERSE_SCOPE_REQUIRED']+scope['reasons'])],performance_used=False,
            membership_cutoff=cutoff,information_session=information_session,historical_source_authentication_performed=False)
    active,rejected=membership_at(records,decision_session,cutoff)
    seenkeys=set();groups={}
    for row in bars:
        key=(row['security_id'],row['session'])
        if key in seenkeys:raise ValueError('DUPLICATE_SECURITY_SESSION')
        seenkeys.add(key)
        if pd.Timestamp(row['session']) in sessions:groups.setdefault(row['security_id'],[]).append(row)
    candidates=[]
    for sid,member in active.items():
        if member.get('listing_history_scope_supported') is not True or member.get('observed_listing_sessions',0)<min_listing_sessions:
            rejected.append(dict(security_id=sid,reason=['LISTING_AGE_UNSUPPORTED']));continue
        rows=groups.get(sid,[])
        if len(rows)!=60:
            rejected.append(dict(security_id=sid,reason=['MISSING_CANONICAL_LIQUIDITY_SESSION']));continue
        reason=[]
        for row in rows:
            reason+=qualification(row,cutoff,required=('identity_scope_supported','unit_scope_supported','action_scope_complete'))['reasons']
            if row.get('turnover_unit')!='INR' or row.get('volume_unit')!='SHARES':reason.append('UNIT_CONFLICT')
            if row.get('isin')!=member['isin']:reason.append('UNRESOLVED_IDENTITY_OR_UNIT_CHAIN')
            if not np.isfinite(row['turnover']) or row['turnover']<0 or not np.isfinite(row['volume']) or row['volume']<=0 or row['volume']%1:reason.append('INVALID_ACTUAL_VALUE')
        if reason:rejected.append(dict(security_id=sid,reason=sorted(set(reason))));continue
        median=float(np.median([r['turnover'] for r in rows]))
        if median<minimum_turnover_inr:
            rejected.append(dict(security_id=sid,reason=['BELOW_PREDECLARED_LIQUIDITY']));continue
        candidates.append(dict(security_id=sid,symbol=member['symbol'],isin=member['isin'],median_turnover_inr=median))
    candidates.sort(key=lambda r:(-r['median_turnover_inr'],r['security_id']))
    return dict(selected=candidates[:top_k],rejections=rejected,performance_used=False,
        membership_cutoff=cutoff,information_session=information_session,historical_source_authentication_performed=False)


if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser();ap.add_argument('input_json');args=ap.parse_args()
    data=json.loads(Path(args.input_json).read_text())
    print(json.dumps(liquid_universe(**data),indent=2))
