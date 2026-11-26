"""Causal finality, no invented TTL or change to the20-session label."""
from research.prospective_b45.ledger import instant,sha
from research.monthly_b491.calendar import ready_after


def proof(snapshot,calendar,cutoff,symbols,*,now):
    if snapshot['manifest']['cutoff']!=cutoff:raise ValueError('FINALITY_CUTOFF_MISMATCH')
    review=instant(snapshot['review']['reviewed_at']);floor=ready_after(calendar,cutoff)
    observations=[]
    for s in symbols:
        pair=snapshot['pairs'][s]
        if pair and cutoff in pair[1]:observations.append(instant(pair[1][cutoff]['observed_at']))
    # A final-close/scope endorsement cannot predate the price it endorses.
    # Static identity assertions may be older; this is the composite current
    # finality/action-coverage review,not an arbitrary elapsed-hour TTL.
    if review<floor or observations and review<max(observations):raise ValueError('STALE_FINALITY_REVIEW_PRECEDES_COMPLETION_OR_SOURCE')
    if review>=instant(now):raise ValueError('FINALITY_REVIEW_NOT_AVAILABLE')
    data=dict(cutoff=cutoff,reviewed_at=review.isoformat(),source_observed_at=max(observations).isoformat() if observations else None,
        calendar_hash=sha(calendar),source_hashes=snapshot['source_hashes'],minimum_completion=floor.isoformat())
    data['fingerprint']=sha(data);return data
