"""Known corrections survive incomplete/contradictory sibling evidence."""
from pathlib import Path
from research.safety_b493.semantics import dependencies,supported
from research.prospective_b45.ledger import sha,instant

KNOWN_ACTIONS={'dividend','buyback','split','bonus','rights','demerger','merger'}


def event_valid(event):
    date=event.get('ex_date')
    try:
        from datetime import date as Date
        Date.fromisoformat(date)
    except (TypeError,ValueError):return False
    return str(event.get('event_type','')).replace(' ','').lower() in KNOWN_ACTIONS


def assess(snapshot,candidate,*,now):
    old=candidate['consumed_dependencies'];current=dependencies(snapshot,candidate)
    rows={r['symbol']:r for r in snapshot['evidence']['rows']};dates=sorted(next(iter(old.values()))['raw_bars'])
    start,end=dates[0],candidate['cutoff'];known={};unknown={};evidence_states={}
    bound=set(snapshot['source_hashes']);available=instant(snapshot['review']['reviewed_at'])<instant(now)
    for symbol,before in old.items():
        after=current[symbol];row=rows[symbol];k=[];u=[];states={}
        origin=available and row.get('origin_verified') is True and row['instrument_key']==candidate['instrument_keys'][symbol]
        for kind in ['identity','basis','actions']:
            value=row[kind];refs=value.get('source_refs',[])
            attributed=origin and bool(refs) and all(str(Path(f).resolve()) in bound for f in refs)
            complete=attributed and supported(value,start,end) and all(value.get(flag,True) is True for flag in ['coverage_complete','export_complete','correction_evidence_complete'])
            if not attributed:states[kind]='UNAVAILABLE_OR_UNATTRIBUTED';u.append(kind.upper()+'_UNAVAILABLE_OR_UNATTRIBUTED')
            elif not complete:states[kind]='INCOMPLETE_OR_CONTRADICTORY';u.append(kind.upper()+'_INCOMPLETE_OR_CONTRADICTORY')
            else:states[kind]='VERIFIED_SCOPED_SUPPORT'
            if complete and before['support'][kind]!=after['support'][kind]:k.append(kind.upper()+'_SCOPED_SEMANTICS_CORRECTED')
            if kind=='actions':
                valid=[e for e in after['events'] if event_valid(e)]
                unsupported=[e for e in after['events'] if not event_valid(e)]
                if unsupported:u.append('ACTION_EXPORT_CONTAINS_UNSUPPORTED_OR_CONTRADICTORY_RECORDS');states[kind]='CONTRADICTORY_WITH_KNOWN_FACTS' if valid else 'CONTRADICTORY'
                old_events={sha(e) for e in before['events']};valid_events={sha(e) for e in valid}
                # Positive knowledge is assessed individually,not gated by all
                # sibling records or unrelated raw-source completeness.
                if attributed and valid_events-old_events:k.append('POSITIVE_ACTION_CORRECTION')
                if complete and not unsupported and old_events-{sha(e) for e in after['events']}:k.append('REVIEWED_ACTION_CORRECTION_REMOVAL')
        pair=snapshot['pairs'][symbol]
        for date,previous in before['raw_bars'].items():
            actual=after['raw_bars'][date]
            if actual is None:u.append('CONSUMED_RAW_SOURCE_MISSING');continue
            stable=pair and date in pair[0] and pair[0][date]['bar']==pair[1][date]['bar']
            if not stable:u.append('RAW_REVISION_CONFLICTING');continue
            if previous is not None and actual!=previous:k.append('CONSUMED_RAW_BAR_CORRECTION')
        if not u and before['admitted_mask']!=after['admitted_mask']:k.append('CONSUMED_ADMISSION_MASK_CORRECTION')
        if k:known[symbol]=sorted(set(k))
        if u:unknown[symbol]=sorted(set(u))
        evidence_states[symbol]=states
    state='KNOWN_CORRECTION_WITH_UNKNOWN_COMPONENTS' if known and unknown else 'KNOWN_CORRECTION' if known else 'UNKNOWN_OR_INCOMPLETE' if unknown else 'VERIFIED_NO_RELEVANT_CHANGE'
    return dict(state=state,changed=bool(known),incomplete=bool(unknown),known_corrections=known,unknown_components=unknown,
        evidence_states=evidence_states,old_fingerprint=sha(old),new_fingerprint=sha(current),current_evaluation_eligible=not known and not unknown,
        effective_scope=dict(start=start,end=end),source_reviewed_at=snapshot['review']['reviewed_at'])
