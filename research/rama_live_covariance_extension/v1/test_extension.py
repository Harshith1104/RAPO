"""Real evidence refusal and synthetic threshold/feasibility checks; no fits."""
import copy
from datetime import datetime, timezone, timedelta
import numpy as np
import pandas as pd
import pytest
from .core import (ROOT, OUT, RANK, read, digest, bars, compare, stable_pair, risk_counts,
                   action_coverage, interval_admission, check_signal, conditional_s2)


def frame(rows=756):
    names = [f'SYNTHETIC{i}' for i in range(15)]
    return pd.DataFrame(.001, index=pd.bdate_range(end='2026-10-30',periods=rows),columns=names)


def test_600_is_per_stock_and126_is_common_not600_common():
    f = frame()
    for i,s in enumerate(f.columns):
        f.iloc[126+(np.arange(156)+i*53)%630,i] = np.nan
    result = risk_counts(f,list(f.columns))
    assert set(result['per_stock_valid_returns'].values()) == {600}
    assert result['all_cohort_common_dates'] == 126
    assert result['status'] == 'QUALIFIED' and not result['requires_600_common_dates']


def test_600_per_name_does_not_imply_common_date_qualification():
    f = frame()
    for i,s in enumerate(f.columns):
        f.iloc[(np.arange(156)+i*61)%756,i] = np.nan
    result = risk_counts(f,list(f.columns))
    assert set(result['per_stock_valid_returns'].values()) == {600}
    assert result['all_cohort_common_dates'] < 126 and result['status'] == 'BLOCKED'


@pytest.mark.parametrize('count,expected',[(599,'BLOCKED'),(600,'QUALIFIED'),(601,'QUALIFIED')])
def test_threshold(count,expected):
    f = frame(count)
    assert risk_counts(f,list(f.columns))['status'] == expected


def test_return_before_last756_slots_cannot_fill_shortfall():
    f = frame(850);f.iloc[-157:,0]=np.nan
    assert risk_counts(f,list(f.columns))['per_stock_valid_returns'][f.columns[0]] == 599


@pytest.mark.parametrize('case',['future','duplicate','order','column_order','infinity','impossible_return'])
def test_session_stock_and_units_guards(case):
    f = frame();names = list(f.columns)
    if case == 'future':f.index = f.index + pd.Timedelta(days=4)
    if case == 'duplicate':f.index = [f.index[0]] * len(f)
    if case == 'order':f=f.iloc[::-1]
    if case == 'column_order':names=names[::-1]
    if case == 'infinity':f.iloc[0,0]=np.inf
    if case == 'impossible_return':f.iloc[0,0]=-1
    with pytest.raises(ValueError):risk_counts(f,names)


def observed_pair():
    a=read(OUT/'requests/ICICIBANK.part1.1.json');b=read(OUT/'requests/ICICIBANK.part1.2.json')
    return bars(read(ROOT/a['file']),a['instrument_key'],a['start'],a['end']),bars(read(ROOT/b['file']),b['instrument_key'],b['start'],b['end']),a,b


def test_real_repeat_is_stable_and_source_hashes_match():
    a,b,r1,r2=observed_pair()
    assert not compare(a,b)
    assert stable_pair(a,b,r1['retrieved_at'],r2['retrieved_at'])>=2
    for r in [r1,r2]:assert digest(ROOT/r['file'])==r['sha256']


def test_fixed_acquisition_budget_completed_without_retries_or_redundant2026_fetches():
    receipts=read(OUT/'provider_receipts.json');plan=read(OUT/'acquisition_plan.json')
    assert len(receipts)==plan['max_logical_requests']==60
    assert len({r['symbol'] for r in receipts})==15 and sum(r['attempts'] for r in receipts)==60
    assert all(r['end']<='2026-01-16' and r['kind']=='daily' and r['bytes']<4000000 for r in receipts)
    assert sum(r['rows'] for r in receipts)==12840


@pytest.mark.parametrize('pilot',[True,False])
def test_completed_acquisition_cannot_repeat_or_reload_credentials(pilot,monkeypatch):
    def forbidden(*args,**kwargs):raise AssertionError('NO_REFETCH_OR_CREDENTIAL_READ')
    from . import acquire
    monkeypatch.setattr(acquire,'load_settings',forbidden)
    monkeypatch.setattr('research.prospective_b45.provider.HistoricalCandleSource.get',forbidden)
    acquire.run(pilot)


@pytest.mark.parametrize('field',['open','high','low','close','volume','instrument_key','missing'])
def test_conflicting_observations_rejected(field):
    a,b,r1,r2=observed_pair();date=min(b);b=copy.deepcopy(b)
    if field=='missing':del b[date]
    elif field=='instrument_key':b[date][field]='NSE_EQ|INE000A01000'
    else:b[date][field]+=1
    with pytest.raises(ValueError,match='CONFLICTING'):stable_pair(a,b,r1['retrieved_at'],r2['retrieved_at'])


def test_repeat_requires_separation():
    a,b,r1,r2=observed_pair()
    with pytest.raises(ValueError,match='SEPARATION'):stable_pair(a,b,r1['retrieved_at'],r1['retrieved_at'])


@pytest.mark.parametrize('case',['duplicate','future','bad_volume','bad_ohlc','bad_time'])
def test_raw_bar_validation(case):
    r=read(OUT/'requests/ICICIBANK.part1.1.json');body=read(ROOT/r['file']);row=body['data']['candles'][0]
    if case=='duplicate':body['data']['candles'].append(row)
    if case=='future':row[0]='2027-01-01T00:00:00+05:30'
    if case=='bad_volume':row[5]=.5
    if case=='bad_ohlc':row[2]=0
    if case=='bad_time':row[0]=row[0].replace('00:00:00','12:00:00')
    with pytest.raises(ValueError):bars(body,r['instrument_key'],r['start'],r['end'])


def test_official_export_count_mismatch_is_evidence_not_complete_query():
    r=read(OUT/'official_action_coverage.json')
    assert r['visible_count']==4277 and r['csv_data_rows']==4276 and r['difference']==1
    assert not r['complete_observed_query']


@pytest.mark.parametrize('case',['range','origin','filter','unobserved_count'])
def test_official_scope_cannot_be_assumed(case):
    s=read(OUT/'official_browser_final/actions_long_range_before_download.json')
    from research.qualification_b48.manual import action_rows
    raw=(OUT/'official_browser_final/downloads/CF-CA-equities-01-05-2024-to-15-01-2026.csv').read_bytes()
    _,_,rows=action_rows(raw)
    if case=='origin':s['url']='https://example.com/'
    if case=='range':
        next(r for r in s['visible_controls'] if 'EQfromCA' in r['html'])['value']='01-05-2025'
    if case=='filter':next(r for r in s['visible_controls'] if 'EQcompanyWrap' in r['html'])['value']='ICICI'
    if case=='unobserved_count':s['body']='no count'
    with pytest.raises(ValueError):action_coverage(s,rows,'2024-05-01','2026-01-15')


def evidence():
    return {k:dict(supported=True,start='2024-01-01',end='2026-10-30',refs=['SYNTHETIC'],
                   reviewed_at='2026-10-31T00:00:00+00:00',isin='SYNTHETIC',convention='SCREENED_RAW_CLOSE_PRICE_RETURN')
            for k in ['identity','actions','basis','calendar']}


@pytest.mark.parametrize('case',['identity','actions','basis','calendar','expired','future','units','isin','refs','conflict'])
def test_missing_or_incompatible_interval_evidence(case):
    e=evidence();at=datetime(2026,10,31,7,tzinfo=timezone.utc)
    if case in e:e[case]['end']='2025-12-31'
    if case=='expired':e['actions']['expires_at']='2026-10-30T00:00:00+00:00'
    if case=='future':e['identity']['reviewed_at']='2026-11-01T00:00:00+00:00'
    if case=='units':e['basis']['convention']='DIVIDEND_TOTAL_RETURN'
    if case=='isin':e['identity']['isin']='OTHER'
    if case=='refs':e['calendar']['refs']=[]
    if case=='conflict':e['source_conflicts']=['PRICE_VOLUME_UNIT_CHANGE']
    assert interval_admission(e,'2024-05-02','2026-10-30',at,'SYNTHETIC')


@pytest.mark.parametrize('case',['future_inference','expired_window','before_close','cutoff'])
def test_saved_inference_timestamp_validity(case):
    r=read(RANK/'current_ridge_result.json');at=datetime(2026,10,31,10,tzinfo=timezone.utc)
    if case=='future_inference':r['evaluated_at']='2026-11-01T00:00:00+00:00'
    if case=='expired_window':at=datetime(2026,11,2,4,tzinfo=timezone.utc)
    if case=='before_close':r['evaluated_at']='2026-10-30T00:00:00+00:00'
    if case=='cutoff':r['cutoff']='2026-10-29'
    with pytest.raises(ValueError):check_signal(r,at)


def test_real_signal_is_reused_and_prior_target_unchanged():
    r=read(RANK/'current_ridge_result.json');p=read(OUT/'qualification_result.json')
    check_signal(r,datetime(2026,10,31,10,tzinfo=timezone.utc))
    assert p['rank_reused'] and p['new_Ridge_inference_calls']==0
    assert p['calibration']['current_rank_model_hash']==r['model_hash']


def test_known_hdfc_unit_conflict_is_preserved_not_scaled_away():
    c=read(OUT/'source_conflicts.json')
    assert len(c)==1 and c[0]['symbol']=='HDFCBANK'
    assert c[0]['official']['close']==1532.25 and c[0]['provider']['close']==766.1
    assert c[0]['volume_ratio']==2 and not c[0]['silent_correction']


def test_source_recovery_does_not_upgrade_return_counts():
    p=read(OUT/'qualification_result.json')
    assert set(p['covariance']['per_stock_valid_returns'].values())=={189,191}
    assert p['covariance']['all_cohort_common_dates']==168
    assert p['diagnostic_counts_NOT_QUALIFICATION']['all_cohort_common_dates']==537
    assert not p['covariance']['risk_eligible_symbols'] and p['S2_weights'] is None
    assert all(not r['missing_sessions'] and r['observed_closes']==621 for r in p['source_rows'])


def test_current_real_inputs_never_fit_estimate_optimize_or_order(monkeypatch):
    def forbidden(*args,**kwargs):raise AssertionError('UNQUALIFIED_CURRENT_COMPUTATION')
    for path in ['research.nse_direct_a35.numerics.estimate','research.nse_mvo_stability.optimizer.allocate',
                 'research.rama_rank.core.daily_mu','sklearn.covariance.LedoitWolf.fit','sklearn.linear_model.Ridge.fit']:
        monkeypatch.setattr(path,forbidden)
    p=read(OUT/'qualification_result.json');rank=read(RANK/'current_ridge_result.json')
    q=pd.read_csv(OUT/'QUALIFIED_RETURNS.csv',index_col=0,parse_dates=True)
    result=conditional_s2(p['calibration'],p['covariance'],rank,datetime(2026,10,31,10,tzinfo=timezone.utc),q)
    assert result['status']=='BLOCKED' and result['weights'] is None and result['optimizer_calls']==0
    assert p['virtual_orders']==p['broker_orders']==p['model_fits']==0
    assert p['calibration']['frozen_candidate_exists'] and not p['calibration']['application_requires_current_future_labels']


def synthetic_s2():
    f=frame(650);names=list(f.columns)
    rank=dict(status='SHADOW_READY',current_signal_computed=True,eligible_symbols=names,
              scores={s:i/15 for i,s in enumerate(names)},model_hash='SYNTHETIC',
              cutoff='2026-10-30',signal_session='2026-11-02',evaluated_at='2026-10-31T06:00:00+00:00')
    cal=dict(status='QUALIFIED',current_rank_model_hash='SYNTHETIC',units='daily_decimal_active_price_return',
             horizon_input=20,candidate=dict(units='daily_decimal_active_price_return',horizon=20,slope_20=.0005))
    return f,rank,cal


def test_conditional_s2_feasibility_synthetic_only_no_market_fit(monkeypatch):
    def fake_estimate(a,kind):
        assert a.shape==(650,15) and kind=='ledoit_wolf'
        return np.eye(15)*.0001,dict(synthetic=True)
    def no_fit(*args,**kwargs):raise AssertionError('NO_MODEL_OR_ESTIMATOR_FIT')
    monkeypatch.setattr('research.nse_direct_a35.numerics.estimate',fake_estimate)
    monkeypatch.setattr('sklearn.covariance.LedoitWolf.fit',no_fit)
    monkeypatch.setattr('sklearn.linear_model.Ridge.fit',no_fit)
    f,r,c=synthetic_s2();at=datetime(2026,10,31,10,tzinfo=timezone.utc)
    result=conditional_s2(c,risk_counts(f,list(f.columns)),r,at,f)
    assert result['status']=='SHADOW_READY' and abs(sum(result['weights'].values())-.9)<1e-7
    assert min(result['weights'].values())>=0 and max(result['weights'].values())<=.1000001
    assert abs(result['cash']-.1)<1e-7
    assert result==conditional_s2(c,risk_counts(f,list(f.columns)),r,at,f)


@pytest.mark.parametrize('case',['model','units','horizon','forged_counts'])
def test_calibration_and_count_incompatibility_blocks_before_estimation(case,monkeypatch):
    def no_estimate(*args,**kwargs):raise AssertionError('NO_ESTIMATION')
    monkeypatch.setattr('research.nse_direct_a35.numerics.estimate',no_estimate)
    f,r,c=synthetic_s2();cov=risk_counts(f,list(f.columns))
    if case=='model':c['current_rank_model_hash']='OTHER'
    if case=='units':c['units']='absolute_annual_return'
    if case=='horizon':c['horizon_input']=1
    if case=='forged_counts':f=f.tail(599)
    with pytest.raises(ValueError):conditional_s2(c,cov,r,datetime(2026,10,31,10,tzinfo=timezone.utc),f)
