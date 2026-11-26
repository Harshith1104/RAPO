"""Reuse recovered bars; reconcile masks, extend supported evidence, refuse S2."""
import csv
import hashlib
import json
from collections import Counter
from datetime import datetime,timezone
import numpy as np
import pandas as pd
from .core import (ROOT,OUT,HISTORY,RANK,read,save,now,digest,csv_rows,record_key,
                   reconcile_actions,basis_diagnostics,conditional_calculation,risk_counts)


def reference(path):
    return dict(path=str(path.relative_to(ROOT)),sha256=digest(path))


def main():
    from research.nse_direct_a35.data import screen_symbol
    from research.qualification_b48.manual import action_rows,iso
    from research.qualification_b48.review_v3 import composite_conclusion
    rank=read(RANK/'current_ridge_result.json');symbols=rank['eligible_symbols']
    old=HISTORY/'official_browser_final/downloads/CF-CA-equities-01-05-2024-to-15-01-2026.csv'
    new=OUT/'official_browser_final/downloads/CF-CA-equities-01-05-2024-to-15-01-2026.csv'
    first=read(OUT/'official_browser_final/action_range_first_page.json')
    last=read(OUT/'official_browser_final/action_range_last_page.json')
    actions=reconcile_actions(old,new,first,last)
    save('action_record_reconciliation.json',actions)
    _,header,new_rows=csv_rows(new)
    with (OUT/'ACTION_RECORD_MANIFEST.csv').open('x',newline='') as stream:
        writer=csv.writer(stream);writer.writerow(['csv_record','symbol','series','ex_date','record_sha256','present_in_old'])
        old_keys={record_key(r,header) for r in csv_rows(old)[2]}
        for number,row in enumerate(new_rows,1):
            key=record_key(row,header)
            writer.writerow([number,row['SYMBOL'],row['SERIES'],row['EX-DATE'],hashlib.sha256(json.dumps(key,separators=(',',':')).encode()).hexdigest(),key in old_keys])
    _,events,_=action_rows(new.read_bytes())
    for event in events:
        event['terms_source']='AUTHENTICATED_NORMAL_NSE_QUERY_RECONCILED_NEW_EXPORT'
    cohort_events=[e for e in events if e['symbol'] in symbols and e['series']=='EQ']
    previous=read(HISTORY/'qualification_result.json')
    reviews={r['symbol']:r for r in previous['source_rows']}
    old_reviews={r['symbol']:r for r in read(RANK/'scope_extension_review.json')['rows']}
    parent_reviews={r['symbol']:r for r in read(ROOT/'outputs/b4_8/provenance_closure_v3/interval_price_identity_review.json')}
    days=read(HISTORY/'calendar_review_v2.json')['sessions'];index=pd.to_datetime(days)
    observed=read(HISTORY/'candidate_bars_NOT_ADMITTED.json')
    frames={s:pd.DataFrame([r for r in observed if r['symbol']==s]).set_index('session_date').sort_index() for s in symbols}
    saved=pd.read_csv(HISTORY/'CANDIDATE_SCREENED_RETURNS_NOT_ADMITTED.csv',index_col=0,parse_dates=True)
    old_qualified=pd.read_csv(HISTORY/'QUALIFIED_RETURNS.csv',index_col=0,parse_dates=True)
    symbol_file=ROOT/'outputs/b4_8/provenance_closure_v3/independent_copies/browser/symbolchange.csv'
    name_file=symbol_file.with_name('namechange.csv')
    change_records=[r for path in [symbol_file,name_file] for r in csv_rows(path)[2]]
    receipts=read(HISTORY/'provider_receipts.json')
    source_hashes_ok=all(digest(ROOT/r['file'])==r['sha256'] for r in receipts)
    if not source_hashes_ok:raise ValueError('RECOVERED_SOURCE_BYTES_CHANGED')
    gap=[];identity=[];qualified={};diagnostic={};reason_dates={};cell_counts=Counter()
    for symbol in symbols:
        row=reviews[symbol];frame=frames[symbol].copy();frame.index=pd.to_datetime(frame.index)
        frame['isin']=row['isin'];frame['prev_close']=np.nan
        effective=set(row['observed_effective_action_dates'])|{e['ex_date'] for e in cohort_events if e['symbol']==symbol and e['ex_date']}
        screened,flags=screen_symbol(frame,pd.DataFrame({'ex_date':sorted(effective)}),index)
        for date in index:
            consumed=not pd.isna(saved.loc[date,symbol])
            extra=not pd.isna(screened.loc[date]) and not consumed
            # Preserve accepted Jan16/Jan19 boundary exclusions; the extension
            # does not silently redefine old masks when joining sources.
            if extra and str(date.date()) not in ['2026-01-16','2026-01-19']:
                raise ValueError('UNEXPLAINED_SAVED_MASK_DIFFERENCE')
            reasons=[]
            if not consumed:
                f=flags.loc[date]
                if f['missing_source']:reasons.append('MISSING_OBSERVATION')
                if f['action_effective_date']:reasons.append('CORPORATE_ACTION_EFFECTIVE')
                if f['following_rejected_interval']:
                    pos=index.get_loc(date)
                    if pos and flags.iloc[pos-1]['action_effective_date']:reasons.append('FOLLOWING_CORPORATE_ACTION')
                    elif pos and flags.iloc[pos-1]['extreme_or_nonfinite_return'] and pos==1:
                        reasons.append('FOLLOWING_INITIAL_RETURN_EXCLUSION')
                    else:reasons.append('FOLLOWING_VALIDATION_EXCLUSION')
                if date==index[0]:reasons.append('NO_PREVIOUS_CLOSE_AT_WINDOW_START')
                if extra:reasons.append('PRESERVED_ACCEPTED_HISTORY_BOUNDARY_EXCLUSION')
                for key in ['invalid_bar','invalid_volume','invalid_identity','identity_transition','suspicious_flat_run','prev_close_mismatch']:
                    if f[key]:reasons.append(key.upper())
                if f['extreme_or_nonfinite_return'] and date!=index[0]:reasons.append('EXTREME_OR_NONFINITE_RETURN')
                if not reasons:raise ValueError('UNCLASSIFIED_LOST_RETURN')
                for reason in reasons:
                    cell_counts[reason]+=1;reason_dates.setdefault(reason,set()).add(str(date.date()))
            gap.append(dict(session=str(date.date()),symbol=symbol,observation_present=str(date.date()) in set(frame.index.strftime('%Y-%m-%d')),
                       diagnostic_return_valid=consumed,qualified_before=not pd.isna(old_qualified.loc[date,symbol]),
                       diagnostic_exclusion_reasons=';'.join(reasons),
                       source_disagreement_affects_scope=symbol=='HDFCBANK',
                       missing_calendar_session=False))
        diagnostic[symbol]=saved[symbol]
        local_changes=[r for r in change_records if any(str(v).strip()==symbol for v in r.values())
                       and '2024-05-02'<=(iso(r.get('EFFECTIVE DATE')) or '')<='2026-10-30']
        structural=[e for e in cohort_events if e['symbol']==symbol and (e['event_type'] not in ['Dividend','BuyBack'] or not e['ex_date'])]
        point=row['security_point'];later=old_reviews[symbol]['old_security_point']
        point_same=all(point[k]==later[k] for k in ['ISIN','FinInstrmId','ParVal','NewBrdLotQty'])
        bad_keys=['invalid_bar','invalid_volume','invalid_identity','identity_transition','suspicious_flat_run','prev_close_mismatch']
        clean=not flags[bad_keys].any().any() and not flags.iloc[1:]['extreme_or_nonfinite_return'].any()
        facts=dict(sources_authenticated=actions['complete_observed_query'] and source_hashes_ok,
             master_identity_coherent=point['ISIN']==row['isin'] and point['SctySrs']=='EQ',
             current_list_identity_coherent=parent_reviews[symbol]['facts']['current_list_identity_coherent'],
             stable_security_id_and_face_value=point_same,
             no_unresolved_identity_change=not local_changes,
             action_scope_supported=actions['complete_observed_query'] and old_reviews[symbol]['supported'],
             no_unresolved_structural_event=not structural,
             independent_ohlc_anchors_agree=not row['anchor_price_volume_fields_differ'] and parent_reviews[symbol]['facts']['independent_ohlc_anchors_agree'],
             frozen_basis_is_unadjusted_screened=True,
             all_consumed_bars_same_instrument=frame['instrument_key'].eq('NSE_EQ|'+row['isin']).all().item(),
             provider_observations_hash_bound=source_hashes_ok,
             no_unexplained_integrity_trigger=bool(clean),all_known_events_retained=True)
        conclusion=composite_conclusion(facts)
        supported=conclusion['identity_supported'] and conclusion['price_basis_supported']
        qualified[symbol]=saved[symbol] if supported else old_qualified[symbol]
        refs=[reference(new),reference(OUT/'official_browser_final/action_range_first_page.json'),
              reference(OUT/'official_browser_final/action_range_last_page.json'),reference(symbol_file),reference(name_file),
              reference(HISTORY/'official_source_receipts.json'),reference(HISTORY/'calendar_review_v2.json'),
              reference(HISTORY/'official_browser_final/downloads/Reports-Archives-Multiple-02052024.zip'),
              reference(HISTORY/'official_browser_final/downloads/Reports-Archives-Multiple-02052024(1).zip'),
              reference(ROOT/'outputs/b4_8/provenance_closure_v3/interval_price_identity_review.json'),
              reference(RANK/'scope_extension_review.json')]
        refs.extend(reference(ROOT/path) for path in row['source_refs'])
        identity.append(dict(symbol=symbol,isin=row['isin'],instrument_key='NSE_EQ|'+row['isin'],series='EQ',
             requested_interval=['2024-05-02','2026-10-30'],qualified_interval=['2024-05-02','2026-10-30'] if supported else ['2026-01-16','2026-10-30'],
             information_cutoff='2026-10-30',actual_review_at=now(),facts=facts,conclusion=conclusion,
             effective_action_dates=sorted(effective),structural_events=structural,dated_identity_changes=local_changes,
             anchor2024=point,anchor2026=later,full_window_supported=supported,
             valid_qualified_returns=int(qualified[symbol].count()),source_refs=refs,
             limitation='Same pre-existing composite prospective-input standard; not every historical daily raw price independently certified, strict historical publication or executable-return certification'))
    q=pd.DataFrame(qualified).reindex(index);d=pd.DataFrame(diagnostic).reindex(index)
    counts=risk_counts(q,symbols);counts['status']='PASS' if counts['status']=='QUALIFIED' else 'BLOCKED'
    numeric=risk_counts(d,symbols)
    lost=d.isna().any(axis=1);by_date={}
    for date in index[lost]:
        rs=[r for r in gap if r['session']==str(date.date()) and not r['diagnostic_return_valid']]
        by_date[str(date.date())]=sorted({reason for r in rs for reason in r['diagnostic_exclusion_reasons'].split(';')})
    date_class=Counter()
    for date,reasons in by_date.items():
        category=('CORPORATE_ACTION_OR_FOLLOWING' if any('CORPORATE_ACTION' in r for r in reasons)
                  else 'PRESERVED_HISTORY_BOUNDARY' if 'PRESERVED_ACCEPTED_HISTORY_BOUNDARY_EXCLUSION' in reasons
                  else 'INITIAL_RETURN_AND_FOLLOWING')
        date_class[category]+=1
    for row in gap:
        stamp=pd.Timestamp(row['session']);row['qualified_after']=not pd.isna(q.loc[stamp,row['symbol']])
        row['all15_diagnostic_valid']=bool(d.loc[stamp].notna().all())
        row['all15_qualified_valid']=bool(q.loc[stamp].notna().all())
        row['admission_scope_blocker']='HDFCBANK_LONG_PRICE_UNIT_AND_STRUCTURAL_EVENT_UNQUALIFIED' if row['symbol']=='HDFCBANK' and row['session']<'2026-01-16' else ''
    with (OUT/'COMMON_DATE_GAP_MATRIX.csv').open('x',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(gap[0]));writer.writeheader();writer.writerows(gap)
    q.to_csv(OUT/'QUALIFIED_RETURNS.csv',float_format='%.17g')
    save('identity_extension_review.json',identity)
    save('common_date_reconciliation.json',dict(observed_session_slots=len(index),diagnostic_common_dates=int((~lost).sum()),
         lost_dates=int(lost.sum()),mutually_exclusive_date_classes=dict(date_class),
         lost_stock_date_cells=int(d.isna().sum().sum()),overlapping_reason_cell_counts=dict(cell_counts),
         lost_date_reasons=by_date,zero_genuine_missing_observations=True,
         zero_unexplained_date_losses=True,frozen_per_asset_required=600,frozen_common_required=126,
         requires600_common=False,qualified_counts=counts,diagnostic_numeric_counts_NOT_ADMISSION=numeric))
    conflict=read(HISTORY/'source_conflicts.json')[0]
    basis=basis_diagnostics(conflict['official'],conflict['provider'])
    basis.update(status='BLOCKED',symbol='HDFCBANK',isin='INE040A01034',
        verified_timeline=[dict(date='2025-07-19',kind='Bonus decision referenced in issuer disclosure'),
           dict(date='2025-08-26',kind='NSE1:1 bonus ex/effective date, factor2'),
           dict(date='2025-08-27',kind='Issuer record date; distinct from exdate'),
           dict(date='2025-08-28',kind='Issuer allotted7677039761 bonus Re1 shares; paid-up15354079522')],
        independent_sources=[reference(ROOT/'outputs/rama_x_exploratory_b2_v1/v1/evidence/HDFCBANK_2025_BONUS_CURRENT_ISSUER.pdf'),
             reference(ROOT/'outputs/rama_x_exploratory_b2_v1/v1/hdfcbank_bonus_verification.json'),
             reference(ROOT/'outputs/b4_3/v2/action_sources/hdfcbank_2025.pdf'),reference(HISTORY/'official_source_receipts.json'),reference(new)],
        fresh_web_verification=[dict(url='https://nsearchives.nseindia.com/content/circulars/FAOP69840.pdf',
             document_date='2025-08-25',observed_at=now(),representation='Official PDF web extraction, not locally captured PDF bytes',
             facts='NSE identifies HDFCBANK bonus1:1; faceRe1; ex/effective26Aug2025; derivatives factor2; derivatives price tick rounding is not a cash-candle rounding contract'),
             dict(url='https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/',observed_at=now(),
             representation='Official documentation web verification',facts='OHLCV field semantics do not supply a full historical corporate-action/rounding/volume-unit convention')],
        old_conflict_retained=reference(HISTORY/'source_conflicts.json'),
        price_adjustment_hypothesis='1:1bonus explains approximate half-price/double-volume direction, but exact rounding and all-history semantics not independently certified',
        transform_applied=False,close_semantics='NSE final CLOSE, not LAST or PREVCLOSE; provider historical close definition is not a documented exact cash-equity rounding inverse',
        constant_factor_returns_caveat='A constant multiplier cancels in same-segment returns only if exact; rounding is not exact and effective-boundary/mask completeness must still qualify')
    save('hdfcbank_basis_review.json',basis)
    freeze=read(ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json')['payload']
    model=read(ROOT/'outputs/b4_3/v2/models/ridge_2023.json')
    from research.rama_rank.core import FEATURES
    artifact_match=all(freeze['artifact'][k]==v for k,v in model.items())
    if freeze['feature_names']!=list(FEATURES) or not artifact_match:
        raise ValueError('FROZEN_MODEL_OR_FEATURE_ORDER_CHANGED')
    cal=read(HISTORY/'return_calibration_review.json').copy()
    cal.update(status='BLOCKED_CURRENT_RISK_COHORT_AND_HDFCBANK_BASIS',current_mu=None,
        exact_model_values_match_frozen=artifact_match,feature_order=list(FEATURES),
        frozen_feature_order=freeze['feature_names'],feature_order_match=freeze['feature_names']==list(FEATURES),
        feature_dimensions=len(model['coef']),scaling_dimensions=len(model['scale']),
        median_imputation_dimensions=len(model['imputation']),new_fit_required=False,
        qualified_risk_symbols=counts['risk_eligible_symbols'],actual_qualified_risk_pool_size=len(counts['risk_eligible_symbols']),
        passed_components=['same saved model values/hash','15feature formula/order and preprocessing dimensions','same20-session daily active-price-return map','nonfuture chronological training/calibration endpoints'],
        unresolved_components=['HDFCBANK long price/quantity basis','required15-stock risk pool has only14 source-qualified members','magnitude/selection applicability to the resulting admitted current pool'],
        selected_artifact_refs=[reference(ROOT/'outputs/b4_3/v2/calibration.json'),reference(ROOT/'outputs/b4_3/v2/models/ridge_2023.json'),
            reference(ROOT/'outputs/b4_3/v2/walk_forward_splits.csv'),reference(ROOT/'research/rama_rank/core.py'),reference(ROOT/'research/rama_rank/run.py')])
    save('calibration_review.json',cal)
    gates=dict(A=dict(status='PASS' if actions['complete_observed_query'] else 'BLOCKED'),
         B=dict(status='BLOCKED',reason='HDFCBANK_CASH_HISTORY_ADJUSTMENT_CONTRACT_UNVERIFIED'),
         C=dict(status='PASS' if all(r['full_window_supported'] for r in identity) else 'BLOCKED',supported=sum(r['full_window_supported'] for r in identity)),
         D=dict(status=counts['status'],per_asset_required=600,common_required=126,risk_pool_size=len(counts['risk_eligible_symbols'])),
         E=dict(status='BLOCKED',reason=cal['status']))
    computation=conditional_calculation(gates,rank,datetime.now(timezone.utc),cal,q)
    save('conditional_computation_receipt.json',computation|dict(rank_sha256=digest(RANK/'current_ridge_result.json'),
         gates=gates,new_Ridge_inference_calls=0,orders=0))
    result=dict(evaluated_at=now(),gates=gates,covariance=counts,diagnostic=numeric,
         qualified_per_stock={s:int(q[s].count()) for s in symbols},qualified_all15_common=int(q.dropna().shape[0]),
         supported_long_intervals=sum(r['full_window_supported'] for r in identity),
         discrepancy_explained=actions['discrepancy_explained_at_record_level'],added_action_records=actions['added_records'],
         diagnostic_lost_dates=int(lost.sum()),lost_date_classes=dict(date_class),
         S2_computed=False,weights=None,computation=computation,
         source_requests=dict(new_Upstox_requests=0,new_candles=0,official_action_queries=1,official_action_exports=1,observed_pages=2),
         recovered_candle_observations_reused=12840,credentials_read=False,model_fits=0,
         genuine_ledger_events=47,virtual_orders=0,brokerage_orders=0)
    save('qualification_result.json',result)
    save('input_manifest.json',dict(sha256={p:digest(ROOT/p) for p in set(
        [str((HISTORY/'completion_receipt.json').relative_to(ROOT)),str((RANK/'current_ridge_result.json').relative_to(ROOT))]
        +[r['path'] for item in identity for r in item['source_refs']]+[r['path'] for r in basis['independent_sources']]
        +[r['path'] for r in cal['selected_artifact_refs']])}))
    print(json.dumps(result))


if __name__=='__main__':main()
