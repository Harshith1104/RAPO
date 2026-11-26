"""Keep known invalidations monotonic and unknown current reviews explicit."""
import copy
from research.safety_b493.evaluation import evaluate as parent
from research.safety_b493.lifecycle import scoped
from .lifecycle import accounting


def evaluate(events,p,protocol_hash,*,now,namespace,first_signal=None,calendar=None):
    own=scoped(events,protocol_hash);latest={}
    for e in own:
        if e['kind']=='B495_DEPENDENCY_REVIEW':latest[e['payload']['prediction_hash']]=e['payload']
    unresolved={h:q['assessment']['state'] for h,q in latest.items() if not q['assessment']['current_evaluation_eligible']}
    adjusted=copy.deepcopy(events)
    for e in adjusted:
        if e['kind']=='B491_OUTCOME' and e['payload']['prediction_hash'] in unresolved:e['payload']['input_revision_invalidated']=True
    # Parent reader honors the same immutable terminal format. The new writer
    # latches with the repaired exclusion rules; no parent terminal is mutated.
    result=parent(adjusted,p,protocol_hash,now=now,namespace=namespace,first_signal=first_signal,calendar=calendar)
    start=next((e['payload']['first_signal'] for e in own if e['kind']=='B493_START'),first_signal)
    result['slot_accounting']=accounting(own,start,now=now,calendar=calendar)
    result['scheduled_month_slots']=result['slot_accounting']['scheduled_slots']
    intents={e['payload']['operation_id']:e for e in own if e['kind']=='B495_ATTEMPT'}
    resolved={e['payload']['operation_id'] for e in own if e['kind']=='B495_ATTEMPT_RESULT'}
    result['pending_operational_attempts']=sorted(set(intents)-resolved)
    result['unresolved_current_dependency_reviews']=unresolved
    result['independent_acceptance']='PENDING_INDEPENDENT_RE_AUDIT'
    if result.get('frozen_primary') and any(v['prediction_hash'] in unresolved for v in result['frozen_primary']['membership']):
        result.update(status='TERMINAL_FROZEN_REQUIRES_REVISIONED_REVIEW',formal_inference=None,
            primary_snapshot_validity='UNRESOLVED_CURRENT_DEPENDENCIES_REQUIRES_REVIEW',
            primary_decision='REQUIRES_REVISIONED_REVIEW_NO_REOPENING')
    if unresolved and not result.get('frozen_primary'):
        result['current_evidence_status']='UNKNOWN_OR_INVALIDATED_NO_PROMOTION'
    return result
