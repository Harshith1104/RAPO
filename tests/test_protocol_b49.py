"""B49 monthly-design and isolated dry-recorder adversarial tests. No real trades."""
import copy
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import numpy as np
import pandas as pd
import pytest

from research.protocol_b49.registry import ROOT,OUT,OLD,SPEC,active_protocol,planning_calendar,read,population
from research.protocol_b49.qa import scenario,outcome_fixture
from research.protocol_b49.core import (
    validate_protocol,decision_window,ranks,target_weights,weight_turnover,
    frame_payload,make_candidate,mature,monthly_statistics,
)
from research.protocol_b49.recorder import DryRecorder
from research.prospective_b45.ledger import Ledger,sha,instant
from research.prospective_b45.operator import DB
from research.nse_data_recovery.controls import digest
from research.dividend_b47.checkpoint import compare,metadata


@pytest.fixture
def system(tmp_path): return scenario(tmp_path,33)


def commit(system):
    s,t,spec,cal,r,ev=system
    return s.candidate(spec,cal,r,ev,'2026-11-02')


def at_maturity(system,pred):
    s,t,spec,cal,r,ev=system
    obs=outcome_fixture(pred['payload'],ev['source_hashes'])
    t.value=instant(pred['payload']['outcome_sessions'][-1]+'T17:00:00+05:30')
    return obs


def test_original40_and_reference33_and_secondary16_exact():
    p=active_protocol(); pop=population()
    assert p['population']==pop and len(pop)==40
    assert len(read(OUT/'initial33_reference_snapshot.json')['rows'])==33
    assert p['robustness_cohort']==[r['symbol'] for r in read(OLD/'sixteen_stock_evidence_matrix.json')]
    assert len(p['robustness_cohort'])==16 and 'WIPRO' not in p['robustness_cohort']
    spec=read(SPEC)['payload']; assert len(spec['universe'])==36
    assert len(p['processing']['original_model_36_universe'])==36
    # Additional ORIGINAL members can enter only through prospective gates;
    # no claim that their old training histories/identities are now repaired.
    assert set(r['symbol'] for r in pop)-set(spec['universe'])=={'BAJFINANCE','DRREDDY','KOTAKBANK','NESTLEIND'}


@pytest.mark.parametrize('n',[15,31,33,36,40])
def test_dynamic_all_eligible_not_cap15_or33(tmp_path,n):
    sys=scenario(tmp_path,n);pred=commit(sys)['payload']
    assert pred['eligible_count']==n and len(pred['scores'])==n
    assert len(pred['top10_targets'])==11
    assert sum(pred['top10_targets'].values())==pytest.approx(1.)


@pytest.mark.parametrize('n',[0,1,14])
def test_under15_abstains_without_partial_candidate(tmp_path,n):
    s,t,spec,cal,r,ev=scenario(tmp_path,n)
    result=s.attempt(spec,cal,r,ev,'2026-11-02')
    assert result['kind']=='DRY_ABSTAIN' and 'TOO_FEW_ELIGIBLE' in result['payload']['reason']
    assert s.status()['candidates']==0 and s.status()['genuine_predictions']==0


def test_secondary16_subset_not_alternative_primary_reselection(system):
    p=commit(system)['payload']; fixed=active_protocol()['robustness_cohort']
    assert p['robustness_eligible']==[s for s in fixed if s in p['eligible']]
    assert len(p['scores'])==33 and len(p['robustness_eligible'])<=16


def test_calendar_includes_special_first_session_and_holidays():
    c=planning_calendar()
    assert decision_window(c,'2026-02-01')[1]['type']=='SPECIAL'
    assert decision_window(c,'2026-05-04')[0]['date']=='2026-04-30'
    cut,decision,slots=decision_window(c,'2026-11-02')
    assert cut['date']=='2026-10-30' and len(slots)==20 and slots[-1]['date']=='2026-11-30'
    dates=[r['date'] for r in slots]
    assert '2026-11-08' in dates and '2026-11-10' not in dates and '2026-11-24' not in dates
    assert next(r for r in slots if r['date']=='2026-11-08')['end'] is None


@pytest.mark.parametrize('signal',['2026-10-26','2026-11-03','2026-11-07'])
def test_not_daily_or_late_monthly_catchup(system,signal):
    s,t,spec,cal,r,ev=system
    with pytest.raises(ValueError): make_candidate(s.protocol,s.protocol_hash,spec,cal,r,ev,signal=signal,now=t())


def test_unverified_special_hours_block_candidate(system):
    s,t,spec,cal,r,ev=system
    c=planning_calendar()
    with pytest.raises(ValueError,match='HOURS_NOT_VERIFIED'):
        make_candidate(s.protocol,s.protocol_hash,spec,c,r,ev,signal='2026-11-02',now=t())


@pytest.mark.parametrize('fault',['late','early','before_registration','calendar_available_after'])
def test_no_backfill_and_real_availability_clock(system,fault):
    s,t,spec,cal,r,ev=system
    if fault=='late':t.value=instant('2026-11-02T09:15:00+05:30')
    if fault=='early':t.value=instant('2026-10-30T15:59:59+05:30')
    if fault=='before_registration':t.value=instant('2026-01-01T00:00:00Z')
    if fault=='calendar_available_after':cal['reviewed_at']='2026-11-01T23:00:00Z'
    with pytest.raises(ValueError): commit(system)


@pytest.mark.parametrize('fault',['protocol','model','features','code','recorder_on','missing_population'])
def test_protocol_and_model_hash_fail_closed(system,fault):
    s,t,spec,cal,r,ev=system
    if fault=='protocol':s.protocol['question']='UNREGISTERED_CHANGE'
    if fault=='model':spec['artifact']['coef'][0]+=1.
    if fault=='features':spec['feature_names']=spec['feature_names'][::-1]
    if fault=='code':s.protocol['processing']['code_hashes'][__file__]='0'*64
    if fault=='recorder_on':s.protocol['recorder']['state']='ON'
    if fault=='missing_population':s.protocol['population']=s.protocol['population'][:-1]
    with pytest.raises(ValueError): commit(system)
    assert s.status()['candidates']==0


@pytest.mark.parametrize('fault',['source_bytes','returns','review_rows','future_review','missing_anchor'])
def test_source_data_and_review_binding(system,fault):
    s,t,spec,cal,r,ev=system
    if fault=='source_bytes':next(iter(ev['source_hashes'].keys())) and ev['source_hashes'].update({next(iter(ev['source_hashes'])):'0'*64})
    if fault=='returns':r.iloc[20,0]+=.001
    if fault=='review_rows':ev['rows'][0]['instrument_key']='NSE_EQ|INCORRECT'
    if fault=='future_review':ev['reviewed_at']='2026-11-02T11:00:00Z'
    if fault=='missing_anchor':ev['anchor_closes']={}
    with pytest.raises(ValueError): commit(system)


def test_current_action_masks_cannot_be_removed_to_keep_count(system):
    s,t,spec,cal,r,ev=system
    r.iloc[-2:,:20]=np.nan;ev['returns_hash']=sha(frame_payload(r))
    with pytest.raises(ValueError,match='TOO_FEW_ELIGIBLE_STOCKS'): commit(system)


def test_missing126_history_and_chronology_do_not_relax_gates(system):
    s,t,spec,cal,r,ev=system
    r.iloc[:100]=np.nan;ev['returns_hash']=sha(frame_payload(r))
    with pytest.raises(ValueError,match='TOO_FEW_ELIGIBLE_STOCKS'):commit(system)


def test_comparator_no_fit_orientation_ties_and_original90_percent_rule(system):
    a=commit(system)['payload'];b=commit(system)['payload'];assert a==b
    assert a['momentum_order']==b['momentum_order']
    assert ranks({'Z':1.,'A':1.,'B':2.})==['B','A','Z']
    assert a['feature_names']==read(SPEC)['payload']['feature_names']
    assert all(v==.09 for s,v in a['top10_targets'].items() if s!='CASH')
    assert a['top10_targets']['CASH']==.1
    assert weight_turnover(None,a['top10_targets']) is None
    assert weight_turnover(a['top10_targets'],a['top10_targets'])==0


def test_retry_restart_and_concurrent_idempotency(system):
    s,t,spec,cal,r,ev=system
    with ThreadPoolExecutor(2) as pool:values=list(pool.map(lambda _:s.candidate(spec,cal,r,ev,'2026-11-02'),range(2)))
    assert values[0]['record_hash']==values[1]['record_hash']
    restart=DryRecorder(Ledger(s.ledger.path,test=True,now=t),s.protocol,s.protocol_hash)
    assert restart.status()['candidates']==1
    t.tick();assert restart.candidate(spec,cal,r,ev,'2026-11-02')['record_hash']==values[0]['record_hash']
    r.iloc[-1,0]+=.001;ev['returns_hash']=sha(frame_payload(r))
    with pytest.raises(ValueError,match='DIFFERENT_INPUTS'):restart.candidate(spec,cal,r,ev,'2026-11-02')


def test_expected_head_rollback_no_partial_commit(system):
    s,t,spec,cal,r,ev=system
    before=len(s.ledger.events())
    with pytest.raises(ValueError,match='SNAPSHOT_CHANGED'):
        s.ledger.append('DRY_CANDIDATE','failed-cas',{},expected_head='0'*64)
    assert len(s.ledger.events())==before


def test_append_only_ledger_chain_and_dry_namespace(system):
    s,t,spec,cal,r,ev=system;commit(system)
    with s.ledger.connect() as c:
        with pytest.raises(sqlite3.DatabaseError):c.execute('DELETE FROM events')
        with pytest.raises(sqlite3.DatabaseError):c.execute("UPDATE events SET kind='ALTERED'")
    assert Ledger.readonly(s.ledger.path).events()==s.ledger.events()
    with pytest.raises(ValueError):Ledger(s.ledger.path,test=False)
    before=digest(DB)
    with pytest.raises(PermissionError):DryRecorder(Ledger.readonly(DB),s.protocol,s.protocol_hash)
    assert digest(DB)==before


def test_maturity_is_twentieth_session_from_cutoff_and_early_rejected(system):
    s,t,*_=system;p=commit(system);obs=outcome_fixture(p['payload'],system[-1]['source_hashes'])
    with pytest.raises(ValueError,match='NOT_MATURE'):s.outcome(p['record_hash'],system[3],obs)
    assert len(p['payload']['outcome_sessions'])==20
    obs=at_maturity(system,p);result=s.outcome(p['record_hash'],system[3],obs)['payload']
    assert result['status']=='MATURED' and result['metrics']['n']==33
    for name,o in obs.items(): assert result['returns'][name]==pytest.approx(o['bars'][-1]['close']/o['bars'][0]['close']-1)
    assert result['genuine'] is False


def test_special_session_cannot_be_dropped_or_horizon_extended(system):
    p=commit(system);obs=at_maturity(system,p);s,t,spec,cal,r,ev=system
    cal['sessions']=[row for row in cal['sessions'] if row['date']!='2026-11-08']
    with pytest.raises(ValueError,match='CALENDAR_CHANGED'):s.outcome(p['record_hash'],cal,obs)


@pytest.mark.parametrize('fault',['action','missing','identity','input_revision','anchor_revision','late_evidence'])
def test_censoring_negative_or_missing_not_favorable_resampling(system,fault):
    p=commit(system);obs=at_maturity(system,p);s,t,spec,cal,r,ev=system;name=p['payload']['eligible'][0]
    if fault=='action':obs[name]['bars'][3]['admitted']=False
    if fault=='missing':obs[name]['bars'].pop()
    if fault=='identity':obs[name]['identity_supported']=False
    if fault=='input_revision':obs[name]['input_revision']=True
    if fault=='anchor_revision':obs[name]['bars'][0]['close']=99.
    if fault=='late_evidence':
        t.value=instant('2026-12-08T17:00:00+05:30');obs[name]['bars'][-1]['observed_at']='2026-12-08T16:00:00+05:30'
    result=s.outcome(p['record_hash'],cal,obs)['payload']
    if fault in ['missing','identity']:
        assert name in result['pending'] and result['metrics'] is None
        t.value=instant('2026-12-08T17:00:00+05:30')
        result=s.outcome(p['record_hash'],cal,obs)['payload']
    assert name in result['censored'] and name not in result['returns']
    assert result['metrics']['n']==32


def test_partial_matched_outcomes_same_both_models_no_top10_reselection(system):
    p=commit(system);obs=at_maturity(system,p);s,t,spec,cal,r,ev=system
    obs[p['payload']['ridge_order'][0]]['bars'][2]['admitted']=False
    a=s.outcome(p['record_hash'],cal,obs)
    assert a['payload']['metrics']['n']==32 and a['payload']['top10_return_NON_EXECUTABLE'] is None
    assert s.outcome(p['record_hash'],cal,obs)['record_hash']==a['record_hash']
    for name in p['payload']['eligible'][:20]:obs[name]['bars'][2]['admitted']=False
    assert s.outcome(p['record_hash'],cal,obs)['payload']['metrics'] is None


def test_source_revision_appends_never_edits_or_promotes_censored(system):
    p=commit(system);obs=at_maturity(system,p);s,t,spec,cal,r,ev=system
    original=s.outcome(p['record_hash'],cal,obs);name=p['payload']['eligible'][0]
    obs[name]['bars'][3]['admitted']=False;t.tick();rev=s.outcome(p['record_hash'],cal,obs)
    assert rev['record_hash']!=original['record_hash']
    assert original in s.ledger.events()
    obs[name]['bars'][3]['admitted']=True;t.tick()
    final=s.outcome(p['record_hash'],cal,obs)['payload']
    assert final['status']=='REVISION_SENSITIVITY_ONLY' and final['metrics'] is None
    assert name in final['primary_censoring_preserved']


def test_impossible_outcome_availability_and_source_changed(system):
    p=commit(system);obs=at_maturity(system,p);s,t,spec,cal,r,ev=system;name=p['payload']['eligible'][0]
    obs[name]['bars'][-1]['observed_at']='2027-01-01T00:00:00Z'
    with pytest.raises(ValueError,match='AVAILABILITY'):s.outcome(p['record_hash'],cal,obs)
    obs=outcome_fixture(p['payload'],ev['source_hashes']);obs[name]['source_hashes']={next(iter(ev['source_hashes'])):'0'*64}
    with pytest.raises(ValueError,match='SOURCE_CHANGED'):s.outcome(p['record_hash'],cal,obs)


def test_monthly_not_daily_statistics_no_early_significance():
    s={str(m):.1*np.sin(i/3) for i,m in enumerate(pd.period_range('2030-01',periods=125,freq='M'))}
    assert monthly_statistics(s)['formal_inference'] is None
    s['2040-06']=.01
    r=monthly_statistics(s); assert r['matched_months']==126
    assert r['formal_inference']['hac_lags_months']==2 and r['formal_inference']['block_months']==3
    assert monthly_statistics(s)==monthly_statistics(s)
    s.pop('2031-01'); s['2040-07']=.02
    assert monthly_statistics(s)['calendar_slots']>monthly_statistics(s)['matched_months']


def test_real_reference_reconstruction_is_not_new_genuine_commitment():
    r=read(OUT/'real_reference_reconstruction_v2.json')
    assert r['two_equal'] and r['saved_preview_equal'] and r['score_count']==33
    assert not r['new_forward_prediction'] and not r['monthly_candidate']
    assert not r['genuine_ledger_writes']


def test_preservation_and_genuine_recorder_off():
    b=read(OUT/'before.json')
    assert not compare(b['files'])['mismatches'] and not compare(b['runtime'])['mismatches']
    assert metadata()==b['env_metadata']
    events=Ledger.readonly(DB).events()
    assert events[-1]['record_hash']==b['ledger_head'] and len(events)==b['ledger_events']
    assert not any(e['kind'] in ['PREDICTION','SCORE'] for e in events)
    assert [e for e in events if e['kind']=='MODE'][-1]['payload']['mode']=='OFF'
    p=active_protocol();assert p['recorder']['state']=='OFF' and not p['recorder']['genuine_write_api']
    assert not p['recorder']['activation_approved']
