"""Independent action-record, source-basis and all-gates admission checks."""
import csv
import io
import json
import re
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from research.rama_live_covariance_extension.v1.core import ROOT, digest, read, risk_counts

OUT = ROOT/'outputs/rama_live_s2_reconciliation/v1'
HISTORY = ROOT/'outputs/rama_live_covariance_extension/v1'
RANK = ROOT/'outputs/rama_live_cutoff_extension/v1'


def now():
    return datetime.now(timezone.utc).isoformat()


def save(name, value):
    with (OUT/name).open('x') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def csv_rows(path):
    raw=Path(path).read_bytes()
    reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')),strict=True)
    if not reader.fieldnames or len(set(reader.fieldnames))!=len(reader.fieldnames):
        raise ValueError('ACTION_HEADER_INVALID')
    rows=list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError('ACTION_RECORD_INVALID')
    return raw,reader.fieldnames,rows


def record_key(row,header):
    return tuple(str(row[k]).strip() for k in header)


def page_rows(snapshot):
    return [line.split('\t') for line in snapshot['body'].splitlines()
            if '\t' in line and len(line.split('\t'))==9]


def reconcile_actions(old_path,new_path,first,last):
    raw1,h1,old=csv_rows(old_path);raw2,h2,new=csv_rows(new_path)
    if h1!=h2:
        raise ValueError('ACTION_SCHEMA_CHANGED')
    from research.rama_live_covariance_extension.v1.core import action_coverage
    scope=action_coverage(first,new,'2024-05-01','2026-01-15')
    a=Counter(record_key(r,h1) for r in old);b=Counter(record_key(r,h1) for r in new)
    added=[dict(zip(h1,key),multiplicity=n) for key,n in (b-a).items()]
    removed=[dict(zip(h1,key),multiplicity=n) for key,n in (a-b).items()]
    pages=[]
    for label,snapshot in [('first',first),('last',last)]:
        if snapshot['url']!=first['url']:
            raise ValueError('ACTION_PAGE_ORIGIN_MISMATCH')
        for marker in ['EQfromCA','EQtoCA','EQcompanyWrap','CorporateActionsEqtyPLbl']:
            expected=[r['value'] for r in first['visible_controls'] if marker in r['html']]
            actual=[r['value'] for r in snapshot['visible_controls'] if marker in r['html']]
            if len(expected)!=1 or actual!=expected:
                raise ValueError('PAGINATED_ACTION_SCOPE_CHANGED')
        observed=page_rows(snapshot);matches=[]
        for row in observed:
            # Text truncation is explicitly allowed only for the visible purpose
            # column; all other eight source fields must agree exactly.
            purpose=row[3].replace('...Read More','').strip()
            candidates=[n for n,r in enumerate(new,1)
                        if all(r[h2[i]].strip()==row[i].strip() for i in range(9) if i!=3)
                        and (r[h2[3]].strip()==row[3].strip()
                             or ('Read More' in row[3] and r[h2[3]].strip().startswith(purpose)))]
            matches.append(dict(observed=row,matching_csv_record_numbers=candidates))
        pages.append(dict(page=label,observed_rows=len(observed),matches=matches,
                          all_rows_reconciled=all(len(r['matching_csv_record_numbers'])==1 for r in matches)))
    match=re.search(r'Displaying\s+(\d+)-(\d+)\s+of\s+(\d+)\s+records',last['body'])
    tail_ok=bool(match and int(match[2])==int(match[3])==len(new)
                 and int(match[2])-int(match[1])+1==len(page_rows(last)))
    complete=scope['complete_observed_query'] and tail_ok and all(r['all_rows_reconciled'] for r in pages)
    return dict(status='PASS_OBSERVED_QUERY_RECONCILED' if complete else 'BLOCKED',
                old_rows=len(old),new_rows=len(new),visible_count=scope['visible_count'],
                old_physical_lines=len(raw1.splitlines()),new_physical_lines=len(raw2.splitlines()),
                old_duplicate_records=sum(n-1 for n in a.values()),new_duplicate_records=sum(n-1 for n in b.values()),
                added_records=added,removed_records=removed,unchanged_records=sum((a&b).values()),
                pages=pages,complete_observed_query=complete,
                discrepancy_explained_at_record_level=complete and bool(added) and not removed,
                original_omission_mechanism='UNKNOWN: export/version behavior; no independently demonstrated transport or backend cause',
                confidence='HIGH for observed query/record delta; no omniscient filing-completeness or original-publication claim',
                scope=scope,old_sha256=digest(old_path),new_sha256=digest(new_path))


def basis_diagnostics(official,provider):
    result=[]
    for field in ['open','high','low','close']:
        original=Decimal(str(official[field]));adjusted=Decimal(str(provider[field]))
        result.append(dict(field=field,official=str(original),provider=str(adjusted),
                           exact_half=str(original/2),provider_minus_half=str(adjusted-original/2),
                           twice_provider_minus_official=str(adjusted*2-original)))
    return dict(price_comparisons=result,
                quantity_multiplier=float(Decimal(str(provider['volume']))/Decimal(str(official['volume']))),
                exact_invertible_price_factor=all(Decimal(r['provider_minus_half'])==0 for r in result),
                deterministic_transformation_admitted=False,
                reason='Bonus factor does not document provider rounding, cash-equity close semantics or entire-history quantity policy')


def all_gates(gates,rank,at):
    deadline=datetime.fromisoformat(rank['signal_session']+'T09:15:00+05:30')
    observed=datetime.fromisoformat(rank['evaluated_at'])
    valid=observed<=at<deadline and rank['cutoff']=='2026-10-30' and rank['signal_session']=='2026-11-02'
    reasons=[name for name in ['A','B','C','D','E'] if gates.get(name,{}).get('status')!='PASS']
    if not valid:reasons.append('SAVED_SIGNAL_DECISION_WINDOW_INVALID')
    return dict(status='ELIGIBLE' if not reasons else 'BLOCKED',failed_gates=reasons,
                eligible_for_recorded_session=valid,decision_at=at.isoformat(),
                weights=None,covariance=None,current_optimizer_calls=0,current_estimator_calls=0)


def conditional_calculation(gates,rank,at,calibration,returns):
    result=all_gates(gates,rank,at)
    if result['status']=='BLOCKED':
        return result
    from research.rama_live_covariance_extension.v1.core import conditional_s2
    counts=risk_counts(returns,rank['eligible_symbols'])
    actual=conditional_s2(calibration,counts,rank,at,returns)
    return result|actual
