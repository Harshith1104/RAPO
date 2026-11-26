"""Final offline admission of directly observed raw HDFCBANK history; no solver."""
import csv
import json
from urllib.parse import urlsplit
from datetime import datetime,timezone
import numpy as np
import pandas as pd
from .core import (ROOT,OUT,PRIOR,HISTORY,RANK,read,save,now,digest,ref,parse_official,
                   reference_agreement,return_share_segment,covariance_gate,calibration_gate)


def main():
    from research.nse_direct_a35.data import screen_symbol
    rank=read(RANK/'current_ridge_result.json');symbols=rank['eligible_symbols']
    sessions=read(HISTORY/'calendar_review_v2.json')['sessions']
    folder=OUT/'official_browser_final';download=folder/'downloads'
    paths=[download/'02-05-2024-TO-30-10-2026-HDFCBANK-EQ-N.csv',download/'02-05-2024-TO-30-10-2026-HDFCBANK-EQ-N(1).csv']
    snapshots=[read(folder/(name+'.json'))for name in ['hdf_official_history_query','hdf_official_history_download_context']]
    for snapshot in snapshots:
        url=urlsplit(snapshot['url'])
        if (url.scheme,url.hostname,url.path,url.query)!=('https','www.nseindia.com','/report-detail/eq_security','')or'Data for HDFCBANK - EQ from 02-05-2024 to 30-10-2026'not in snapshot['body']:
            raise ValueError('OFFICIAL_QUERY_ORIGIN_OR_SCOPE_INVALID')
        controls={}
        for row in snapshot['visible_controls']:
            for marker in ['pbc-startDate','pbc-endDate','hsa-symbol','hsa_Series_filter']:
                if 'id="'+marker+'"'in row['html']:controls[marker]=row['value']
        if controls!=dict(zip(['pbc-startDate','pbc-endDate','hsa-symbol','hsa_Series_filter'],['02-05-2024','30-10-2026','HDFC Bank Limited','EQ'])):
            raise ValueError('OFFICIAL_VISIBLE_FILTER_MISMATCH')
    first,second=[parse_official(p,sessions)for p in paths]
    if digest(paths[0])!=digest(paths[1])or not first.equals(second):raise ValueError('OFFICIAL_REPEATED_SOURCE_CONFLICT')
    journal=read(folder/'operator_journal.json')
    observed=[r['observed_at']for r in journal if r['request']['op']=='files']
    separation=(datetime.fromisoformat(observed[-1])-datetime.fromisoformat(observed[0])).total_seconds()
    if separation<2:raise ValueError('INSUFFICIENT_REPEAT_OBSERVATION_SEPARATION')
    previous=next(r for r in read(PRIOR/'identity_extension_review.json')if r['symbol']=='HDFCBANK')
    conflict=read(HISTORY/'source_conflicts.json')[0]
    raw_point=conflict['official']|dict(session=conflict['session'])
    if not reference_agreement(first,raw_point):raise ValueError('OFFICIAL_RAW_ANCHOR_CONFLICT')
    candles=[r for r in read(HISTORY/'candidate_bars_NOT_ADMITTED.json')if r['symbol']=='HDFCBANK']
    provider={r['session_date']:r for r in candles}
    reconciliation=[]
    for date,row in first.iterrows():
        differing=[k for k in ['open','high','low','close','volume']if float(row[k])!=float(provider[date][k])]
        reconciliation.append(dict(session=date,differing_fields=differing,
            official={k:float(row[k])for k in ['open','high','low','close','volume']},
            provider={k:provider[date][k]for k in ['open','high','low','close','volume']},
            same_ISIN_under_scoped_review=True,provider_values_unchanged=True,
            comparison_interpretation='RAW_VS_BONUS_ADJUSTED_DIFFERENCE_RETAINED'if differing else'EXACT_OHLCV_MATCH'))
    post=[r for r in reconciliation if r['session']>='2025-08-26']
    pre=[r for r in reconciliation if r['session']<'2025-08-26']
    if any(r['differing_fields']for r in post):raise ValueError('POST_BONUS_OR_ACCEPTED_SCOPE_SOURCE_CONFLICT')
    old=pd.read_csv(PRIOR/'QUALIFIED_RETURNS.csv',index_col=0,parse_dates=True)
    frame=first.copy();frame.index=pd.to_datetime(frame.index);frame['isin']='INE040A01034'
    effective=previous['effective_action_dates']
    returns,flags=screen_symbol(frame,pd.DataFrame({'ex_date':effective}),pd.to_datetime(sessions))
    for date in ['2026-01-16','2026-01-19']:returns.loc[date]=np.nan
    transitions=[dict(effective_date='2025-08-26',type='BONUS_1_FOR_1',isin_before='INE040A01034',isin_after='INE040A01034',share_multiplier=2)]
    for date,value in returns.dropna().items():
        pos=returns.index.get_loc(date)
        if not pos or not return_share_segment(str(date.date()),str(returns.index[pos-1].date()),transitions):
            raise ValueError('ADMITTED_RETURN_CROSSES_SHARE_UNIT_CHANGE')
    if not np.allclose(old.HDFCBANK.dropna().to_numpy(),returns.loc[old.HDFCBANK.notna()].to_numpy(),rtol=1e-12,atol=1e-15):
        raise ValueError('PREVIOUSLY_QUALIFIED_RETURNS_CHANGED')
    if any(flags.loc[d,'invalid_bar']or flags.loc[d,'invalid_identity']or flags.loc[d,'invalid_volume']for d in flags.index):
        raise ValueError('INVALID_DIRECT_RAW_SOURCE')
    extreme=[str(d.date())for d in flags.index[flags.extreme_or_nonfinite_return]]
    if extreme!=['2024-05-02','2025-08-26']:raise ValueError('UNEXPLAINED_RAW_UNIT_OR_RETURN_JUMP')
    if flags.prev_close_mismatch.any()or flags.suspicious_flat_run.any():raise ValueError('OFFICIAL_PREVIOUS_CLOSE_OR_FLAT_RUN_CONFLICT')
    supporting=[*previous['source_refs'],ref(paths[0]),ref(paths[1]),ref(folder/'operator_journal.json'),
        ref(folder/'hdf_official_history_query.json'),ref(folder/'hdf_official_history_download_context.json'),
        ref(ROOT/'outputs/rama_x_exploratory_b2_v1/v1/evidence/HDFCBANK_2025_BONUS_CURRENT_ISSUER.pdf'),
        ref(ROOT/'outputs/rama_x_exploratory_b2_v1/v1/hdfcbank_bonus_verification.json'),
        ref(ROOT/'outputs/b4_3/v2/action_sources/hdfcbank_2025.pdf')]
    source_ready=all(digest(ROOT/r['path'])==r['sha256']for r in supporting)
    if not source_ready:raise ValueError('SCOPED_EVIDENCE_HASH_CHANGED')
    date_rows=[]
    for i,(stamp,row)in enumerate(frame.iterrows()):
        d=str(stamp.date());fl=flags.loc[stamp];reasons=[]
        if pd.isna(returns.loc[stamp]):
            if not i:reasons.append('NO_PREVIOUS_CLOSE')
            if fl.action_effective_date:reasons.append('ACTION_EFFECTIVE_DATE')
            if fl.following_rejected_interval:reasons.append('FOLLOWING_REJECTED_INTERVAL')
            if fl.extreme_or_nonfinite_return:reasons.append('KNOWN_BONUS_OR_INITIAL_RETURN')
            if d in ['2026-01-16','2026-01-19']:reasons.append('PRESERVED_ACCEPTED_HISTORY_BOUNDARY')
            if not reasons:raise ValueError('UNEXPLAINED_DATE_REJECTION')
        date_rows.append(dict(session=d,symbol='HDFCBANK',series='EQ',
            scoped_isin='INE040A01034',isin_in_history_CSV=False,
            official_open=row.open,official_high=row.high,official_low=row.low,official_close=row.close,
            official_prev_close=row.prev_close,official_volume=int(row.volume),
            provider_close=provider[d]['close'],provider_volume=provider[d]['volume'],
            share_segment='PRE_BONUS_RAW'if d<'2025-08-26'else'POST_BONUS_RAW',
            action_effective=d in effective,conversion_applied=False,
            source_content_qualified=True,return_qualified=not pd.isna(returns.loc[stamp]),
            admitted_return=None if pd.isna(returns.loc[stamp])else float(returns.loc[stamp]),
            return_exclusions=';'.join(reasons),source_sha256=digest(paths[0]),
            source_repeat_sha256=digest(paths[1]),source_available_at=observed[-1],
            information_cutoff='2026-10-30'))
    with(OUT/'HDFCBANK_DATE_LEVEL_ADMISSION.csv').open('x',newline='')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(date_rows[0]));writer.writeheader();writer.writerows(date_rows)
    final=old.copy();final.HDFCBANK=returns
    final.to_csv(OUT/'FINAL_QUALIFIED_RETURNS.csv',float_format='%.17g')
    counts=covariance_gate(final,symbols,source_ready)
    save('hdfcbank_source_admission.json',dict(status='QUALIFIED_DIRECT_OFFICIAL_RAW_HISTORY',
        qualified_closes=len(frame),qualified_returns=int(returns.count()),rejected_returns=int(returns.isna().sum()),
        source_start=sessions[0],source_end=sessions[-1],isin='INE040A01034',instrument_key='NSE_EQ|INE040A01034',
        independent_raw_anchor_exact=True,stable_repeat=True,repeat_gap_seconds=separation,
        actual_observations=observed,source_refs=supporting,conversion_applied=False,
        provider_exact_adjustment_formula_qualified=False,price_basis='OFFICIAL_RAW_CLOSE_PRICE_RETURN',
        pre_bonus_rows=len(pre),pre_bonus_provider_differences=sum(bool(r['differing_fields'])for r in pre),
        post_bonus_exact_OHLCV_rows=len(post),previously_qualified_overlap_rows=195,
        actions=effective,transitions=transitions,unexplained_quality_triggers=0,
        original_publication_times=None,scoped_identity_from_bound_evidence_not_CSV=True,
        no_return_spans_unit_change=True,old_source_values_overwritten=False))
    save('official_provider_reconciliation.json',reconciliation)
    # Inspect immutable calibration membership/ordering and labels; never predict
    # again, refit or recompute historical slope from outcome labels.
    panel_path=ROOT/'outputs/b4_3/v2/feature_label_panel.parquet'
    panel=pd.read_parquet(panel_path)
    calibration_panel=panel[panel.eligible_feature&panel.target_rank.notna()&panel.decision.ge('2022-01-01')
        &panel.decision.lt('2023-01-01')&panel.target_end.lt('2023-01-01')]
    if len(calibration_panel)!=4400 or calibration_panel.decision.nunique()!=162:raise ValueError('CALIBRATION_PANEL_SCOPE_CHANGED')
    population={s:int(calibration_panel.symbol.eq(s).sum())for s in symbols}
    freeze_path=ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json'
    freeze=read(freeze_path)['payload']
    cal=calibration_gate(ROOT/'outputs/b4_3/v2/models/ridge_2023.json',ROOT/'outputs/b4_3/v2/calibration.json',freeze,symbols,population,source_ready)
    sizes=calibration_panel.groupby('decision').size()
    if sizes.min()!=15 or sizes.max()!=35:raise ValueError('CALIBRATION_CROSS_SECTION_DIFFERENT')
    cal.update(actual_review_at=now(),calibration_rows=len(calibration_panel),calibration_dates=162,
        historical_population_symbols=int(calibration_panel.symbol.nunique()),current_population_size=len(symbols),
        chronological_calibration_last_decision=str(calibration_panel.decision.max().date()),
        chronological_calibration_last_label=str(calibration_panel.target_end.max().date()),
        population_size_histogram={str(k):int(v)for k,v in sizes.value_counts().sort_index().items()},
        evidence_based_applicability='All15current names represented in original calibration, cross-sections already15–35; unchanged percentile rule intentionally accepts risk-eligible subsets; full current source basis now same screened raw-close convention. Frozen deployment assumption retained, without empirical current-accuracy claim.',
        earlier_block_resolution='HDFCBANK direct raw source removes conversion/basis conflict for consumed inputs; a separate efficacy revalidation is not invented as a mandatory gate',
        refs=[ref(panel_path),ref(freeze_path),ref(ROOT/'outputs/b4_3/v2/walk_forward_splits.csv'),ref(ROOT/'research/rama_rank/core.py'),ref(ROOT/'research/rama_rank/run.py')])
    save('frozen_calibration_admission.json',cal)
    source_at=max(observed)
    save('final_admission.json',dict(evaluated_at=now(),cutoff='2026-10-30',signal_session='2026-11-02',
        covariance=counts,calibration=cal['status'],HDFCBANK_qualified_returns=int(returns.count()),
        previous_HDFCBANK_returns=191,new_HDFCBANK_admitted_returns=int(returns.count())-191,
        common_return_dates=int(final.dropna().shape[0]),previous_common_dates=int(old.dropna().shape[0]),
        newly_admitted_common_dates=int((final.notna().all(axis=1)&~old.notna().all(axis=1)).sum()),
        source_available_at=source_at,new_Upstox_requests=0,real_Upstox_history_reused=True,
        new_official_exports=2,credentials_read=False,model_retraining=0,orders=0))
    # Alternative local source audit: informative contradictions are retained,
    # never normalized into a replacement history.
    vendor_path=ROOT/'research_data/normalized/daily/aswinv90/HDFCBANK.parquet'
    vendor=pd.read_parquet(vendor_path);v=vendor.loc[pd.to_datetime(vendor.date).eq('2024-05-02')].iloc[0]
    action_path=ROOT/'research_data/raw/indian_daily/CORPORATE_ACTIONS/corporate_actions.parquet'
    action=pd.read_parquet(action_path);a=action[action.Symbol.eq('HDFCBANK')&action.Ex_Date.between('2024-05-02','2026-10-30')]
    alternatives=dict(selected_source='Direct official NSE security-wise CSV, same source for all621HDFCBANKcloses',
        conversion_route_status='UNQUALIFIED_NOT_USED',vendor=dict(file=ref(vendor_path),raw_close=float(v.close),adjusted_close=float(v.adjusted_close),
           quantity=int(v.volume),raw_label_not_unadjusted_proof=True,qualified_for_replacement=False),
        local_actions=dict(file=ref(action_path),observed_in_window_ISINs=sorted(set(a.ISIN)),
           expected_ISIN='INE040A01034',wrong_identity_field=True,used_for_admission=False),
        archived_exchange_panel=dict(file=ref(ROOT/'outputs/b4_3/v2/screened_returns.parquet'),last_date='2023-12-29',
           before_required_current_window=True,joined_to_current=False),
        post_bonus_only=dict(observed_close_slots=len(post),upper_bound_possible_returns=len(post)-1,
           enough_for600=False,does_not_solve_pre_bonus_gate=True),
        no_sixteenth_stock=True,no_source_value_changed=True)
    save('independent_history_alternatives.json',alternatives)
    source_refs=[*supporting,*cal['refs'],alternatives['vendor']['file'],alternatives['local_actions']['file'],alternatives['archived_exchange_panel']['file'],
        ref(PRIOR/'completion_receipt.json'),ref(PRIOR/'QUALIFIED_RETURNS.csv'),ref(ROOT/'outputs/b4_3/v2/calibration.json'),
        ref(ROOT/'outputs/b4_3/v2/models/ridge_2023.json'),ref(ROOT/'research/rama_rank/risk.py'),ref(ROOT/'research/nse_direct_a35/numerics.py'),
        ref(ROOT/'research/nse_mvo_stability/optimizer.py'),ref(RANK/'current_ridge_result.json'),ref(RANK/'top10_shadow_target.json')]
    save('input_manifest.json',dict(sha256={r['path']:r['sha256']for r in source_refs}))
    print(json.dumps(read(OUT/'final_admission.json')))


if __name__=='__main__':main()
