"""Preserve thresholds; definitive invalidations resolve as exclusions,not labels."""
import copy
import math
import pandas as pd
from research.safety_b493.lifecycle import accounting as previous_accounting,slot_number,scoped,terminal_event
from research.protocol_b49.core import monthly_statistics
from research.monthly_b491.calendar import validate_calendar


def accounting(events,first,*,now,calendar=None):
    result=previous_accounting(events,first,now=now,calendar=calendar)
    if first is None:return result
    intents={e['payload']['target'][:7] for e in events if e['kind']=='B495_ATTEMPT' and e['payload'].get('phase')=='PREDICTION'}
    intents={m for m in intents if 1<=slot_number(first,m+'-01')<=180}
    if not intents:return result
    old_attempts={e['payload']['signal_session'][:7] for e in events if e['kind'] in ['B491_PREDICTION','B493_ABSTENTION']}
    old_attempts={m for m in old_attempts if 1<=slot_number(first,m+'-01')<=180}
    closed={str(m) for m in pd.period_range(first[:7],periods=result['elapsed_closed_slots'],freq='M')}
    result['scheduled_slots']=max(result['scheduled_slots'],max(slot_number(first,m+'-01') for m in intents))
    result['attempted_slots']=len(intents|old_attempts)
    result['missed_slots']-=len((closed&intents)-old_attempts)
    return result


def terminal_payload(events,first,*,now,calendar=None):
    if first is None or not events:return None
    pred={};out={};invalid={};valid=[];trigger=None
    for e in events:
        q=e['payload']
        if e['kind']=='B491_PREDICTION' and 1<=slot_number(first,q['signal_session'])<=180:pred[e['record_hash']]=e
        if e['kind']=='B491_OUTCOME':out[q['prediction_hash']]=e
        if e['kind']=='B493_INVALIDATION':invalid[q['prediction_hash']]=e
        valid=[(h,out[h]) for h in pred if h in out and h not in invalid and out[h]['payload'].get('metrics')
            and out[h]['payload']['metrics'].get('n',0)>=15 and all(math.isfinite(out[h]['payload']['metrics'].get(k,float('nan'))) for k in ['ridge','momentum','delta_ic'])
            and not out[h]['payload'].get('pending') and not out[h]['payload'].get('input_revision_invalidated') and out[h]['payload']['status']!='REVISION_SENSITIVITY_ONLY']
        if len(valid)>=126:trigger=e['record_hash'];break
    # Operational receipts may describe a rejected calendar. They must not use
    # that untrusted opening to close the180th opportunity prematurely.
    safe_calendar=calendar
    if calendar is not None:
        try:validate_calendar(calendar,now=now)
        except (ValueError,KeyError,TypeError):safe_calendar=None
    counts=accounting(events,first,now=now,calendar=safe_calendar)
    resolved=all(h in invalid or h in out and not out[h]['payload'].get('pending') for h in pred)
    if trigger is None and not (counts.get('collection_cap_closed') and resolved):return None
    valid=sorted(valid,key=lambda x:pred[x[0]]['payload']['signal_session'])[:126]
    last=pred[valid[-1][0]]['payload']['signal_session'][:7] if len(valid)>=126 else str(pd.Period(first,freq='M')+179)
    grid={str(m):float('nan') for m in pd.period_range(first[:7],last,freq='M')}
    for h,e in valid:grid[pred[h]['payload']['signal_session'][:7]]=e['payload']['metrics']['delta_ic']
    stats=monthly_statistics(grid) if len(valid)>=126 else dict(decision='INSUFFICIENT_EVIDENCE_AT180_MONTH_CAP',formal_inference=None,matched_months=len(valid))
    return dict(schema_version='B495_FROZEN_PRIMARY_V1',protocol_hash=events[-1]['payload']['protocol_hash'],
        trigger_event_hash=trigger or events[-1]['record_hash'],stopping_reason='FIRST126_MATCHED' if len(valid)>=126 else '180_SCHEDULED_SLOTS_CLOSED_AND_LABELS_RESOLVED',
        first_signal=first,collection_stopped=True,statistics=stats,
        membership=[dict(prediction_hash=h,outcome_hash=e['record_hash'],signal_session=pred[h]['payload']['signal_session'],metrics=copy.deepcopy(e['payload']['metrics'])) for h,e in valid],
        exclusions=[dict(prediction_hash=h,invalidation_hash=e['record_hash'],reason='DEFINITIVE_INPUT_INVALIDATION_NOT_AN_OUTCOME') for h,e in invalid.items() if h in pred],
        correction_policy='RETAIN_FROZEN_PRIMARY;REQUIRES_REVISIONED_ANALYSIS;NEVER_REOPEN_COLLECTION')
