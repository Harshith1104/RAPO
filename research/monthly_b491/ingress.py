"""Hash-bound offline bridge from authorized candle receipts and scoped reviews.

No credentials or network IO. Genuine operation consumes new reviewed manifests
from the existing acquisition pipeline; fixture namespace can never be promoted.
"""
import math
from pathlib import Path
from urllib.parse import urlsplit
from urllib.parse import unquote

import numpy as np
import pandas as pd

from research.prospective_b45.data import normalize
from research.prospective_b45.ledger import instant,sha
from research.nse_data_recovery.controls import digest
from research.nse_direct_a35.data import screen_symbol
from research.protocol_b49.core import frame_payload
from research.protocol_b49.registry import read
from .calendar import stable_final_pair


def verify_ref(ref,hashes):
    path=Path(ref['file'])
    if path.name.startswith('.env') or path.is_symlink() or not path.is_file(): raise ValueError('SOURCE_PATH_REJECTED')
    if digest(path)!=ref['sha256']: raise ValueError('SOURCE_HASH_MISMATCH')
    hashes[str(path.resolve())]=ref['sha256']
    return path


def load_ref(ref,hashes):
    return read(verify_ref(ref,hashes))


def parse_pair(refs,key,hashes,now,namespace):
    if len(refs)!=2: raise ValueError('TWO_PROVIDER_RECEIPTS_REQUIRED')
    pairs=[]
    for ref in refs:
        meta=load_ref(ref,hashes)
        if meta['namespace']!=namespace or meta['http_status']!=200 or instant(meta['retrieved_at'])>=instant(now):
            raise ValueError('RECEIPT_NAMESPACE_HTTP_OR_TIMING_INVALID')
        if meta.get('instrument_key')!=key:raise ValueError('RECEIPT_INSTRUMENT_KEY_MISMATCH')
        u=urlsplit(meta['source_url'])
        if namespace=='REAL_OBSERVATION' and (u.scheme!='https' or u.hostname!='api.upstox.com' or 'historical-candle' not in u.path or u.query):
            raise ValueError('PROVIDER_SOURCE_NOT_ALLOWLISTED')
        if namespace=='REAL_OBSERVATION' and (key not in unquote(u.path) or '/days/1/' not in u.path):
            raise ValueError('PROVIDER_INSTRUMENT_OR_FREQUENCY_MISMATCH')
        body=load_ref(dict(file=meta['payload_file'],sha256=meta['payload_sha256']),hashes)
        if body.get('status')!='success': raise ValueError('PROVIDER_UNSUCCESSFUL')
        bars={}
        for v in body.get('data',{}).get('candles',[]):
            b=normalize(v,key);t=b['session_date']
            if t in bars: raise ValueError('DUPLICATE_PROVIDER_SESSION')
            bars[t]=dict(bar=b,observed_at=meta['retrieved_at'])
        if not bars: raise ValueError('EMPTY_PROVIDER_DAILY_HISTORY')
        pairs.append(bars)
    return pairs


def load_snapshot(path,p,calendar,*,now,namespace):
    hashes={}; path=Path(path)
    manifest=load_ref(dict(file=str(path),sha256=digest(path)),hashes)
    if manifest.get('schema_version')!='B491_SOURCE_SNAPSHOT_V1' or manifest['namespace']!=namespace:
        raise ValueError('SNAPSHOT_NAMESPACE_OR_VERSION')
    review=load_ref(manifest['review'],hashes)
    if review['namespace']!=namespace or review['schema_version']!='B491_SCOPED_REVIEW_V1' or instant(review['reviewed_at'])>=instant(now):
        raise ValueError('SCOPED_REVIEW_NOT_AVAILABLE')
    for ref in review['source_refs']:verify_ref(ref,hashes)
    if not review['source_refs']: raise ValueError('REVIEW_SOURCE_ATTRIBUTION_MISSING')
    records=review['rows']; mapping={r['symbol']:r for r in p['population']}
    if len(records)!=40 or len({r['symbol'] for r in records})!=40 or {r['symbol'] for r in records}!=set(mapping):
        raise ValueError('FULL40_REVIEW_REQUIRED')
    if len(manifest['series'])!=40 or len({r['symbol'] for r in manifest['series']})!=40 or {r['symbol'] for r in manifest['series']}!=set(mapping):
        raise ValueError('FULL40_SOURCE_DIAGNOSTIC_REQUIRED')
    cutoff=manifest['cutoff'];dates=[r['date'] for r in calendar['sessions'] if r['date']<=cutoff]
    if len(dates)<190 or cutoff!=dates[-1]:raise ValueError('CALENDAR_LOOKBACK_UNSUPPORTED')
    history=dates[-190:];index=pd.to_datetime(dates);panels={};rows=[];pairs_by={};bar_hashes={};notes={};final_masks={}
    for item in records:
        s=item['symbol'];key=mapping[s]['instrument_key'];r=dict(item);blockers=list(r.get('blockers',[]))
        if r['instrument_key']!=key: blockers.append('ISIN_EVIDENCE_MISMATCH')
        if r.get('origin_verified') is not True: blockers.append('SOURCE_PROVENANCE_UNVERIFIED')
        if r.get('cutoff')!=cutoff: blockers.append('MIXED_CUTOFF_REVIEW')
        for k in ['identity','basis','actions']:
            if not r[k].get('source_refs'):blockers.append(k.upper()+'_SOURCE_REFERENCE_MISSING')
            elif any(str(Path(f).resolve()) not in hashes for f in r[k]['source_refs']):
                blockers.append(k.upper()+'_SOURCE_NOT_BOUND_TO_REVIEW')
        events=r['actions'].get('events',[])
        if any(not e.get('ex_date') or e.get('event_type') not in ['Dividend','BuyBack'] for e in events):
            blockers.append('UNRESOLVED_CORPORATE_ACTION')
        source=next(q for q in manifest['series'] if q['symbol']==s)
        pairs=[]
        try:
            if source.get('cutoff')!=cutoff:raise ValueError('MIXED_SOURCE_CUTOFF')
            pairs=parse_pair(source['receipts'],key,hashes,now,namespace)
            if source.get('history_receipts'):
                history_pair=parse_pair(source['history_receipts'],key,hashes,now,namespace)
                pairs=[history_pair[n]|pairs[n] for n in [0,1]]
        except (ValueError,OSError,KeyError) as ex:
            # Preserve diagnostic row; unavailable/changed source cannot become
            # an eligible stock or contribute invented prices to the basket.
            blockers.append('INVALID_OR_UNAVAILABLE_PROVIDER_SOURCE')
        a,b=pairs if pairs else ({},{})
        cls=r.get('closing_class','UNKNOWN');final=r.get('final_daily_close_supported') is True
        current=stable_final_pair(calendar,cutoff,a.get(cutoff),b.get(cutoff),security_class=cls,final_review=final,now=now)
        if not current:blockers.append('CURRENT_FINAL_DAILY_BAR_PENDING')
        f=pd.DataFrame([b.get(t,{}).get('bar',{}) for t in dates],index=index)
        for k in ['open','high','low','close','volume']:f[k]=pd.to_numeric(f[k] if k in f else pd.Series(np.nan,index=index),errors='coerce')
        f['isin']=mapping[s]['isin'];f['prev_close']=np.nan
        returns,flags=screen_symbol(f,pd.DataFrame({'ex_date':[e['ex_date'] for e in events if e.get('ex_date')]}),index)
        # Keep prior screening exactly; require identical historical source
        # revisions where both copies actually supply the consumed bar.
        changed=[t for t in history if t in a and t in b and a[t]['bar']!=b[t]['bar']]
        if changed:blockers.append('DELAYED_PROVIDER_REVISION_REQUIRES_NEW_STABLE_PAIR')
        rr=returns.loc[pd.to_datetime(history)].copy();rr.iloc[0]=np.nan;panels[s]=rr
        r.update(completed_pair=current,cutoff=cutoff,integrity_ok=not changed,
            observed_at=b.get(cutoff,{}).get('observed_at',review['reviewed_at']),blockers=blockers)
        rows.append(r);pairs_by[s]=pairs;notes[s]=blockers
        bar_hashes[s]={t:sha(b[t]['bar']) for t in history if t in b}
        final_masks[s]={str(t.date()):bool(v) for t,v in flags.admitted.items()}
    returns=pd.DataFrame(panels,index=pd.to_datetime(history))
    evidence=dict(rows=rows,rows_hash=sha(rows),returns_hash=sha(frame_payload(returns)),source_hashes=hashes,
        reviewed_at=review['reviewed_at'],anchor_closes={s:float(pairs_by[s][1][cutoff]['bar']['close']) for s in pairs_by if pairs_by[s] and cutoff in pairs_by[s][1]},
        namespace=namespace)
    return dict(manifest=manifest,review=review,returns=returns,evidence=evidence,pairs=pairs_by,
                bar_hashes=bar_hashes,mask=final_masks,notes=notes,source_hashes=hashes)
