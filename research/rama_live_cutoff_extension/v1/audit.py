"""Scoped evidence extension; one conditional frozen-Ridge shadow inference.

All prior sources/results remain immutable. No fit, prospective ledger append,
account service, execution client or network request is called by this module.
"""
from dataclasses import replace
from datetime import datetime,timezone
import csv,hashlib,json,re
from pathlib import Path
import numpy as np
import pandas as pd
from paper_trading.b3_config import ROOT
from paper_trading.qualified_rank_history import (EvidenceRef,EvidenceStore,ScopeReview,DailyObservation,
    StockHistory,QualifiedRankHistory)
from research.rama_live_signal_qualification.v1.audit import build_context as previous_context,body_hash
from research.qualification_b48.manual import zip_rows,gzip_rows,action_rows
from research.nse_direct_a35.data import screen_symbol
from research.rama_rank.core import inputs,FEATURES
from research.rama_live_cutoff_extension.v1.acquire import OUT,PRIOR,read,save,now

BROWSER=OUT/'official_browser/verified_selection_browser_v3'
DOWNLOAD=OUT/'official_browser/independent_copies/selection_v3'
V3=ROOT/'outputs/b4_8/provenance_closure_v3'
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def control(snapshot,marker):
    values=[c['value'] for c in snapshot['visible_controls'] if marker in c['html']]
    if len(values)!=1:raise ValueError('AMBIGUOUS_OFFICIAL_CONTROL:'+marker)
    return values[0]
def validate_action_scope(snapshot,rows):
    from urllib.parse import urlsplit
    u=urlsplit(snapshot['url'])
    if u.scheme!='https' or u.hostname!='www.nseindia.com' or u.path!='/companies-listing/corporate-filings-actions':raise ValueError('OFFICIAL_ACTION_ORIGIN')
    if control(snapshot,'EQfromCA')!='24-10-2026' or control(snapshot,'EQtoCA')!='30-10-2026':raise ValueError('ACTION_RANGE_NOT_OBSERVED')
    if control(snapshot,'EQcompanyWrap') or control(snapshot,'CorporateActionsEqtyPLbl'):raise ValueError('FILTERED_ACTION_EXPORT')
    match=re.search(r'Displaying\s+1-(\d+)\s+of\s+(\d+)\s+records',snapshot['body'])
    if not match or int(match[1])!=int(match[2]) or int(match[2])!=len(rows) or not rows:raise ValueError('INCOMPLETE_ACTION_EXPORT')
    from research.qualification_b48.manual import iso
    dates=[iso(r['EX-DATE']) for r in rows]
    if any(d is None or not '2026-10-24'<=d<='2026-10-30' for d in dates):raise ValueError('ACTION_EXPORT_OUT_OF_SCOPE')
    return dict(start='2026-10-24',end='2026-10-30',rows=len(rows),all_company_and_purpose_filters_blank=True,
                full_observed_query=True,no_truncation_observed=True,not_omniscient_absence_certificate=True)

def verify_official(confirmed_at=None):
    cohort=read(OUT/'cohort_plan.json')['cohort']
    names=['BhavCopy_NSE_CM_0_0_0_20261030_F_0000.csv.zip','NSE_CM_security_30102026.csv.gz','CF-CA-equities-24-10-2026-to-30-10-2026.csv']
    contexts=['bhavcopy_oct30_download_context','security_oct30_download_context','actions_extension_scope']
    receipts=[];confirmed=confirmed_at or now()
    for name,context in zip(names,contexts):
        snapshot=read(BROWSER/(context+'.json'))
        if context!='actions_extension_scope':
            if control(snapshot,'id="cr_equity_archives_date"')!='30-Oct-2026' or 'all-reports' not in snapshot['url']:raise ValueError('REPORT_SELECTION_DATE_INVALID')
            expected='CM-UDiFF Common Bhavcopy Final (zip)' if name.endswith('.zip') else 'CM - MII - Security File (.gz) (NSE Listed securities)'
            if expected not in snapshot['body']:raise ValueError('WRONG_OFFICIAL_REPORT')
        p=DOWNLOAD/name
        if not p.is_file() or list(DOWNLOAD.glob('*.part')):raise ValueError('OFFICIAL_DOWNLOAD_INCOMPLETE')
        receipts.append(dict(filename=name,file=str(p.relative_to(ROOT)),sha256=digest(p),bytes=p.stat().st_size,
            official_source_page=snapshot['url'],selection_context=str((BROWSER/(context+'.json')).relative_to(ROOT)),
            context_sha256=digest(BROWSER/(context+'.json')),selection_observed_at=snapshot['observed_at'],
            download_confirmed_at=confirmed,actual_retrieval_date='2026-10-31',source_publication_timestamp=None,
            original_publication_or_correction_time_inferred=False,method='Normal Firefox official-page controls and download links',
            normal_download=True,private_credentials_used=False))
    bhav=zip_rows((DOWNLOAD/names[0]).read_bytes(),cohort)
    header,security,integrity=gzip_rows((DOWNLOAD/names[1]).read_bytes())
    action_header,events,action_raw=action_rows((DOWNLOAD/names[2]).read_bytes())
    if bhav['session']!='2026-10-30' or len(bhav['rows'])!=15:raise ValueError('OFFICIAL_BHAVCOPY_COHORT_OR_SESSION')
    scope=validate_action_scope(read(BROWSER/'actions_extension_scope.json'),action_raw)
    return receipts,bhav,security,events,scope,integrity

def extension_context(*,write=False):
    plan=read(OUT/'cohort_plan.json');cohort=plan['cohort'];snapshots=read(OUT/'cohort_snapshots.json')
    if len(cohort)!=15 or len(set(cohort))!=15:raise ValueError('REQUIRED_COHORT_MUST_BE15_UNIQUE_NAMES')
    ctx,old_histories,store=previous_context();old_by={h.symbol:h for h in old_histories}
    if not set(cohort).issubset(ctx.spec['universe']):raise ValueError('FROZEN_UNIVERSE_CHANGED')
    saved_receipts=read(OUT/'official_source_receipts.json') if not write else None
    receipts,bhav,security,new_events,scope,integrity=verify_official(
        saved_receipts['receipts'][0]['download_confirmed_at'] if saved_receipts else None)
    if saved_receipts and receipts!=saved_receipts['receipts']:raise ValueError('OFFICIAL_SOURCE_RECEIPT_REPLAY_CHANGED')
    previous_reviews={r['symbol']:r for r in read(V3/'interval_price_identity_review.json')}
    official={r['symbol']:r for r in bhav['rows']};security_by={s:[r for r in security if r['TckrSymb']==s and r['SctySrs']=='EQ'] for s in cohort}
    pins=read(OUT/'preservation_baseline.json')['sha256'].copy();pins.update(store.pins)
    def ref(p,observed):
        p=Path(p);name=str(p.relative_to(ROOT));h=digest(p);pins[name]=h;return EvidenceRef(name,h,observed)
    confirmed=receipts[0]['download_confirmed_at']
    refs_official=tuple(ref(ROOT/r['file'],r['download_confirmed_at']) for r in receipts)+tuple(ref(ROOT/r['selection_context'],r['selection_observed_at']) for r in receipts)
    assembled_at=max(entry['receipt']['retrieved_at'] for pair in snapshots.values() for entry in pair)
    assembly_ref=ref(OUT/'cohort_snapshots.json',assembled_at)
    histories=[];reviews=[];overlaps=[];stability=[]
    # Numeric comparison uses the sealed raw observations, never old forecasts.
    from research.qualification_b48.review_v3 import reconstruct
    old_returns,_,old_frames,_,_,_=reconstruct()
    for symbol in cohort:
        old=old_by[symbol];entries=snapshots.get(symbol,[]);reasons=[]
        if len(entries)!=2:raise ValueError('MISSING_TWO_SOURCE_OBSERVATIONS:'+symbol)
        bound_refs=[]
        for entry in entries:
            receipt=entry['receipt'];p=ROOT/receipt['file']
            if digest(p)!=receipt['sha256']:raise ValueError('RAW_PROVIDER_HASH_MISMATCH')
            if receipt.get('provider')!='Upstox' or receipt.get('http_status')!=200:raise ValueError('PROVIDER_AUTHENTICATED_RECEIPT_REQUIRED')
            from research.prospective_b45.data import normalize
            original=read(p)
            normalized=[normalize(row,receipt['instrument_key']) for row in original['data']['candles']]
            if normalized!=entry['bars']:raise ValueError('NORMALIZED_BARS_DIFFER_FROM_RECEIVED_SOURCE')
            bound_refs.append(ref(p,receipt['retrieved_at']))
        bound_refs.append(assembly_ref)
        a,b=entries;first={r['session_date']:r for r in a['bars']};second={r['session_date']:r for r in b['bars']}
        stable=set(first)==set(second) and all(first[d]==second[d] for d in first)
        if not stable:reasons.append('CONFLICTING_CURRENT_PROVIDER_HISTORY')
        start,end=a['receipt']['retrieved_at'],b['receipt']['retrieved_at']
        gap=(datetime.fromisoformat(end)-datetime.fromisoformat(start)).total_seconds()
        if gap<2:reasons.append('STABILITY_OBSERVATIONS_TOO_CLOSE')
        if not ctx.cutoff in first or not ctx.cutoff in second:raise ValueError('CURRENT_CUTOFF_MISSING:'+symbol)
        frame=pd.DataFrame(b['bars']).set_index('session_date');frame.index=pd.to_datetime(frame.index);frame=frame.sort_index()
        expected=[d for d in ctx.sessions if '2026-01-16'<=d<=ctx.cutoff]
        coverage=list(frame.index.strftime('%Y-%m-%d'))==expected
        if not coverage:reasons.append('FULL_REQUESTED_SESSION_COVERAGE_MISSING')
        keys_match=all(r['instrument_key']==old.instrument_key for r in b['bars'])
        if not keys_match:reasons.append('OBSERVED_BAR_KEY_CONFLICT')
        for date,row in second.items():
            t=pd.Timestamp(date)
            if t in old_frames[symbol].index and pd.notna(old_frames[symbol].loc[t,'close']):
                diffs=[k for k in ['open','high','low','close','volume'] if float(old_frames[symbol].loc[t,k])!=float(row[k])]
                overlaps.append(dict(symbol=symbol,session=date,exact_match=not diffs,differing_fields=diffs))
                if diffs:reasons.append('PRIOR_PROVIDER_CONTENT_CONFLICT:'+date)
        eq=official[symbol];last=second[ctx.cutoff]
        fields=['open','high','low','close','volume'];exact=all(eq[k]==last[k] for k in fields)
        if not exact:reasons.append('OFFICIAL_PROVIDER_OHLCV_CONFLICT')
        sec=security_by[symbol]
        if len(sec)!=1:raise ValueError('AMBIGUOUS_CURRENT_OFFICIAL_SECURITY:'+symbol)
        sec=sec[0];oldpoint=previous_reviews[symbol]['identity_points'][-1]
        identity_fields=['FinInstrmId','ISIN','SctySrs','ParVal','NewBrdLotQty']
        security_match=all(sec[k]==oldpoint[k] for k in identity_fields)
        if not security_match or sec['ISIN']!=old.isin or eq['isin']!=old.isin:reasons.append('SECURITY_IDENTITY_OR_SHARE_UNIT_CONFLICT')
        relevant=[e for e in new_events if e['symbol']==symbol and e['series']=='EQ']
        unknown=[e for e in relevant if not e.get('ex_date') or e['event_type']=='OTHER_REVIEW_REQUIRED']
        action_dates=sorted(set(old.known_event_dates)|{e['ex_date'] for e in relevant if e.get('ex_date')})
        # Retain fresh provider disclosures as well; do not delete an old mask
        # because the provider omitted its issuer-supplemented event.
        action_receipt=(PRIOR/'requests/ICICIBANK.actions.1.json') if symbol=='ICICIBANK' else OUT/f'requests/{symbol}.actions.1.json'
        action_meta=read(action_receipt);action_body=read(ROOT/action_meta['file'])
        from research.qualification_b46.audit import action_events
        fresh_actions=action_events(action_body,action_meta)
        for event in fresh_actions:
            date=event.get('ex_date')
            if date and '2026-01-16'<=date<=ctx.cutoff:action_dates.append(date)
            elif not date:unknown.append(event)
        action_dates=sorted(set(action_dates))
        if unknown:reasons.append('UNRESOLVED_ACTION_EFFECTIVE_DATE_OR_TYPE')
        bound_refs.extend([ref(action_receipt,action_meta['retrieved_at']),ref(ROOT/action_meta['file'],action_meta['retrieved_at'])])
        frame['isin']=old.isin;frame['prev_close']=np.nan
        return_index=pd.to_datetime([d for d in ctx.sessions if d<=ctx.cutoff])
        returns,quality=screen_symbol(frame,pd.DataFrame({'ex_date':action_dates}),return_index)
        for date,value in old_returns[symbol].items():
            if pd.isna(value) and date in returns.index:returns.loc[date]=np.nan
        window=ctx.sessions[list(ctx.sessions).index(ctx.signal_session)-190:list(ctx.sessions).index(ctx.signal_session)]
        quality_cols=['invalid_bar','invalid_volume','invalid_identity','identity_transition','extreme_or_nonfinite_return','suspicious_flat_run','prev_close_mismatch']
        quality_counts={k:int(quality.loc[list(window),k].sum()) for k in quality_cols}
        if any(quality_counts.values()):reasons.append('UNEXPLAINED_QUALITY_OR_UNIT_TRIGGER')
        first_bar=DailyObservation(ctx.cutoff,old.instrument_key,first[ctx.cutoff]['close'],start,body_hash(first[ctx.cutoff]))
        last_bar=DailyObservation(ctx.cutoff,old.instrument_key,last['close'],end,body_hash(last))
        closes=tuple(DailyObservation(d,old.instrument_key,row['close'],end,body_hash(row)) for d,row in sorted(second.items()))
        facts=dict(prior_identity_scope_supported=old.identity.supported,prior_basis_scope_supported=old.price_basis.supported,
            prior_action_scope_supported=old.actions.supported,current_master_matches_frozen=old.instrument_key==ctx.spec['universe'][symbol],
            new_official_security_uid_isin_series_face_lot_unchanged=security_match,official_and_provider_OHLCV_exact=exact,
            all_observed_keys_match=keys_match,full_session_coverage=coverage,two_snapshots_equal=stable,
            stability_gap_at_least2seconds=gap>=2,action_query_scope_verified=scope['full_observed_query'],
            no_unresolved_extension_action=not unknown,old_event_masks_retained=True,no_source_conflicts=not reasons,
            no_unexplained_integrity_trigger=not any(quality_counts.values()))
        supported=all(facts.values()) and not old.unresolved_actions
        reviewed_at=now()
        reviews.append(dict(symbol=symbol,interval=['2026-01-16',ctx.cutoff],reviewed_at=reviewed_at,facts=facts,
            supported=supported,blockers=sorted(set(reasons)),official_ohlcv=eq,provider_ohlcv=last,
            old_security_point=oldpoint,new_security_point={k:sec[k] for k in identity_fields},
            extension_events=relevant,fresh_provider_events=fresh_actions,retained_event_dates=action_dates,
            quality_trigger_counts=quality_counts,publication_timestamp=None,
            interpretation='Bounded composite prospective raw-close/units/identity extension; not full historical execution or total-return certification'))
        stability.append(dict(symbol=symbol,first_observed_at=start,second_observed_at=end,gap_seconds=gap,
            same_full_normalized_OHLCV=stable,sessions=len(second),latest_session=max(second),exact_session_coverage=coverage,
            new_requests=0 if symbol=='ICICIBANK' else 3,pilot_reused=symbol=='ICICIBANK'))
        histories.append(replace(old,returns=returns,closes=closes,refs=old.refs+tuple(bound_refs)+refs_official,
            stable_first=first_bar,stable_second=last_bar,known_event_dates=tuple(action_dates),
            unresolved_actions=tuple(str(e) for e in unknown)+old.unresolved_actions,source_conflicts=tuple(reasons),
            permission_ref=bound_refs[1]))
    if write:
        save('official_source_receipts.json',dict(receipts=receipts,action_scope=scope,zip_integrity=bhav['integrity'],
            gzip_integrity=integrity,source_origin='Actual normal Firefox official source selections',prior_direct_timeouts_preserved=True))
        save('scope_extension_review.json',dict(reviewed_at=now(),cohort=cohort,rows=reviews,
            no_old_scope_or_result_replaced=True,review_authority='Agent evidence review under this explicit read-only mission; not genuine approval',
            input_policy_unchanged=True,known_limitations=['Observed complete official query is not an omniscient absence guarantee','Unsampled daily official prices and original publication vintage are not independently certified','Frozen training provenance/survivorship limitations remain']))
        save('stable_history_cohort.json',stability);save('source_overlap_reconciliation.json',overlaps)
    else:
        # Reuse the actually recorded review time, never fabricate a new receipt.
        recorded=read(OUT/'scope_extension_review.json')
        for actual,prior in zip(reviews,recorded['rows']):
            for k in ['symbol','facts','supported','blockers','official_ohlcv','provider_ohlcv','retained_event_dates']:
                if actual[k]!=prior[k]:raise ValueError('EXTENSION_REVIEW_REPLAY_CHANGED:'+k)
    review_file=OUT/'scope_extension_review.json';review=read(review_file)
    review_ref=ref(review_file,review['reviewed_at'])
    supported_by={r['symbol']:r['supported'] for r in review['rows']}
    histories=[replace(h,identity=ScopeReview('2026-01-16',ctx.cutoff,supported_by[h.symbol],h.identity.refs+(review_ref,),isin=h.isin),
        price_basis=ScopeReview('2026-01-16',ctx.cutoff,supported_by[h.symbol],h.price_basis.refs+(review_ref,),basis='UNADJUSTED_CONSISTENT_PRICE_RETURN'),
        actions=ScopeReview('2026-01-16',ctx.cutoff,supported_by[h.symbol],h.actions.refs+(review_ref,))) for h in histories]
    ctx=replace(ctx,evaluated_at=datetime.now(timezone.utc),processing_version='RAMA_RANK_CUTOFF_EXTENSION_SHADOW_V1')
    if write:save('input_manifest.json',dict(sha256=pins,cohort=cohort,signal_session=ctx.signal_session,cutoff=ctx.cutoff,old_forecasts_read=False))
    else:
        previous_pins=read(OUT/'input_manifest.json')['sha256']
        for p,h in pins.items():
            if previous_pins.get(p)!=h:raise ValueError('RECORDED_INPUT_CHANGED:'+p)
    return ctx,histories,EvidenceStore(ROOT,pins),cohort

def cohort_admission(ctx,histories,store,cohort):
    result=QualifiedRankHistory(store).admit(ctx,histories)
    if set(result['eligible_symbols'])!=set(cohort) or len(result['eligible_symbols'])!=15:
        result.update(status='BLOCKED_REQUIRED15_NOT_ALL_QUALIFIED',current_signal_computed=False,scores=None)
    return result

def infer_if_full(ctx,histories,store,cohort):
    result=cohort_admission(ctx,histories,store,cohort)
    if result['status'].startswith('BLOCKED'):return result
    return QualifiedRankHistory(store).attempt(ctx,histories)

def main():
    ctx,histories,store,cohort=extension_context(write=True)
    admission=cohort_admission(ctx,histories,store,cohort);save('cohort_admission.json',admission)
    if admission['status'].startswith('BLOCKED'):
        save('current_ridge_result.json',admission);print(json.dumps(dict(status=admission['status'],passed=admission['eligible_count'],real_inference=False)));return
    # This is the only real-input inference call in this one-shot writer.
    result=infer_if_full(ctx,histories,store,cohort)
    result['required_cohort']=cohort;result['committed_to_genuine_ledger']=False
    save('current_ridge_result.json',result)
    by={h.symbol:h for h in histories};dates=list(ctx.sessions);pos=dates.index(ctx.signal_session);window=dates[pos-190:pos]
    panel=pd.DataFrame({s:by[s].returns for s in result['eligible_symbols']}).reindex(pd.to_datetime(window+[ctx.signal_session]));panel.iloc[0]=np.nan
    x,_=inputs(panel)
    features=pd.DataFrame([[x[n].iloc[-1][s] for n in FEATURES] for s in result['eligible_symbols']],index=result['eligible_symbols'],columns=FEATURES)
    features.rename_axis('symbol').to_csv(OUT/'ADMITTED_FEATURES.csv')
    ranking=sorted(result['scores'],key=lambda s:(-result['scores'][s],s))
    rows=[dict(rank=i+1,symbol=s,score=result['scores'][s],target_weight=.09 if i<10 else 0.) for i,s in enumerate(ranking)]
    save('shadow_ranking.json',dict(inference_at=result['evaluated_at'],cutoff=ctx.cutoff,signal_session=ctx.signal_session,
        model_hash=result['model_hash'],rows=rows,score_units='Frozen20-session ranking scores, not expected monetary returns',
        shadow_only=True,genuine_ledger_admission=False,orders_enabled=False))
    save('top10_shadow_target.json',dict(weights={r['symbol']:r['target_weight'] for r in rows}|{'CASH':.1},
        method='Existing Ridge Top10 equal stock targets: .9 equity/.1 cash, .09 per selected stock',
        reference='research/rama_rank/risk.py::B_ridge capped_proportional and deterministic score/symbol ranking',
        source_inference_at=result['evaluated_at'],shadow_only=True,orders_enabled=False,account_read=False,executed=False))
    print(json.dumps(dict(status=result['status'],passed=result['eligible_count'],real_inference=True,ranking=ranking)))
if __name__=='__main__':main()
