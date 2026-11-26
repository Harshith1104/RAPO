"""AX2bounded data/research tests:no recorder,account or market fits."""
import copy
from pathlib import Path
import json
import numpy as np
import pandas as pd
import pytest
from research.rama_x_ax2.core import (ROOT,OUT,PILOT,GAPS,SUPPORT,read,digest,canonical,availability_bound,
    qualified_observation,preserve_positive_corrections,volume_surprise,build_matrices,matched_experiment,output)
from research.rama_x_ax2.prepare import provider_recovery

def source_row():
    return dict(completed_at='2023-06-15T16:45:00+05:30',observed_at='2023-06-15T16:50:00+05:30',source_hash_verified=True,
        **{k:True for k in SUPPORT})

def synthetic_panel(n=1400):
    dates=pd.bdate_range('2017-01-02',periods=n);rng=np.random.default_rng(812)
    r=pd.DataFrame(rng.normal(.0001,.003,(n,16)),index=dates,columns=PILOT)
    v=pd.DataFrame(rng.integers(10000,20000,(n,16)),index=dates,columns=PILOT)
    return r,v,pd.DataFrame(True,index=dates,columns=PILOT)

def test_exact_fixed_pilot_and_original_gap_diagnosis():
    d=read(OUT/'data_qualification.json');assert d['pilot']==list(PILOT) and len(PILOT)==16
    assert d['pilot_missing_original_rows']==128 and d['original40_missing_rows']==320
    q=pd.read_csv(OUT/'annual_gap_search.csv');assert len(q)==8 and q.any_symbol_any_series_rows.eq(0).all()
    m=pd.read_csv(OUT/'pilot_gap_manifest.csv');assert len(m)==128 and m.groupby('session').size().eq(16).all()
    assert set(m.session)==set(GAPS) and not m.historical_gap_isin_confirmed.any()

def test_actual_archived_content_recovery_is_separate_from_historical_availability():
    recovered,receipts,h=provider_recovery()
    pilot=recovered[recovered.in_pilot];assert len(recovered)==18 and len(pilot)==12
    assert set(pilot.symbol)=={'INFY','ICICIBANK'} and pilot.session.nunique()==6
    assert pd.to_datetime(pilot.observed_at,utc=True).dt.year.eq(2026).all()
    assert not pilot.historical_availability_supported.any() and not pilot.volume_units_supported.any()
    assert all(digest(ROOT/q['path'])==q['sha256'] for q in receipts)
    assert h==digest(ROOT/'outputs/b4_2/v2/acquisition.json')

def test_recovered_source_rows_not_silently_promoted_or_spliced_into_prior_returns():
    q=read(OUT/'execution_receipt.json');assert q['B2_trained'] is q['V1_trained'] is False
    assert q['new_market_predictions']==0 and q['recovered_content_not_used_to_fit']
    assert len(pd.read_parquet(OUT/'recovered_content_ONLY.parquet'))==12
    assert pd.read_parquet(OUT/'NEW_MARKET_predictions.parquet').empty

def test_publisher_calendar_filter_is_evidence_not_proven_root_cause():
    q=pd.read_csv(OUT/'gap_diagnosis.csv')
    assert q.classification.str.contains('UPSTREAM').all() and q.annual_source_rows.eq(0).all()
    assert q.cause_boundary.str.contains('not proven').all()
    assert q.calendar_disposition.str.contains('do not relabel holiday').all()

def test_observed2026record_cannot_be_backdated_into2023prediction():
    q=source_row();q['observed_at']='2026-10-23T16:50:00+05:30'
    assert not qualified_observation(q,'2023-06-16T09:15:00+05:30')

def test_supported_conservative_availability_bound_does_not_require_original_download_time():
    q=source_row();q.pop('observed_at');q.update(availability_upper_bound='2023-06-16T07:00:00+05:30',bound_documented=True,contemporaneous_version_supported=True)
    assert qualified_observation(q,'2023-06-16T09:15:00+05:30')
    q['contemporaneous_version_supported']=False
    assert not qualified_observation(q,'2023-06-16T09:15:00+05:30')

@pytest.mark.parametrize('field',SUPPORT)
def test_unknown_or_false_scope_never_becomes_positive_qualification(field):
    q=source_row();q[field]=False;assert not qualified_observation(q,'2023-06-16T09:15:00+05:30')
    q[field]='True';assert not qualified_observation(q,'2023-06-16T09:15:00+05:30')

def test_exact_cutoff_and_naive_times_fail_closed():
    q=source_row();q['observed_at']='2023-06-16T09:15:00+05:30'
    assert not qualified_observation(q,'2023-06-16T09:15:00+05:30')
    q['observed_at']='2023-06-15T16:50:00'
    with pytest.raises(ValueError):qualified_observation(q,'2023-06-16T09:15:00+05:30')

@pytest.mark.parametrize('kind',['dividend','split','bonus','rights','identity','basis'])
def test_known_correction_not_suppressed_by_unknown_entry_or_incomplete_export(kind):
    event=dict(type=kind,effective_date='2023-06-01');unknown=dict(type='UNKNOWN',effective_date='2023-06-02')
    one=preserve_positive_corrections([], [event,unknown],scope_start='2023-01-01',scope_end='2023-12-31',source_supported=True,complete_export=False)
    assert one['requires_exclusion'] and len(one['confirmed'])==1 and one['unknown']==[unknown]
    second=preserve_positive_corrections(one['confirmed'],[],scope_start='2023-01-01',scope_end='2023-12-31',source_supported=False,complete_export=False)
    assert second['requires_exclusion'] and second['confirmed']==[event] and not second['absence_established']

def test_absence_needs_supported_complete_scope_and_unrelated_dates_isolated():
    q=preserve_positive_corrections([],[],scope_start='2023-01-01',scope_end='2023-12-31',source_supported=True,complete_export=False)
    assert q['state']=='UNKNOWN' and not q['absence_established']
    q=preserve_positive_corrections([],[],scope_start='2023-01-01',scope_end='2023-12-31',source_supported=True,complete_export=True)
    assert q['state']=='VERIFIED_ABSENCE'
    q=preserve_positive_corrections([],[dict(type='dividend',effective_date='2024-01-01')],scope_start='2023-01-01',scope_end='2023-12-31',source_supported=True,complete_export=True)
    assert not q['requires_exclusion']

@pytest.mark.parametrize('invalid',['2023-06-99','2023-02-30','June1,2023',None])
def test_invalid_effective_date_stays_unknown_and_cannot_erase_known_fact(invalid):
    old=dict(type='dividend',effective_date='2023-06-01')
    bad=dict(type='split',effective_date=invalid)
    q=preserve_positive_corrections([old],[bad],scope_start='2023-01-01',scope_end='2023-12-31',source_supported=True,complete_export=True)
    assert q['confirmed']==[old] and q['unknown']==[bad] and q['requires_exclusion']
    unproven=preserve_positive_corrections([],[bad],scope_start='2023-01-01',scope_end='2023-12-31',source_supported=True,complete_export=True)
    assert unproven['state']=='UNKNOWN' and not unproven['absence_established']

def test_volume_formula_excludes_current_observation_from_reference_and_future():
    r,v,ok=synthetic_panel(80);v.iloc[:]=100;v.iloc[30,0]=10000
    x=volume_surprise(v,r,ok);assert x.iloc[31,0]==pytest.approx(np.log(100)) and x.iloc[30,0]==pytest.approx(0)
    future=v.copy();future.iloc[40:]=999999;xx=volume_surprise(future,r,ok)
    pd.testing.assert_frame_equal(x.iloc[:41],xx.iloc[:41])

@pytest.mark.parametrize('bad',[0,-1,100.5,np.nan])
def test_missing_volume_cannot_be_inferred_or_forward_filled(bad):
    r,v,ok=synthetic_panel(80);v=v.astype(float);v.iloc[30,0]=bad
    x=volume_surprise(v,r,ok)
    assert x.iloc[31:52,0].isna().all() and pd.notna(x.iloc[52,0])

def test_unit_transition_resets_full21slot_volume_window_and_boolean_mask_required():
    r,v,ok=synthetic_panel(80);ok.iloc[30:32,0]=False;x=volume_surprise(v,r,ok)
    assert x.iloc[31:53,0].isna().all() and pd.notna(x.iloc[53,0])
    with pytest.raises(ValueError):volume_surprise(v,r,ok.astype(int))

def test_only_one_volume_feature_added_and_same_eligible_sample_for_both_models():
    r,v,ok=synthetic_panel(400);p=build_matrices(r,v,ok,dict(all_observations_qualified=True,sample_kind='SYNTHETIC_ONLY'))
    assert len(p['B2_features'])==15 and p['V1_features']==p['B2_features']+['volume_surprise20']
    assert not p['eligible'].iloc[:190].any().any()
    assert all(q.notna().equals(p['eligible']) for q in [p['base']['ret1'],p['volume']])
    missing=r.copy();missing.iloc[300:310,0]=np.nan;other=build_matrices(missing,v,ok,dict(all_observations_qualified=True,sample_kind='SYNTHETIC_ONLY'))
    pd.testing.assert_series_equal(p['eligible'].iloc[290],other['eligible'].iloc[290])

@pytest.mark.parametrize('fault',['unrelated16','reordered16'])
def test_exact_predefined_pilot_identities_and_order_are_enforced(fault):
    r,v,ok=synthetic_panel(400)
    if fault=='unrelated16':
        names=[f'UNDECLARED{i}' for i in range(16)];r.columns=v.columns=ok.columns=names
    else:r=r.iloc[:,::-1];v=v.iloc[:,::-1];ok=ok.iloc[:,::-1]
    with pytest.raises(ValueError,match='FIXED16'):build_matrices(r,v,ok,dict(all_observations_qualified=True,sample_kind='SYNTHETIC_ONLY'))

def test_real_gate_fails_before_estimator_construction(monkeypatch):
    import research.rama_x_ax2.core as core
    monkeypatch.setattr(core,'fit_linear',lambda *a,**k:(_ for _ in ()).throw(AssertionError('HISTORICAL_FIT_REACHED')))
    spec=read(OUT/'experiment_specification.json')
    with pytest.raises(PermissionError):matched_experiment({},spec)
    r,v,ok=synthetic_panel(400)
    with pytest.raises(PermissionError):build_matrices(r,v,ok,dict(all_observations_qualified=False,sample_kind='QUALIFIED_HISTORICAL_EXPLORATORY'))

@pytest.fixture(scope='module')
def synthetic_run():
    r,v,ok=synthetic_panel();p=build_matrices(r,v,ok,dict(all_observations_qualified=True,sample_kind='SYNTHETIC_ONLY'))
    spec=dict(input_gate_passed=True,synthetic=True,ridge_alpha=100,volume_window=20,horizon=20,evaluation_years=[2021,2022])
    return r,v,ok,p,spec,matched_experiment(p,spec)

def test_actual_synthetic_walkforward_matches_dates_names_and_purges_label_boundaries(synthetic_run):
    r,v,ok,p,spec,(pred,artifacts,metrics)=synthetic_run
    assert set(pred.model)=={'B2','V1'} and len(artifacts)==4
    counts=pred.groupby(['decision','symbol']).model.nunique();assert counts.eq(2).all()
    assert len(metrics)>0 and set(metrics.fold)=={2021,2022}
    for a in artifacts:
        assert a['diagnostics']['maximum_label_end']<f"{a['year']-2}-01-01" and a['diagnostics']['training_dates']>=126
    assert all(a['diagnostics']['intercept_penalized'] is False for a in artifacts)

def test_synthetic_model_fits_are_exactly_reproducible_and_not_market_outputs(synthetic_run):
    r,v,ok,p,spec,result=synthetic_run;other=matched_experiment(p,spec)
    pd.testing.assert_frame_equal(result[0],other[0]);assert result[1]==other[1]
    pd.testing.assert_frame_equal(result[2],other[2]);assert result[0].source_scope.eq('SYNTHETIC_TEST_ONLY').all()
    assert pd.read_parquet(OUT/'NEW_MARKET_predictions.parquet').empty

def test_synthetic_future_features_and_labels_cannot_change_earlier_fit(synthetic_run):
    r,v,ok,p,spec,result=synthetic_run
    altered=r.copy();changed_volume=v.copy();cut=pd.Timestamp('2021-07-01')
    altered.loc[cut:]=.15;changed_volume.loc[cut:]=1000000
    other=build_matrices(altered,changed_volume,ok,dict(all_observations_qualified=True,sample_kind='SYNTHETIC_ONLY'))
    q=matched_experiment(other,spec)
    # Frozen2021models train strictly before2019;2021futurelabels/cross-sections
    # can change scoring but never the model or earlier predictions.
    assert result[1][:2]==q[1][:2]
    old=result[0][result[0].decision.lt('2021-07-01')];new=q[0][q[0].decision.lt('2021-07-01')]
    pd.testing.assert_frame_equal(old.reset_index(drop=True),new.reset_index(drop=True))

def test_spec_registry_and_output_namespace_immutable(tmp_path):
    f=read(OUT/'freeze_receipt.json');p=read(OUT/'experiment_specification.json')
    assert canonical(p)==f['protocol_hash'] and digest(OUT/'experiment_specification.json')==f['protocol_sha256']
    assert p['sector']=='NOTREQUIREDANDNOTPARTOFAX2' and p['hyperparameter_search_budget']==0
    assert p['added_feature'].startswith('log(actualvolume_s)')
    with pytest.raises(FileExistsError):output(OUT/'experiment_specification.json')
    with pytest.raises(PermissionError):output(tmp_path/'not_AX2.json')
