"""Build pinned evidence and make one conditional current shadow attempt.

No API/account creation, network calls, archived-score replay, fitting, ledger
append, activation or order method is reachable from this runner.
"""
import contextlib,io,json,hashlib
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import pandas as pd
from paper_trading.b3_config import ROOT
from paper_trading.qualified_rank_history import (EvidenceStore,EvidenceRef,ScopeReview,
    DailyObservation,StockHistory,AdmissionContext,QualifiedRankHistory)
from research.rama_live_signal_qualification.v1.acquire import OUT,save

PARENT=ROOT/'outputs/b4_8/provenance_closure_v3'
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def body_hash(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def verify_parent():
    seal=read(PARENT/'completion_receipt.json')
    bad=[p for p,h in seal['sha256'].items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    if bad:raise ValueError('PARENT_QUALIFICATION_SEAL_CHANGED:'+repr(bad))
    return seal

def build_context(at=None,*,write_manifest=False):
    verify_parent()
    # This reconstructs actual saved price observations and screened returns,
    # not the saved score exports. No prior preview score file is read here.
    from research.qualification_b48.review_v3 import reconstruct
    from research.qualification_b46.audit import schedule
    from research.nse_direct_a35.data import screen_symbol
    old_returns,flags,frames,events,masks,register=reconstruct()
    base=ROOT/'outputs/b4_8/v1'
    # Use the exact freeze snapshot used by the authenticated V3 review. The
    # older root copy pins two superseded pre-repair processing files.
    freeze=ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json'
    frozen=read(freeze);spec=frozen['payload']
    reviews={r['symbol']:r for r in read(PARENT/'interval_price_identity_review.json')}
    previous={r['symbol']:r for r in read(PARENT/'forty_stock_evidence_matrix.json')}
    policy=read(PARENT/'reviewed_preview_policy.json')
    identity=read(OUT/'current_identity.json') if (OUT/'current_identity.json').is_file() else dict(instruments={},observed_at=None)
    pilot=read(OUT/'pilot_snapshots.json') if (OUT/'pilot_snapshots.json').is_file() else []
    acquisition=read(OUT/'acquisition_summary.json')
    dates=schedule()+['2026-10-26','2026-10-27','2026-10-28','2026-10-29','2026-10-30','2026-11-02']
    dates=sorted(set(dates));cut='2026-10-30';signal='2026-11-02'
    # The schedule is reviewed, not claimed to be a realized future session.
    calendar=OUT/'calendar_review.json'
    if not calendar.exists():
        if not write_manifest:raise ValueError('CALENDAR_REVIEW_NOT_PREPARED')
        save('calendar_review.json',dict(reviewed_at=datetime.now(timezone.utc).isoformat(),
            representation='Reviewed official public schedule extraction plus retained repaired session prefix',
            sources=['https://nsearchives.nseindia.com/content/circulars/CMTR71775.pdf',
                'https://nsearchives.nseindia.com/content/circulars/CMTR76941.pdf',
                'https://www.nseindia.com/static/market-data/market-timings'],
            prefix_source='research.qualification_b46.audit.schedule',regular_extension=dates[-6:],
            cutoff=cut,signal_session=signal,signal_open=signal+'T09:15:00+05:30',cutoff_close=cut+'T15:30:00+05:30',
            special_session_next='2026-11-08',future_realized=False,original_source_publication_inferred=False,
            limitation='Scheduled regular dates, not provider-open status or permission to execute. Recheck before any later explicit attempt.'))
    calendar_data=read(calendar)
    pins=read(OUT/'preservation_baseline.json')['sha256'].copy()
    def ref(path,observed):
        path=Path(path);name=str(path.relative_to(ROOT));h=digest(path);pins[name]=h
        return EvidenceRef(name,h,observed)
    review_at=read(PARENT/'timestamped_independent_verification_receipt.json')['recorded_at']
    common=(ref(PARENT/'interval_price_identity_review.json',policy['reviewed_at']),
            ref(base/'normalized_bars.json',review_at),ref(base/'source_evidence_register.json',review_at))
    model_ref=ref(ROOT/'outputs/b4_3/v2/models/ridge_2023.json',frozen['created_at'])
    freeze_ref=ref(freeze,frozen['created_at'])
    code_refs=tuple(ref(Path(p),frozen['created_at']) for p in spec['code_hashes'])
    calendar_ref=ref(calendar,calendar_data['reviewed_at'])
    histories=[];overlap=[]
    snapshots={}
    if len(pilot)==2:
        for i,entry in enumerate(pilot,1):
            r=entry['receipt'];path=ROOT/r['file']
            if digest(path)!=r['sha256']:raise ValueError('NEW_PILOT_SOURCE_HASH_CHANGED')
            receipt_path=OUT/f'requests/ICICIBANK.daily.{i}.json'
            snapshots[i]=(entry,ref(path,r['retrieved_at']),ref(receipt_path,r['retrieved_at']))
    for symbol,key in spec['universe'].items():
        old=previous[symbol];review=reviews[symbol];isin=key.split('|')[1]
        f=frames[symbol].copy();available=old['source_availability'];refs=list(common)
        stable_first=stable_second=None;conflicts=[]
        current=identity['instruments'].get(symbol,{}).get('current_identity')
        current_key=current['instrument_key'] if current else key
        current_isin=current['isin'] if current else isin
        current_ref=ref(OUT/'current_identity.json',identity['observed_at']) if current else None
        permission_ref=ref(base/'source_evidence_register.json',review_at)
        if symbol=='ICICIBANK' and len(snapshots)==2:
            first,second=snapshots[1][0],snapshots[2][0]
            by_first={b['session_date']:b for b in first['bars']};by_second={b['session_date']:b for b in second['bars']}
            if set(by_first)!=set(by_second) or any(by_first[d]!=by_second[d] for d in by_first):conflicts.append('TWO_CURRENT_HISTORY_RESPONSES_DIFFER')
            for date,row in by_second.items():
                t=pd.Timestamp(date)
                if t in f.index and pd.notna(f.loc[t,'close']):
                    for field in ['open','high','low','close','volume']:
                        if float(f.loc[t,field])!=float(row[field]):conflicts.append(date+':'+field)
                    overlap.append(dict(symbol=symbol,session=date,exact_OHLCV_match=not any(c.startswith(date+':') for c in conflicts)))
            f=pd.DataFrame(second['bars']).set_index('session_date');f.index=pd.to_datetime(f.index);f=f.sort_index()
            f['isin']=current_isin;f['prev_close']=np.nan
            available=second['receipt']['retrieved_at'];refs.extend([snapshots[1][1],snapshots[1][2],snapshots[2][1],snapshots[2][2]])
            permission_ref=snapshots[2][2]
            if cut in by_first and cut in by_second:
                a,b=by_first[cut],by_second[cut]
                stable_first=DailyObservation(cut,key,a['close'],first['receipt']['retrieved_at'],body_hash(a))
                stable_second=DailyObservation(cut,key,b['close'],second['receipt']['retrieved_at'],body_hash(b))
        event_dates=tuple(review['event_mask']['effective_dates'])
        full_index=pd.to_datetime(dates[:-1])
        for field in ['open','high','low','close','volume']:
            if field not in f:f[field]=np.nan
        f['isin']=current_isin;f['prev_close']=np.nan
        r,quality=screen_symbol(f,pd.DataFrame({'ex_date':event_dates}),full_index)
        # Keep first-return exclusions and masks from the previous sealed review.
        for date,value in old_returns[symbol].items():
            if pd.isna(value) and date in r.index:r.loc[date]=np.nan
        closes=[]
        for t,row in f.iterrows():
            if pd.isna(row['close']):continue
            content={n:float(row[n]) for n in ['open','high','low','close','volume']}
            h=body_hash(content)
            if stable_second and str(t.date())==cut:h=stable_second.content_sha256
            closes.append(DailyObservation(str(t.date()),str(row.get('instrument_key',key)),float(row['close']),available,h))
        def scoped(value,kind):
            return ScopeReview(value['start'],value['end'],value['kind']=='SUPPORTED_'+kind+'_INTERVAL',
                (common[0],),isin=value.get('isin'),basis='UNADJUSTED_CONSISTENT_PRICE_RETURN' if kind=='BASIS' else None)
        identity_scope=scoped(review['typed_identity_review'],'EFFECTIVE')
        basis_scope=scoped(review['typed_basis_review'],'BASIS')
        action_scope=ScopeReview('2026-01-16','2026-10-23',old['action_coverage_supported'],
            (ref(PARENT/'action_export_coverage_receipt.json',policy['reviewed_at']),))
        unsupported=tuple(str(x) for x in review['unsupported_structural_events'])
        histories.append(StockHistory(symbol,current_isin,current_key,r,tuple(closes),identity.get('observed_at') if current else None,
            current_ref,identity_scope,basis_scope,action_scope,tuple(refs),True,permission_ref,
            stable_first,stable_second,event_dates,unsupported,tuple(sorted(set(conflicts)))))
    ctx=AdmissionContext(at or datetime.now(timezone.utc),cut,signal,tuple(dates),calendar_data['cutoff_close'],
        calendar_data['signal_open'],calendar_ref,spec,model_ref,freeze_ref,code_refs)
    if write_manifest:
        # Bind all acquisition/probe receipts, not secret configuration contents.
        for p in (OUT/'requests').glob('*.json'):pins[str(p.relative_to(ROOT))]=digest(p)
        save('input_manifest.json',dict(schema='QUALIFIED_RANK_INPUT_PINS_V1',sha256=pins,
            prior_scope=['2026-01-16','2026-10-23'],new_requested_cutoff=cut,prior_preview_scores_read=False))
        save('overlap_reconciliation.json',dict(comparisons=overlap,conflicts=[dict(symbol=h.symbol,conflicts=h.source_conflicts) for h in histories if h.source_conflicts]))
    else:
        pinned=read(OUT/'input_manifest.json')['sha256']
        if any(pinned.get(p)!=h for p,h in pins.items()):raise ValueError('INPUT_BINDING_CHANGED')
    return ctx,histories,EvidenceStore(ROOT,pins)

def main():
    ctx,histories,store=build_context(write_manifest=True)
    result=QualifiedRankHistory(store).attempt(ctx,histories)
    save('admission_result.json',result)
    save('history_inventory.json',dict(archived_normalized_upstox_rows=7956,prior_qualified_symbols_for_old_scope=33,
        prior_preview_reused_as_current=False,prior_qualification_discarded=False,
        current_mapped_frozen_symbols=sum(h.current_identity_ref is not None for h in histories),
        current_stable_cutoff_symbols=sum(h.stable_second is not None for h in histories),
        identities_with_current_interval=sum(h.identity.end>=ctx.cutoff for h in histories),
        basis_reviews_with_current_interval=sum(h.price_basis.end>=ctx.cutoff for h in histories),
        action_reviews_with_current_interval=sum(h.actions.end>=ctx.cutoff for h in histories),
        current_data_qualified=result['eligible_count'],new_provider_observations=read(OUT/'acquisition_summary.json'),
        current_signal_computed=result['current_signal_computed'],model_inference_calls=1 if result['current_signal_computed'] else 0,
        feature_clock_window=result['rows'][0]['history_window'],evaluation_at=ctx.evaluated_at.isoformat(),
        official_scope_extension_unavailable=True))
    print(json.dumps(dict(status=result['status'],current_signal_computed=result['current_signal_computed'],eligible=result['eligible_count'],
        cutoff=ctx.cutoff,signal_session=ctx.signal_session,scores=None if result['scores'] is None else len(result['scores']))))
if __name__=='__main__':main()
