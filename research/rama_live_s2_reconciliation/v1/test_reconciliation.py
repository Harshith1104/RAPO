"""Record-level evidence, full joint-window guards and real-input refusal."""
import copy
import csv
import io
from datetime import datetime,timezone
from decimal import Decimal
import numpy as np
import pandas as pd
import pytest
from .core import (ROOT,OUT,HISTORY,RANK,read,digest,reconcile_actions,basis_diagnostics,
                   all_gates,conditional_calculation,risk_counts)


def artifacts():
    old=HISTORY/'official_browser_final/downloads/CF-CA-equities-01-05-2024-to-15-01-2026.csv'
    new=OUT/'official_browser_final/downloads/CF-CA-equities-01-05-2024-to-15-01-2026.csv'
    first=read(OUT/'official_browser_final/action_range_first_page.json')
    last=read(OUT/'official_browser_final/action_range_last_page.json')
    return old,new,first,last


def test_action_delta_identified_by_records_not_count_arithmetic():
    old,new,first,last=artifacts();r=reconcile_actions(old,new,first,last)
    assert r['status']=='PASS_OBSERVED_QUERY_RECONCILED'
    assert r['old_rows']==4276 and r['new_rows']==r['visible_count']==4277
    assert r['unchanged_records']==4276 and not r['removed_records']
    assert len(r['added_records'])==1 and r['added_records'][0]['SYMBOL']=='COASTCORP'
    assert r['added_records'][0]['EX-DATE']=='20-Sep-2024'
    assert r['old_duplicate_records']==r['new_duplicate_records']==0
    assert r['old_physical_lines']==4277 and r['new_physical_lines']==4278


def test_first_last_pages_independently_match_export_content():
    r=read(OUT/'action_record_reconciliation.json')
    assert [p['observed_rows']for p in r['pages']]==[50,27]
    assert all(p['all_rows_reconciled']for p in r['pages'])
    assert all(len(row['matching_csv_record_numbers'])==1 for p in r['pages']for row in p['matches'])


def test_old_export_stays_blocked_even_if_header_brings_line_count_to4277():
    old,new,first,last=artifacts();r=reconcile_actions(old,old,first,last)
    assert r['new_physical_lines']==4277 and r['new_rows']==4276 and not r['complete_observed_query']


@pytest.mark.parametrize('case',['count','last_count','last_range','filter','origin','purpose'])
def test_count_scope_and_record_disagreements_fail_closed(case):
    old,new,first,last=artifacts()
    if case=='count':first['body']=first['body'].replace('of 4277 records','of 4278 records')
    if case=='last_count':last['body']=last['body'].replace('4277','4278')
    if case=='last_range':next(r for r in last['visible_controls']if 'EQfromCA'in r['html'])['value']='02-05-2024'
    if case=='filter':next(r for r in first['visible_controls']if 'EQcompanyWrap'in r['html'])['value']='HDFC'
    if case=='origin':last['url']='https://example.com/'
    if case=='purpose':last['body']=last['body'].replace('Rights 45:301 @ Premium Rs 290/-','FABRICATED PURPOSE')
    try:r=reconcile_actions(old,new,first,last)
    except ValueError:return
    assert r['status']=='BLOCKED'


def test_bonus_direction_does_not_create_exact_inverse_or_transform():
    r=read(HISTORY/'source_conflicts.json')[0];x=basis_diagnostics(r['official'],r['provider'])
    assert x['quantity_multiplier']==2 and not x['exact_invertible_price_factor']
    values={r['field']:r for r in x['price_comparisons']}
    assert Decimal(values['close']['exact_half'])==Decimal('766.125')
    assert Decimal(values['close']['twice_provider_minus_official'])==Decimal('-.05')
    assert Decimal(values['low']['twice_provider_minus_official'])==Decimal('.05')
    assert not x['deterministic_transformation_admitted']


def test_verified_bonus_dates_not_confused_with_record_or_allotment():
    x=read(OUT/'hdfcbank_basis_review.json')
    assert x['status']=='BLOCKED'and not x['transform_applied']
    assert [r['date']for r in x['verified_timeline']][-3:]==['2025-08-26','2025-08-27','2025-08-28']
    assert all(digest(ROOT/r['path'])==r['sha256']for r in x['independent_sources'])


def test_original_conflicting_prices_and_volumes_remain_preserved():
    x=read(HISTORY/'source_conflicts.json')[0]
    assert x['official']['close']==1532.25 and x['provider']['close']==766.1
    assert x['official']['volume']==16737503 and x['provider']['volume']==33475006
    assert not x['silent_correction']


def test_14_interval_extensions_apply_existing_frozen_composite_rule():
    from research.qualification_b48.review_v3 import composite_conclusion
    rows=read(OUT/'identity_extension_review.json')
    assert sum(r['full_window_supported']for r in rows)==14
    for r in rows:
        assert r['conclusion']==composite_conclusion(r['facts'])
        assert r['anchor2024']['ISIN']==r['anchor2026']['ISIN']==r['isin']
        assert r['information_cutoff']=='2026-10-30'
        assert all(digest(ROOT/ref['path'])==ref['sha256']for ref in r['source_refs'])
        if r['symbol']=='HDFCBANK':
            assert not r['full_window_supported']and r['qualified_interval'][0]=='2026-01-16'
        else:assert r['full_window_supported']and all(r['facts'].values())


@pytest.mark.parametrize('fact',['action_scope_supported','no_unresolved_structural_event','stable_security_id_and_face_value','no_unresolved_identity_change','independent_ohlc_anchors_agree','provider_observations_hash_bound'])
def test_single_interval_fact_failure_cannot_be_overridden_by_matching_master(fact):
    from research.qualification_b48.review_v3 import composite_conclusion
    f=copy.deepcopy(read(OUT/'identity_extension_review.json')[0]['facts']);f[fact]=False
    assert not composite_conclusion(f)['price_basis_supported']


def test_every_lost_date_and_stock_cell_explained_exactly():
    f=pd.read_csv(OUT/'COMMON_DATE_GAP_MATRIX.csv',keep_default_na=False)
    assert len(f)==621*15 and not f.duplicated(['session','symbol']).any()
    lost=f[~f.diagnostic_return_valid]
    assert len(lost)==164 and lost.session.nunique()==84
    assert lost.diagnostic_exclusion_reasons.ne('').all()
    assert f.observation_present.all()and not f.missing_calendar_session.any()
    r=read(OUT/'common_date_reconciliation.json')
    assert r['mutually_exclusive_date_classes']==dict(INITIAL_RETURN_AND_FOLLOWING=2,CORPORATE_ACTION_OR_FOLLOWING=80,PRESERVED_HISTORY_BOUNDARY=2)
    assert sum(r['mutually_exclusive_date_classes'].values())==621-r['diagnostic_common_dates']==84
    assert r['diagnostic_common_dates']==537 and r['qualified_counts']['all_cohort_common_dates']==168


def test_preserved_boundary_masks_and_special_sessions_not_filled_or_dropped():
    f=pd.read_csv(OUT/'COMMON_DATE_GAP_MATRIX.csv',keep_default_na=False)
    for date in ['2026-01-16','2026-01-19']:
        assert f[f.session.eq(date)].diagnostic_exclusion_reasons.str.contains('PRESERVED_ACCEPTED_HISTORY_BOUNDARY_EXCLUSION').all()
    for date in ['2024-05-18','2025-02-01','2026-02-01','2024-11-01','2025-10-21']:
        assert len(f[f.session.eq(date)])==15


def test_new_returns_do_not_change_previously_qualified_values():
    old=pd.read_csv(HISTORY/'QUALIFIED_RETURNS.csv',index_col=0,parse_dates=True)
    new=pd.read_csv(OUT/'QUALIFIED_RETURNS.csv',index_col=0,parse_dates=True)
    for s in old:
        np.testing.assert_allclose(old[s].dropna(),new.loc[old[s].notna(),s],rtol=1e-12,atol=1e-15)
    assert new.HDFCBANK.count()==191
    assert new.drop(columns='HDFCBANK').count().min()>=600
    assert len(new.dropna())==168


def test_537_common_satisfies_numeric126_but_14assets_never_satisfies15():
    original=pd.read_csv(HISTORY/'CANDIDATE_SCREENED_RETURNS_NOT_ADMITTED.csv',index_col=0,parse_dates=True)
    r=risk_counts(original,list(original.columns))
    assert r['status']=='QUALIFIED'and r['estimator_common_dates']==537
    limited=original.drop(columns='HDFCBANK');r=risk_counts(limited,list(limited.columns))
    assert r['status']=='BLOCKED'and len(r['risk_eligible_symbols'])==14


def test_calibration_model_order_preprocessing_and_scale_bindings():
    c=read(OUT/'calibration_review.json')
    assert c['exact_model_values_match_frozen']and c['feature_order_match']
    assert c['feature_order']==c['frozen_feature_order']
    assert c['feature_dimensions']==c['scaling_dimensions']==c['median_imputation_dimensions']==15
    assert c['candidate']['horizon']==20 and c['candidate']['units']=='daily_decimal_active_price_return'
    assert c['candidate']['calibration_end']=='2022-12-30'
    assert c['current_mu']is None and c['actual_qualified_risk_pool_size']==14
    assert c['status']!='QUALIFIED' and not c['new_fit_required']


@pytest.mark.parametrize('missing',['A','B','C','D','E'])
def test_each_independent_gate_blocks_inference(missing,monkeypatch):
    def forbidden(*a,**k):raise AssertionError('NO_UNQUALIFIED_COMPUTATION')
    monkeypatch.setattr('research.nse_direct_a35.numerics.estimate',forbidden)
    monkeypatch.setattr('research.nse_mvo_stability.optimizer.allocate',forbidden)
    gates={k:dict(status='PASS')for k in 'ABCDE'};gates[missing]['status']='BLOCKED'
    rank=read(RANK/'current_ridge_result.json')
    r=conditional_calculation(gates,rank,datetime(2026,10,31,8,tzinfo=timezone.utc),{},None)
    assert r['status']=='BLOCKED'and r['weights']is None and r['failed_gates']==[missing]


@pytest.mark.parametrize('at',[datetime(2026,10,31,5,tzinfo=timezone.utc),datetime(2026,11,2,3,45,tzinfo=timezone.utc),datetime(2026,11,3,tzinfo=timezone.utc)])
def test_no_backdating_or_future_inference_admission(at):
    gates={k:dict(status='PASS')for k in 'ABCDE'}
    r=all_gates(gates,read(RANK/'current_ridge_result.json'),at)
    assert not r['eligible_for_recorded_session']and r['status']=='BLOCKED'


def test_current_real_inputs_never_estimate_fit_rerank_or_optimize(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('NO_CURRENT_ESTIMATE_FIT_OR_INFERENCE')
    for name in ['research.nse_direct_a35.numerics.estimate','research.nse_mvo_stability.optimizer.allocate',
                 'research.rama_rank.core.daily_mu','sklearn.linear_model.Ridge.fit','sklearn.covariance.LedoitWolf.fit']:
        monkeypatch.setattr(name,forbidden)
    p=read(OUT/'qualification_result.json');rank=read(RANK/'current_ridge_result.json')
    q=pd.read_csv(OUT/'QUALIFIED_RETURNS.csv',index_col=0,parse_dates=True)
    r=conditional_calculation(p['gates'],rank,datetime(2026,10,31,8,tzinfo=timezone.utc),read(OUT/'calibration_review.json'),q)
    assert r['failed_gates']==['B','C','D','E']and r['current_optimizer_calls']==r['current_estimator_calls']==0
    assert p['source_requests']['new_Upstox_requests']==p['virtual_orders']==p['brokerage_orders']==0
    assert not (OUT/'CURRENT_S2_PORTFOLIO.csv').exists()
