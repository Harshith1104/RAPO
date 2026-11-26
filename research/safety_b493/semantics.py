"""Scoped consumed-input dependencies, independent of later source file names."""
from research.prospective_b45.ledger import sha


def scoped_support(value,start,end):
    # Clip coverage to the CONSUMED scope: a routine later coverage extension
    # is not a correction. Sub-interval corrections only affect overlaps.
    spans=value.get('intervals',[value]);parts=[]
    for span in spans:
        a=max(start,span.get('start','9999'));b=min(end,span.get('end',''))
        if a>b:continue
        parts.append(dict(start=a,end=b,supported=span.get('supported') is True,
            semantics={k:span[k] for k in ['isin','instrument_key','unit','basis','adjustment_convention','evidence_revision'] if k in span}))
    return sorted(parts,key=lambda x:(x['start'],x['end']))


def supported(value,start,end):
    spans=scoped_support(value,start,end)
    return bool(value.get('supported') is True and value.get('source_refs') and spans
        and spans[0]['start']==start and spans[-1]['end']==end
        and all(v['supported'] for v in spans)
        and all(a['end']>=b['start'] for a,b in zip(spans,spans[1:])))


def dependencies(snapshot,candidate):
    dates=[r['date'] for r in candidate['calendar_sessions_at_commit'] if r['date']<=candidate['cutoff']][-190:]
    start,end=dates[0],candidate['cutoff'];rows={r['symbol']:r for r in snapshot['evidence']['rows']};result={}
    all_dates=sorted(snapshot['mask'][candidate['eligible'][0]])
    for s in candidate['eligible']:
        row=rows[s];pair=snapshot['pairs'][s];bars=pair[1] if pair else {}
        events=[]
        for event in row['actions'].get('events',[]):
            date=event.get('ex_date','');following=next((d for d in all_dates if d>date),None)
            if date<=end and (date>=start or following and following>=start):
                events.append(event)
        # Invalid current provenance or attribution also makes a purported
        # historical correction unusable, not a new qualified dependency.
        support={k:scoped_support(row[k],start,end) for k in ['identity','basis','actions']}
        result[s]=dict(instrument_key=row['instrument_key'],origin_verified=row.get('origin_verified') is True,
            support=support,events=sorted(events,key=sha),
            raw_bars={d:sha(bars[d]['bar']) if d in bars else None for d in dates},
            admitted_mask={d:snapshot['mask'][s].get(d,False) for d in dates},
            historical_support_ok=all(supported(row[k],start,end) for k in support))
    return result


def compare_dependencies(old,new):
    changes={}
    for symbol,before in old.items():
        after=new.get(symbol,{})
        reasons=[k.upper()+'_REVISED_OR_UNSUPPORTED' for k in before if before[k]!=after.get(k)]
        if reasons:changes[symbol]=reasons
    return dict(changed=bool(changes),affected=changes,old_fingerprint=sha(old),new_fingerprint=sha(new),
        consequence='INVALIDATE_SHARED_INPUT_BASKET' if changes else 'NO_RELEVANT_INPUT_CHANGE')
