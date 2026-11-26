"""Month slots exist independently of successful predictions; immutable stop."""
import copy
import math
import pandas as pd
from zoneinfo import ZoneInfo
from research.prospective_b45.ledger import instant,sha
from research.protocol_b49.core import monthly_statistics


def scoped(events,protocol_hash):return [e for e in events if e['payload'].get('protocol_hash')==protocol_hash]


def slot_number(first,signal):return pd.Period(signal,freq='M').ordinal-pd.Period(first,freq='M').ordinal+1


def accounting(events,first,*,now,calendar=None):
    if first is None:return dict(status='START_NOT_AUTHORIZED',scheduled_slots=0,attempted_slots=0,abstained_slots=0,missed_slots=0,eligible_decisions=0,elapsed_closed_slots=0)
    current=str(instant(now).astimezone(ZoneInfo('Asia/Kolkata')).date())
    number=slot_number(first,current)
    preds={e['payload']['signal_session'][:7] for e in events if e['kind']=='B491_PREDICTION'}
    attempts={e['payload']['signal_session'][:7] for e in events if e['kind'] in ['B491_PREDICTION','B493_ABSTENTION']}
    abstained={e['payload']['signal_session'][:7] for e in events if e['kind']=='B493_ABSTENTION'}-preds
    # A legitimate prior-close/pre-open attempt can precede the first civil
    # day of its decision month (Oct31 -> Nov2). It is still an attempted
    # scheduled slot, NOT an elapsed/closed opportunity.
    attempted_last=max([slot_number(first,m+'-01') for m in attempts]+[0])
    months=[str(x) for x in pd.period_range(first[:7],periods=max(0,min(max(number,attempted_last),180)),freq='M')]
    closed={m for m in months if m<current[:7]}
    if calendar and current[:7] in months:
        r=next((r for r in calendar['sessions'] if r['date'].startswith(current[:7])),None)
        if r and instant(now)>=instant(r['start']):closed.add(current[:7])
    consecutive=0
    review_months=closed|abstained
    for m in sorted(review_months,reverse=True):
        if m not in abstained:break
        consecutive+=1
    return dict(status='START_BOUND_TO_AUTHORIZED_FIRST_SLOT',scheduled_slots=len(months),current_slot_number=number,
        attempted_slots=len(set(months)&attempts),abstained_slots=len(set(months)&abstained),
        missed_slots=len(closed-attempts),eligible_decisions=len(set(months)&preds),elapsed_closed_slots=len(closed),
        collection_cap_closed=number>180 or len(closed)>=180,
        consecutive_monthly_abstentions=consecutive,review_required=consecutive>=3)


def terminal_event(events):return next((e for e in events if e['kind']=='B493_TERMINAL'),None)


def terminal_payload(events,first,*,now,calendar=None):
    """First historical stopping prefix latches, even after a crash or correction.

    Uses accepted immutable assessment versions, not today's mutable file state.
    Later invalidations are separately reported and never reopen collection.
    """
    if first is None or not events:return None
    pred={};out={};invalid=set();trigger=None;valid=[]
    for e in events:
        q=e['payload']
        if e['kind']=='B491_PREDICTION' and 1<=slot_number(first,q['signal_session'])<=180:pred[e['record_hash']]=e
        if e['kind']=='B491_OUTCOME':out[q['prediction_hash']]=e
        if e['kind']=='B493_INVALIDATION':invalid.add(q['prediction_hash'])
        valid=[(h,out[h]) for h in pred if h in out and h not in invalid and out[h]['payload'].get('metrics') and out[h]['payload']['metrics'].get('n',0)>=15 and all(math.isfinite(out[h]['payload']['metrics'].get(k,float('nan'))) for k in ['ridge','momentum','delta_ic']) and not out[h]['payload'].get('pending') and not out[h]['payload'].get('input_revision_invalidated') and out[h]['payload']['status']!='REVISION_SENSITIVITY_ONLY']
        if len(valid)>=126:
            trigger=e['record_hash'];break
    counts=accounting(events,first,now=now,calendar=calendar)
    if trigger is None and not (counts.get('collection_cap_closed') and all(h in out and not out[h]['payload'].get('pending') for h in pred)):return None
    valid=sorted(valid,key=lambda v:pred[v[0]]['payload']['signal_session'])[:126]
    last_month=pred[valid[-1][0]]['payload']['signal_session'][:7] if len(valid)>=126 else str(pd.Period(first,freq='M')+179)
    grid={str(m):float('nan') for m in pd.period_range(first[:7],last_month,freq='M')}
    for h,o in valid:grid[pred[h]['payload']['signal_session'][:7]]=o['payload']['metrics']['delta_ic']
    statistics=monthly_statistics(grid) if len(valid)>=126 else dict(decision='INSUFFICIENT_EVIDENCE_AT180_MONTH_CAP',formal_inference=None,matched_months=len(valid))
    return dict(schema_version='B493_FROZEN_PRIMARY_V1',protocol_hash=events[-1]['payload']['protocol_hash'],
        trigger_event_hash=trigger or events[-1]['record_hash'],stopping_reason='FIRST126_MATCHED' if len(valid)>=126 else '180_SCHEDULED_SLOTS_CLOSED_AND_LABELS_RESOLVED',
        first_signal=first,collection_stopped=True,statistics=statistics,
        membership=[dict(prediction_hash=h,outcome_hash=o['record_hash'],signal_session=pred[h]['payload']['signal_session'],metrics=copy.deepcopy(o['payload']['metrics'])) for h,o in valid],
        correction_policy='RETAIN_FROZEN_PRIMARY;REQUIRES_REVISIONED_ANALYSIS;NEVER_REOPEN_COLLECTION')
