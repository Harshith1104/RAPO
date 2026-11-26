"""Independent raw-source admission, calibration population and guarded solving."""
import copy
import csv
import io
import json
from datetime import datetime,timezone
import numpy as np
import pandas as pd
import pytest
from .core import (ROOT,OUT,PRIOR,HISTORY,RANK,read,digest,parse_official,reference_agreement,
                   return_share_segment,covariance_gate,calibration_gate,verify_clock,estimate_and_allocate)


def official_path():
    return OUT/'official_browser_final/downloads/02-05-2024-TO-30-10-2026-HDFCBANK-EQ-N.csv'


def sessions():return read(HISTORY/'calendar_review_v2.json')['sessions']


def test_complete_independent_official_raw_history_repeat_and_anchor():
    p=official_path();q=p.with_name(p.stem+'(1).csv')
    assert digest(p)==digest(q)=='5dbb9473c0846061141032bdbfee4630e0ace0543d15f6042cc00dbb649cd906'
    f=parse_official(p,sessions());assert len(f)==621 and f.equals(parse_official(q,sessions()))
    c=read(HISTORY/'source_conflicts.json')[0]
    assert reference_agreement(f,c['official']|dict(session=c['session']))
    assert f.loc['2024-05-02','close']==1532.25 and f.loc['2024-05-02','volume']==16737503


@pytest.mark.parametrize('case',['missing','duplicate','future','symbol','series','volume','OHLC','header'])
def test_direct_raw_conflicts_fail_closed(case,tmp_path):
    p=official_path();raw=p.read_text(encoding='utf-8-sig');reader=csv.DictReader(io.StringIO(raw));headers=reader.fieldnames;rows=list(reader)
    key=lambda name:next(k for k in headers if k.strip()==name)
    if case=='missing':rows.pop()
    if case=='duplicate':rows.append(rows[0])
    if case=='future':rows[0][key('Date')]='01-Nov-2026'
    if case=='symbol':rows[0][key('Symbol')]='HDFC'
    if case=='series':rows[0][key('Series')]='BE'
    if case=='volume':rows[0][key('Total Traded Quantity')]='1.5'
    if case=='OHLC':rows[0][key('Low Price')]='9999'
    if case=='header':headers=headers[:-1]+[headers[0]]
    target=tmp_path/'rejected.csv'
    with target.open('w',newline='')as stream:
        writer=csv.DictWriter(stream,fieldnames=headers,extrasaction='ignore');writer.writeheader();writer.writerows(rows)
    with pytest.raises(ValueError):parse_official(target,sessions())


def test_date_level_units_and_transition_masks_are_complete():
    f=pd.read_csv(OUT/'HDFCBANK_DATE_LEVEL_ADMISSION.csv',keep_default_na=False)
    assert len(f)==621 and f.session.nunique()==621 and f.return_qualified.sum()==607
    assert f.source_content_qualified.all()and not f.conversion_applied.any()and not f.isin_in_history_CSV.any()
    assert f.scoped_isin.eq('INE040A01034').all()
    assert f.loc[~f.return_qualified,'return_exclusions'].ne('').all()
    assert not f[f.session.isin(['2025-08-26','2025-08-28'])].return_qualified.any()
    assert f[f.session.eq('2025-08-29')].return_qualified.all()


@pytest.mark.parametrize('date,previous,valid',[
    ('2025-08-25','2025-08-22',True),('2025-08-26','2025-08-25',False),
    ('2025-08-28','2025-08-26',True),('2025-09-01','2025-08-25',False),
    ('2024-05-10','2024-05-09',False)])
def test_multiple_effective_actions_cannot_be_bridged(date,previous,valid):
    transitions=[dict(effective_date='2025-08-26'),dict(effective_date='2024-05-10')]
    assert return_share_segment(date,previous,transitions)==valid


def test_prebonus_provider_conflicts_retained_and_not_used_as_raw():
    r=read(OUT/'official_provider_reconciliation.json')
    assert len(r)==621 and sum(bool(x['differing_fields'])for x in r)==329
    assert all(not x['differing_fields']for x in r if x['session']>='2025-08-26')
    x=next(x for x in r if x['session']=='2024-05-02')
    assert x['official']['close']==1532.25 and x['provider']['close']==766.1
    assert x['provider']['volume']==2*x['official']['volume']
    assert read(OUT/'hdfcbank_source_admission.json')['provider_exact_adjustment_formula_qualified']is False


def test_history_alternative_identity_field_is_not_silently_spliced():
    a=read(OUT/'independent_history_alternatives.json')
    assert a['local_actions']['observed_in_window_ISINs']==['INE040A01018']
    assert a['local_actions']['expected_ISIN']=='INE040A01034'and not a['local_actions']['used_for_admission']
    assert a['vendor']['raw_close']==766.125 and not a['vendor']['qualified_for_replacement']
    assert a['post_bonus_only']['observed_close_slots']==292 and not a['post_bonus_only']['enough_for600']


def test_final_counts_recomputed_from_admitted_panel_not_diagnostics():
    f=pd.read_csv(OUT/'FINAL_QUALIFIED_RETURNS.csv',index_col=0,parse_dates=True)
    rank=read(RANK/'current_ridge_result.json');c=covariance_gate(f,rank['eligible_symbols'],True)
    assert c['status']=='QUALIFIED'and c['per_stock_valid_returns']['HDFCBANK']==607
    assert len(c['risk_eligible_symbols'])==15 and c['estimator_common_dates']==537
    old=pd.read_csv(PRIOR/'QUALIFIED_RETURNS.csv',index_col=0,parse_dates=True)
    assert len(old.dropna())==168 and (f.notna().all(axis=1)&~old.notna().all(axis=1)).sum()==369
    for symbol in old:
        np.testing.assert_allclose(f.loc[old[symbol].notna(),symbol],old[symbol].dropna(),rtol=1e-12,atol=1e-15)


@pytest.mark.parametrize('case',['HDF599','assets14','stock_order','future','source_unqualified'])
def test_frozen_final_covariance_gates(case):
    f=pd.read_csv(OUT/'FINAL_QUALIFIED_RETURNS.csv',index_col=0,parse_dates=True);names=list(f.columns);ready=True
    if case=='HDF599':f.loc[f.HDFCBANK.dropna().index[:8],'HDFCBANK']=np.nan
    if case=='assets14':f=f.drop(columns='HDFCBANK');names=list(f.columns)
    if case=='stock_order':names=names[::-1]
    if case=='future':f.index=f.index+pd.Timedelta(days=4)
    if case=='source_unqualified':ready=False
    try:result=covariance_gate(f,names,ready)
    except ValueError:return
    assert result['status']=='BLOCKED'


def inputs():
    freeze=read(ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json')['payload']
    rank=read(RANK/'current_ridge_result.json');population=read(OUT/'frozen_calibration_admission.json')['population_counts']
    return freeze,rank,population


def test_frozen_calibration_population_and_units_are_supported_without_refitting():
    c=read(OUT/'frozen_calibration_admission.json')
    assert c['status']=='QUALIFIED_FROZEN_MAP_APPLICATION'and len(c['population_counts'])==15
    assert min(c['population_counts'].values())>0 and c['population_counts']['HDFCBANK']==121
    assert c['calibration_rows']==4400 and c['calibration_dates']==162 and c['historical_population_symbols']==36
    assert c['minimum_calibration_cross_section']==15 and c['maximum_calibration_cross_section']==35
    assert c['candidate']['horizon']==20 and c['candidate']['units']=='daily_decimal_active_price_return'
    assert c['candidate']['slope_20']>0 and not c['requires_current_future_labels']
    assert not c['application_requires_new_fit']and not c['current_accuracy_or_alpha_established']
    assert c['mean_vector']is None


@pytest.mark.parametrize('case',['feature_order','preprocessing','new_population','unqualified_basis','model_hash'])
def test_calibration_incompatibility(case,tmp_path):
    freeze,rank,population=inputs();model=ROOT/'outputs/b4_3/v2/models/ridge_2023.json';ready=True
    if case=='feature_order':freeze['feature_names']=freeze['feature_names'][::-1]
    if case=='preprocessing':freeze['artifact']['scale'][0]*=2
    if case=='new_population':population['HDFCBANK']=0
    if case=='unqualified_basis':ready=False
    if case=='model_hash':model=tmp_path/'different_model.json';model.write_text('{}')
    try:c=calibration_gate(model,ROOT/'outputs/b4_3/v2/calibration.json',freeze,rank['eligible_symbols'],population,ready)
    except ValueError:return
    assert c['status']=='BLOCKED_SOURCE_BASIS'


@pytest.mark.parametrize('at',[datetime(2026,10,31,5,tzinfo=timezone.utc),datetime(2026,11,2,3,45,tzinfo=timezone.utc),datetime(2026,11,3,tzinfo=timezone.utc)])
def test_actual_clock_refuses_future_inference_and_backdating(at):
    with pytest.raises(ValueError):verify_clock(read(RANK/'current_ridge_result.json'),at)


def test_any_missing_final_gate_emits_no_weights_and_no_estimator(monkeypatch):
    def forbidden(*a,**k):raise AssertionError('NO_UNQUALIFIED_ESTIMATION_OR_ORDERS')
    monkeypatch.setattr('research.nse_direct_a35.numerics.estimate',forbidden)
    monkeypatch.setattr('research.nse_mvo_stability.optimizer.allocate',forbidden)
    rank=read(RANK/'current_ridge_result.json');cal=read(OUT/'frozen_calibration_admission.json')
    for bad in ['calibration','covariance']:
        c=copy.deepcopy(cal);cov=dict(status='QUALIFIED')
        if bad=='calibration':c['status']='BLOCKED'
        else:cov['status']='BLOCKED'
        r=estimate_and_allocate(rank,c,cov,None,datetime(2026,10,31,9,tzinfo=timezone.utc))
        assert r['weights']is None and r['estimator_calls']==r['optimizer_calls']==0


def test_solver_constraints_and_reproducibility_on_synthetic_only(monkeypatch):
    from research.rama_rank.core import daily_mu
    def no_model_fit(*a,**k):raise AssertionError('NO_MODEL_RETRAINING')
    monkeypatch.setattr('sklearn.linear_model.Ridge.fit',no_model_fit)
    monkeypatch.setattr('sklearn.covariance.LedoitWolf.fit',no_model_fit)
    monkeypatch.setattr('research.nse_direct_a35.numerics.estimate',lambda a,k:(np.eye(15)*.0001,dict(synthetic=True)))
    names=[f'SYNTHETIC{i}'for i in range(15)];f=pd.DataFrame(.001,index=pd.bdate_range(end='2026-10-30',periods=650),columns=names)
    rank=dict(cutoff='2026-10-30',signal_session='2026-11-02',evaluated_at='2026-10-31T06:00:00+00:00',
              eligible_symbols=names,scores={s:i/15 for i,s in enumerate(names)},model_hash='SYNTHETIC')
    cal=read(OUT/'frozen_calibration_admission.json');cal['model_hash']='SYNTHETIC'
    cov=covariance_gate(f,names,True);at=datetime(2026,10,31,9,tzinfo=timezone.utc)
    r=estimate_and_allocate(rank,cal,cov,f,at);q=estimate_and_allocate(rank,cal,cov,f,at)
    assert r==q and min(r['weights'].values())>=0 and max(r['weights'].values())<=.10000001
    assert abs(sum(r['weights'].values())-.9)<1e-7 and abs(r['cash']-.1)<1e-7 and r['orders']==0
    assert np.isfinite(r['mu']).all()and r['risk_daily']>0
