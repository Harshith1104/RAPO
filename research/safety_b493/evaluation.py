"""Keep immutable primary separate from current invalidation diagnostics."""
import copy
from research.monthly_b491.evaluation import evaluate as legacy,sources_intact
from research.prospective_b45.ledger import sha
from .lifecycle import accounting,scoped,terminal_event,terminal_payload


def evaluate(events,p,protocol_hash,*,now,namespace,first_signal=None,calendar=None):
    own=scoped(events,protocol_hash);context=[e['payload']['first_signal'] for e in own if e['kind']=='B493_START']
    if len(set(context))>1 or context and first_signal and context[0]!=first_signal:raise ValueError('EXPERIMENT_START_CHANGED')
    first=context[0] if context else first_signal
    counts=accounting(own,first,now=now,calendar=calendar)
    invalid={e['payload']['prediction_hash'] for e in own if e['kind']=='B493_INVALIDATION'}
    adjusted=copy.deepcopy(own)
    for e in adjusted:
        if e['kind']!='B491_OUTCOME':continue
        q=e['payload']
        rejected=set(q.get('rejection_reasons',{}))&set(q.get('returns',{}))
        if q['prediction_hash'] in invalid or rejected:q['input_revision_invalidated']=True
    current=legacy(adjusted,p,protocol_hash,now=now,namespace=namespace)
    result=current|dict(slot_accounting=counts,scheduled_month_slots=counts['scheduled_slots'],
        invalidated_predictions=sorted(invalid),independent_acceptance='PENDING_RE_AUDIT',
        collection_stopped=counts.get('collection_cap_closed',False),frozen_primary=None)
    frozen=terminal_event(own)
    if not frozen and terminal_payload(own,first,now=now,calendar=calendar):
        result.update(status='TERMINAL_LATCH_REQUIRED',collection_stopped=True,formal_inference=None,
            primary_decision='DURABLE_TERMINAL_CHECKPOINT_REQUIRED')
    if frozen:
        data=frozen['payload'];plain={k:v for k,v in data.items() if k!='snapshot_hash'}
        if sha(plain)!=data['snapshot_hash']:raise ValueError('TERMINAL_SNAPSHOT_HASH_MISMATCH')
        relevant={v['prediction_hash'] for v in data['membership']};byhash={e['record_hash']:e for e in own}
        changed=bool(relevant&invalid)
        for v in data['membership']:
            for h,field in [(v['prediction_hash'],'source_hashes'),(v['outcome_hash'],'source_versions')]:
                if h not in byhash or not sources_intact(byhash[h]['payload'].get(field,{})):changed=True
        result.update(status='TERMINAL_FROZEN_REQUIRES_REVISIONED_REVIEW' if changed else 'TERMINAL_PRIMARY_FROZEN',
            collection_stopped=True,frozen_primary=copy.deepcopy(data),terminal_event_hash=frozen['record_hash'],
            primary_snapshot_validity='INVALIDATED_REQUIRES_REVISIONED_ANALYSIS' if changed else 'UNCHANGED_BOUND_EVIDENCE',
            formal_inference=None if changed else data['statistics'].get('formal_inference'),
            primary_decision='REQUIRES_REVISIONED_REVIEW_NO_REOPENING' if changed else data['statistics']['decision'])
    return result
