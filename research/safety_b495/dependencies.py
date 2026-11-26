"""Independent known corrections and unknown evidence; no unknown erasure."""
from pathlib import Path
from research.safety_b493.semantics import dependencies,scoped_support,supported
from research.prospective_b45.ledger import sha,instant


def assess(snapshot,candidate,*,now):
    old=candidate['consumed_dependencies'];new=dependencies(snapshot,candidate)
    rows={r['symbol']:r for r in snapshot['evidence']['rows']};dates=sorted(next(iter(old.values()))['raw_bars'])
    start,end=dates[0],candidate['cutoff'];known={};unknown={}
    bound=set(snapshot['source_hashes']);review_available=instant(snapshot['review']['reviewed_at'])<instant(now)
    for s,before in old.items():
        after=new[s];row=rows[s];k=[];u=[]
        origin=review_available and row.get('origin_verified') is True and row['instrument_key']==candidate['instrument_keys'][s]
        for kind in ['identity','basis','actions']:
            value=row[kind];refs=value.get('source_refs',[])
            attributed=origin and bool(refs) and all(str(Path(f).resolve()) in bound for f in refs)
            complete=attributed and supported(value,start,end) and all(value.get(flag,True) is True for flag in ['coverage_complete','export_complete','correction_evidence_complete'])
            if not complete:u.append(kind.upper()+'_EVIDENCE_INCOMPLETE_OR_UNSUPPORTED')
            if complete and before['support'][kind]!=after['support'][kind]:k.append(kind.upper()+'_SCOPED_SEMANTICS_CORRECTED')
            if kind=='actions':
                old_events={sha(e) for e in before['events']};new_events={sha(e) for e in after['events']}
                # An incomplete export cannot establish an absence. A positive
                # source-bound effective event can still establish a correction.
                valid_events=all(e.get('ex_date') and e.get('event_type') in ['Dividend','BuyBack'] for e in after['events'])
                if attributed and valid_events and new_events-old_events:k.append('POSITIVE_ACTION_CORRECTION')
                if complete and old_events-new_events:k.append('REVIEWED_ACTION_CORRECTION_REMOVAL')
        pair=snapshot['pairs'][s]
        for date,previous in before['raw_bars'].items():
            current=after['raw_bars'][date]
            if current is None:u.append('CONSUMED_RAW_SOURCE_MISSING');continue
            stable=pair and date in pair[0] and pair[0][date]['bar']==pair[1][date]['bar']
            if not stable:u.append('RAW_REVISION_CONFLICTING');continue
            if previous is not None and current!=previous:k.append('CONSUMED_RAW_BAR_CORRECTION')
        # Masks are known only with the relevant raw support available. Action
        # corrections above do NOT depend on this completeness condition.
        if not u and before['admitted_mask']!=after['admitted_mask']:k.append('CONSUMED_ADMISSION_MASK_CORRECTION')
        if k:known[s]=sorted(set(k))
        if u:unknown[s]=sorted(set(u))
    state='KNOWN_CORRECTION_WITH_UNKNOWN_COMPONENTS' if known and unknown else 'KNOWN_CORRECTION' if known else 'UNKNOWN_OR_INCOMPLETE' if unknown else 'VERIFIED_NO_RELEVANT_CHANGE'
    return dict(state=state,changed=bool(known),incomplete=bool(unknown),known_corrections=known,unknown_components=unknown,
        old_fingerprint=sha(old),new_fingerprint=sha(new),current_evaluation_eligible=not known and not unknown,
        effective_scope=dict(start=start,end=end),source_reviewed_at=snapshot['review']['reviewed_at'])
