"""Causal endorsement of every consumed source observation,without a TTL."""
from research.prospective_b45.ledger import instant,sha
from research.monthly_b491.calendar import ready_after


def proof(snapshot,calendar,cutoff,symbols,*,now,consumed_start=None):
    if snapshot['manifest']['cutoff']!=cutoff:raise ValueError('FINALITY_CUTOFF_MISMATCH')
    review=instant(snapshot['review']['reviewed_at']);floor=ready_after(calendar,cutoff)
    dates=[r['date'] for r in calendar['sessions'] if r['date']<=cutoff]
    start=consumed_start or dates[-190]
    observations=[];scope={}
    for symbol in symbols:
        pair=snapshot['pairs'][symbol]
        if not pair:continue  # Missing data remains screened/unknown,never invented.
        scope[symbol]={}
        for version,bars in enumerate(pair):
            for date,row in bars.items():
                if start<=date<=cutoff:
                    stamp=instant(row['observed_at']);observations.append(stamp)
                    scope[symbol].setdefault(date,[]).append(dict(version=version,observed_at=stamp.isoformat(),bar_hash=sha(row['bar'])))
    if review<floor or observations and review<max(observations):raise ValueError('STALE_FINALITY_REVIEW_PRECEDES_CONSUMED_SOURCE')
    if review>=instant(now):raise ValueError('FINALITY_REVIEW_NOT_AVAILABLE')
    data=dict(cutoff=cutoff,reviewed_at=review.isoformat(),source_observed_at=max(observations).isoformat() if observations else None,
        calendar_hash=sha(calendar),source_hashes=snapshot['source_hashes'],minimum_completion=floor.isoformat(),
        consumed_start=start,consumed_observation_scope_hash=sha(scope))
    data['fingerprint']=sha(data);return data
