"""Pure validation primitives. No network, accounts, ledger writes or fitting."""
from datetime import date,timedelta
import math
import numpy as np
from research.prospective_b45.ledger import instant,sha
from research.rama_rank.core import FEATURES,inputs

PROCESSING='B48_EVENT_SCREENED_PROSPECTIVE_V1'

def reconcile_events(provider,official,symbol):
    """Deduplicate evidence, preserve conflicts, supplement missing official dates.

    Missing cash amounts need not block a known raw-return exclusion date.
    Same ex-date final/special entitlements are distinct records but one mask.
    """
    result=[];seen=set();used=set()
    for p in provider:
        e=dict(p,symbol=symbol,reconciliation='PROVIDER_ONLY',official_refs=[])
        candidates=[(i,f) for i,f in enumerate(official) if f['symbol']==symbol and f['event_type']==p['event_type'] and f.get('amount')==p.get('amount')]
        exact=[(i,f) for i,f in candidates if f.get('ex_date') and f['ex_date']==p.get('ex_date')]
        if exact:
            i,f=exact[0];used.add(i);e['official_refs']=[f['source_url']];e['reconciliation']='OFFICIAL_TERMS_CORROBORATED'
            if p.get('record_date')!=f.get('record_date'):
                e['provider_record_date']=p.get('record_date');e['record_date']=f.get('record_date');e['reconciliation']='OFFICIAL_RECORD_DATE_CORRECTED'
            e['official_evidence_hash']=f.get('evidence_sha256')
        elif any(f.get('ex_date') and p.get('ex_date') and abs((date.fromisoformat(f['ex_date'])-date.fromisoformat(p['ex_date'])).days)<=7 for _,f in candidates):
            e['reconciliation']='EX_DATE_CONFLICT';e['official_refs']=[f['source_url'] for _,f in candidates]
        elif candidates:e['reconciliation']='PARTIAL_OFFICIAL_TERMS_EX_DATE_UNRESOLVED';e['official_refs']=[f['source_url'] for _,f in candidates]
        key=(symbol,e.get('event_type'),e.get('ex_date'),e.get('amount'),e.get('ratio'),e.get('terms',{}).get('dividend type'))
        if key in seen:continue
        seen.add(key);result.append(e)
    for i,f in enumerate(official):
        if i in used or f['symbol']!=symbol or not f.get('ex_date'):continue
        key=(symbol,f['event_type'],f['ex_date'],f.get('amount'),f.get('ratio'),None)
        if any(e['event_type']==f['event_type'] and e.get('ex_date')==f['ex_date'] and e.get('amount')==f.get('amount') for e in result):continue
        result.append(dict(f,reconciliation='SUPPLEMENTED_OFFICIAL_EVENT',official_refs=[f['source_url']]))
    return result

def stable_pair(first,second,meta1,meta2,session):
    if session not in first or session not in second or first[session]!=second[session]:return False
    a,b=instant(meta1['retrieved_at']),instant(meta2['retrieved_at']);close=instant(session+'T16:00:00+05:30')
    return a>=close and b>=close and (b-a).total_seconds()>=2

def available_before(observations,preview_at):
    now=instant(preview_at)
    return bool(observations) and all(instant(x)<now for x in observations)

def interval_supported(evidence,isin,start,end):
    """A current point or fiscal-year label is not an effective identity interval."""
    return bool(evidence and evidence.get('kind')=='SUPPORTED_EFFECTIVE_INTERVAL' and evidence.get('isin')==isin and evidence.get('start','9999')<=start and evidence.get('end','')>=end and evidence.get('source_refs'))

def source_basis(anchors,*,documented_basis,window_start,window_end):
    if documented_basis!='UNADJUSTED_CONSISTENT_PRICE_RETURN':return False
    # A typed independent interval attestation is required; no count of isolated
    # matching closes automatically certifies the entire adjustment convention.
    return any(a.get('independent_origin') and a.get('kind')=='SUPPORTED_BASIS_INTERVAL' and a.get('start','9999')<=window_start and a.get('end','')>=window_end and a.get('source_refs') for a in anchors)

def price_scale(reference,observed):
    a,b=np.asarray(reference,float),np.asarray(observed,float)
    if a.shape!=b.shape or a.size<2 or not np.isfinite(a).all() or not np.isfinite(b).all() or min(a.min(),b.min())<=0:raise ValueError('invalid comparison')
    ratios=b/a;median=float(np.median(ratios));spread=float(np.max(np.abs(ratios-median)))
    return dict(median_ratio=median,max_ratio_deviation=spread,constant_scale=bool(spread<1e-4),unit_match=bool(np.max(np.abs(a-b))<=.011),
        adjustment_convention_certified=False)

def frozen_preview(returns,rows,spec,protocol,*,cutoff,signal_session,preview_at,source_availability):
    """Guarded preview only; does not authorize/commit any genuine prediction."""
    if protocol.get('processing_version')!=PROCESSING or protocol.get('status')!='REVIEWED_PREVIEW_ONLY':raise ValueError('PROCESSING_VERSION_NOT_REVIEWED')
    if spec.get('feature_names')!=FEATURES or spec.get('minimum_stocks')!=15 or spec.get('minimum_history')!=126 or sha(spec['artifact'])!=spec.get('artifact_hash'):raise ValueError('FROZEN_MODEL_OR_SCHEMA_CHANGED')
    if not available_before(source_availability,preview_at):raise ValueError('INPUT_OBSERVED_AFTER_PROPOSED_SIGNAL')
    now=instant(preview_at)
    if now>=instant(signal_session+'T09:15:00+05:30') or now<=instant(cutoff+'T16:00:00+05:30'):raise ValueError('PREVIEW_WINDOW_INVALID')
    if signal_session<=cutoff:raise ValueError('SIGNAL_CUTOFF_ORDER')
    assets=[r['symbol'] for r in rows if r.get('data_qualified') and r.get('cutoff')==cutoff and r.get('current_completed_bar') and not r.get('blockers')]
    if len(set(assets))!=len(assets) or len(assets)<15 or any(s not in spec['universe'] or s not in returns for s in assets):raise ValueError('TOO_FEW_OR_INVALID_COHERENT_INPUTS')
    # Only data-qualified observations enter cross-sectional features/basket.
    r=returns[assets].loc[:cutoff].copy()
    if str(r.index[-1].date())!=cutoff:raise ValueError('CURRENT_COMPLETED_CUTOFF_MISSING')
    import pandas as pd
    r=r.reindex(r.index.append(pd.DatetimeIndex([signal_session])))
    x,e=inputs(r);assets=[s for s in assets if bool(e.loc[signal_session,s])]
    if len(assets)<15:raise ValueError('TOO_FEW_FROZEN_FEATURES')
    matrix=np.array([[x[n].loc[signal_session,s] for n in FEATURES] for s in assets])
    if not np.isfinite(matrix).all():raise ValueError('NONFINITE_FROZEN_FEATURES')
    a=spec['artifact'];z=np.c_[np.where(np.isnan(matrix),a['imputation'],matrix),np.isnan(matrix)[:,a['indicator_indices']]]
    y=((z-np.asarray(a['scale_mean']))/np.asarray(a['scale']))@np.asarray(a['coef'])+a['intercept']
    if not np.isfinite(y).all():raise ValueError('NONFINITE_SCORES')
    return dict(status='INFERENCE_VERIFIED_PREVIEW_ONLY',scores={s:float(v) for s,v in zip(assets,y)},input_hash=sha(dict(assets=assets,matrix=matrix.tolist())),model_hash=spec['artifact_hash'],processing_version=PROCESSING,
        preview_at=now.isoformat(),cutoff=cutoff,signal_session=signal_session,recorded=False,recorder='OFF',genuine_predictions=0,genuine_outcomes=0,trading=False)
