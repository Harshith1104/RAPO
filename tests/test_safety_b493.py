"""B493: local synthetic files, isolated ledgers, no real operation or accounts."""
import copy
import json
import sqlite3
from datetime import timedelta
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import pandas as pd
import pytest
from research.safety_b493 import binding
from research.safety_b493.binding import candidate,validate,ROOT,OUT
from research.safety_b493.adapter import SafetyRecorder
from research.safety_b493.calendar import window
from research.safety_b493.lifecycle import accounting,slot_number,terminal_payload,terminal_event
from research.safety_b493.evaluation import evaluate
from research.safety_b493.semantics import dependencies,compare_dependencies
from research.monthly_b491.fixtures import fixture,reference
from research.monthly_b491.ingress import load_snapshot
from research.prospective_b45.ledger import Ledger,instant,sha
from research.nse_data_recovery.controls import json_new,digest


def rewrite(path,value):Path(path).write_text(json.dumps(value,allow_nan=False))


@pytest.fixture(scope='session')
def design():
    f=OUT/'candidate_protocol_revision5.json'
    p=binding.read(f) if f.exists() else candidate()
    validate(p,sha(p));return p


def operator(folder,p,clock):
    folder.mkdir();protocol=folder/'protocol.json';json_new(protocol,p);ledger=folder/'SYNTHETIC_ISOLATED.sqlite3'
    refs=[]
    for i,kind in enumerate(['B491_DESIGN_APPROVAL','B491_PASSIVE_ACTIVATION']):
        f=folder/(kind+'.SYNTHETIC.json')
        json_new(f,dict(kind=kind,approved=True,namespace='SYNTHETIC_QA',protocol_hash=sha(p),model_hash=p['model']['artifact_hash'],
            processing_hash=sha(p['processing']),ledger=str(ledger),operator_instruction_ref='SYNTHETIC_TEST_ONLY_NOT_USER_APPROVAL',
            approved_at=(instant(p['registered_at'])+timedelta(seconds=i+1)).isoformat(),expires_at='2060-01-01T00:00:00Z',
            first_signal='2026-11-02',mode='PASSIVE_ONLY',trading=False));refs.append(reference(f))
    config=folder/'config.json';json_new(config,dict(schema_version='B491_OPERATOR_CONFIG_V1',mode='PASSIVE',paused=False,
        namespace='SYNTHETIC_QA',protocol_file=str(protocol),protocol_sha256=digest(protocol),protocol_hash=sha(p),
        processing_hash=sha(p['processing']),ledger=str(ledger),design_approval=refs[0],passive_approval=refs[1],
        first_signal='2026-11-02',review_ack=None))
    return SafetyRecorder(config,qa=True,now=clock)


@pytest.fixture
def system(tmp_path,design):
    p,c,t,b=fixture(tmp_path/'input',p=design);a=operator(tmp_path/'op',p,t)
    return a,p,c,t,b,tmp_path


def record(sys):
    a,p,c,t,b,_=sys;return a.record(c,b,'2026-11-02')


def outcome_bundle(sys):
    a,p,c,t,b,path=sys
    _,cal,_,out=fixture(path/'outcome',stage='outcome',p=p,calendar=c,clock=t)
    c['reviewed_at']=cal['reviewed_at'];t.value=instant('2026-11-30T18:00:00+05:30');return out


def edit_review(bundle,fn):
    m=binding.read(bundle);f=Path(m['review']['file']);r=binding.read(f);fn(r);rewrite(f,r);m['review']=reference(f);rewrite(bundle,m)


def raw_hashes(bundle):
    return {r['symbol']:binding.read(r['receipts'][0]['file'])['payload_sha256'] for r in binding.read(bundle)['series']}


def test_positive_dynamic_record_mature_and_replay(system):
    a,p,c,t,b,_=system;e=record(system)
    assert e['payload']['eligible_count']==33 and e['payload']['censoring_deadline']=='2026-12-07'
    assert a.record(c,b,'2026-11-02')['record_hash']==e['record_hash']
    out=outcome_bundle(system);o=a.outcome(e['record_hash'],c,out)
    assert o['payload']['metrics']['n']==33 and not o['payload']['rejection_reasons']
    assert a.outcome(e['record_hash'],c,out)['record_hash']==o['record_hash']
    assert a.evaluate(c)['matched_months']==1
    assert set(e['payload']['top10_targets'].values())=={.09,.10}


@pytest.mark.parametrize('fault',['provenance','cutoff','identity_ref','basis_ref','action_ref','identity_support','basis_support','action_support','wrong_key','combo'])
def test_F01_all_rejections_propagate_without_accepted_labels(system,fault):
    a,p,c,t,b,_=system;e=record(system);out=outcome_bundle(system)
    def alter(r):
        for row in r['rows']:
            if fault in ['provenance','combo']:row['origin_verified']=False
            if fault in ['cutoff','combo']:row['cutoff']='2026-11-27'
            for label,k in [('identity','identity'),('basis','basis'),('action','actions')]:
                if fault in [label+'_ref','combo']:row[k]['source_refs']=['UNBOUND_OFFICIAL_LOOKING_REFERENCE']
                if fault==label+'_support':row[k]['supported']=False
            if fault=='wrong_key':row['instrument_key']='NSE_EQ|INE000000000'
    edit_review(out,alter);result=a.outcome(e['record_hash'],c,out)
    assert result.get('metrics') is None
    if 'payload' in result:
        assert not result['payload']['returns'] and result['payload']['metrics'] is None
        assert result['payload']['rejection_reasons']
    else:assert result['status']=='ASSESSMENT_REJECTED'
    assert a.evaluate(c)['mean_delta_ic'] is None
    for row in a._own():
        if row['kind']=='B491_OUTCOME':assert not row['payload']['returns']


def test_F01_one_rejected_stock_pending_then_censored_with_reasons(system):
    a,p,c,t,b,_=system;e=record(system);out=outcome_bundle(system);name=e['payload']['eligible'][0]
    edit_review(out,lambda r:r['rows'][0]['basis'].update(source_refs=['UNBOUND']))
    first=a.outcome(e['record_hash'],c,out)['payload']
    assert name in first['pending'] and name not in first['returns'] and first['metrics'] is None
    t.value=instant('2026-12-08T18:00:00+05:30');final=a.outcome(e['record_hash'],c,out)['payload']
    assert name in final['censored'] and name not in final['returns']
    assert final['metrics']['n']==32 and final['rejection_reasons'][name]


def test_F01_global_missing_source_has_durable_rejection(system):
    a,p,c,t,b,_=system;e=record(system);out=outcome_bundle(system);out.unlink()
    result=a.outcome(e['record_hash'],c,out);assert result['status']=='ASSESSMENT_REJECTED'
    assert any(e['kind']=='B493_ASSESSMENT_REJECTED' for e in a._own())
    assert not any(e['kind']=='B491_OUTCOME' for e in a._own())


@pytest.mark.parametrize('fault',['dividend','buyback','identity','basis','unit','scoped_revision','combo'])
def test_F02_identical_prices_with_corrected_historical_semantics_invalidate(system,fault):
    a,p,c,t,b,_=system;e=record(system);out=outcome_bundle(system);original=raw_hashes(out)
    def alter(r):
        row=r['rows'][0]
        if fault in ['dividend','buyback','combo']:row['actions']['events'].append(dict(event_type='BuyBack' if fault=='buyback' else 'Dividend',ex_date='2026-09-01'))
        if fault in ['identity','combo']:row['identity']['start']='2026-09-01'
        if fault in ['basis','combo']:row['basis']['supported']=False
        if fault=='unit':row['basis']['unit']='CORRECTED_DIFFERENT_UNIT'
        if fault=='scoped_revision':row['basis']['intervals']=[dict(start='2026-01-01',end='2026-11-30',supported=True,evidence_revision='MATERIAL_CORRECTION_V2')]
    edit_review(out,alter);assert raw_hashes(out)==original
    assert a.outcome(e['record_hash'],c,out)['status']=='ASSESSMENT_REJECTED'
    invalid=next(r for r in a._own() if r['kind']=='B493_INVALIDATION')
    assert invalid['payload']['assessment']['changed'] and a.evaluate(c)['mean_delta_ic'] is None
    assert not any(r['kind']=='B491_OUTCOME' for r in a._own())


@pytest.mark.parametrize('case',['unrelated_security','future_effective','coverage_extension','unrelated_interval'])
def test_F02_scoped_noncorrections_do_not_invalidate_inputs(system,case):
    a,p,c,t,b,_=system;e=record(system);out=outcome_bundle(system)
    def alter(r):
        row=r['rows'][0]
        if case=='unrelated_security':r['rows'][39]['actions']['events'].append(dict(event_type='Dividend',ex_date='2026-09-01'))
        if case=='future_effective':row['actions']['events'].append(dict(event_type='Dividend',ex_date='2026-12-15'))
        if case=='coverage_extension':row['basis']['end']='2026-12-31'
        if case=='unrelated_interval':row['basis']['intervals']=[dict(start='2026-01-01',end='2026-10-30',supported=True),dict(start='2026-11-01',end='2026-11-30',supported=True,evidence_revision='OUTCOME_ONLY')]
    edit_review(out,alter);snap=load_snapshot(out,p,c,now=t(),namespace='SYNTHETIC_QA')
    assert not compare_dependencies(e['payload']['consumed_dependencies'],dependencies(snap,e['payload']))['changed']


def test_F02_matured_evaluation_invalidated_by_new_review_without_overwrite(system):
    a,p,c,t,b,_=system;e=record(system);out=outcome_bundle(system);o=a.outcome(e['record_hash'],c,out)
    assert a.evaluate(c)['matched_months']==1
    m=binding.read(out);old=Path(m['review']['file']);r=binding.read(old)
    r['rows'][0]['actions']['events'].append(dict(event_type='Dividend',ex_date='2026-09-01'))
    new=old.with_name('corrected_review.json');json_new(new,r);m['review']=reference(new)
    correction=out.with_name('correction_snapshot.json');json_new(correction,m);a.review_inputs(c,correction)
    assert a.evaluate(c)['matched_months']==0
    assert next(x for x in a._own() if x['record_hash']==o['record_hash'])==o


@pytest.mark.parametrize('fault',['december','truncate','month_unreviewed','special_removed','holiday_added'])
def test_F03_missing_or_changed_authority_blocks_horizon(system,fault):
    a,p,c,t,b,_=system;cal=copy.deepcopy(c);signal='2026-11-02'
    if fault=='december':signal='2026-12-01';t.value=instant('2026-11-30T18:00:00+05:30');cal['reviewed_at']='2026-11-30T17:00:00+05:30'
    if fault=='truncate':cal['sessions']=[r for r in cal['sessions'] if r['date']<='2026-11-30']
    if fault=='month_unreviewed':cal['complete_months'].remove('2026-12')
    if fault=='special_removed':cal['sessions']=[r for r in cal['sessions'] if r['date']!='2026-11-08']
    if fault=='holiday_added':
        row=copy.deepcopy(next(r for r in cal['sessions'] if r['date']=='2026-11-09'));row['date']='2026-11-10';cal['sessions'].append(row)
    result=a.preflight(cal,b,signal);assert result['status']=='ABSTAIN'
    if fault=='december':assert result['reason']=='CENSORING_DEADLINE_CALENDAR_COVERAGE_MISSING'


def test_F03_supported_deadline_and_loss_at_maturity(system):
    a,p,c,t,b,_=system
    _,_,h,end=window(c,'2026-11-02',now=t());assert h[-1]['date']=='2026-11-30' and end['date']=='2026-12-07'
    e=record(system);out=outcome_bundle(system);c['sessions']=[r for r in c['sessions'] if r['date']<='2026-11-30']
    with pytest.raises(ValueError):a.outcome(e['record_hash'],c,out)
    assert not any(r['kind']=='B491_OUTCOME' for r in a._own())


def test_F04_abstain_durable_dedup_restart_and_no_fake_signal(tmp_path,design):
    p,c,t,b=fixture(tmp_path/'input',14,p=design);a=operator(tmp_path/'op',p,t)
    first=a.record(c,b,'2026-11-02');second=a.record(c,b,'2026-11-02')
    restart=SafetyRecorder(a.path,qa=True,now=t);third=restart.record(c,b,'2026-11-02')
    assert first['operational_receipt_hash']==second['operational_receipt_hash']==third['operational_receipt_hash']
    receipts=[r for r in a._own() if r['kind']=='B493_ABSTENTION'];assert len(receipts)==1
    q=receipts[0]['payload'];assert q['cutoff']=='2026-10-30' and q['decision_slot']=='2026-11'
    assert q['dependency_fingerprint'] and not any(r['kind']=='B491_PREDICTION' for r in a._own())
    assert a.evaluate(c)['slot_accounting']['attempted_slots']==1


def test_F04_three_month_receipts_trigger_review_not_retuning(system):
    a,p,c,t,b,_=system
    for signal,stamp in [('2026-11-02','2026-11-03'),('2026-12-01','2026-12-02'),('2027-01-01','2027-01-02')]:
        t.value=instant(stamp+'T12:00:00+05:30');a._abstain(signal,'SYNTHETIC_OPERATIONAL_FAILURE',c,b)
    result=a.evaluate(c);assert result['slot_accounting']['review_required']
    assert next(r for r in reversed(a._own()) if r['kind']=='B493_ABSTENTION')['payload']['requires_operational_review']
    restart=SafetyRecorder(a.path,qa=True,now=t);assert restart._review_required(restart._own(),c)
    assert not any(r['kind'] in ['B491_PREDICTION','B491_OUTCOME'] for r in a._own())


@pytest.mark.parametrize('month,expected,closed',[('2044-09-01',179,False),('2044-10-01',180,False),('2044-11-01',180,True)])
def test_F05_empty_experiment_cap_independent_of_predictions(month,expected,closed,design):
    r=evaluate([],design,sha(design),now=month+'T00:00:00+05:30',namespace='SYNTHETIC_QA',first_signal='2029-11-01')
    assert r['scheduled_month_slots']==expected and r['slot_accounting']['collection_cap_closed']==closed
    assert r['mean_delta_ic'] is None


@pytest.mark.parametrize('delta,allowed',[(0,True),(178,True),(179,True),(180,False),(181,False),(-1,False)])
def test_F05_inclusive_month180_boundary(delta,allowed):
    first='2030-01-01';signal=str((pd.Period(first,freq='M')+delta).start_time.date())
    assert (1<=slot_number(first,signal)<=180)==allowed


def test_F05_attempts_missed_abstained_and_eligible_are_distinct():
    events=[dict(kind='B493_ABSTENTION',payload=dict(signal_session='2030-01-02')),
        dict(kind='B493_ABSTENTION',payload=dict(signal_session='2030-01-02')),
        dict(kind='B491_PREDICTION',payload=dict(signal_session='2030-03-01'))]
    q=accounting(events,'2030-01-01',now='2030-05-01T00:00:00+05:30')
    assert (q['scheduled_slots'],q['attempted_slots'],q['abstained_slots'],q['missed_slots'],q['eligible_decisions'])==(5,2,1,2,1)


def terminal_series(pred,outcome,ph,count=126):
    events=[]
    for i,m in enumerate(pd.period_range('2030-01',periods=count,freq='M')):
        pe=copy.deepcopy(pred);pe['record_hash']='SYNTHETIC_PRED_'+str(i);q=pe['payload'];q['protocol_hash']=ph
        q['signal_session']=str(m.start_time.date());q['approved_first_signal']='2030-01-01'
        q['outcome_sessions']=[str(d.date()) for d in pd.bdate_range(m.start_time,periods=20)]
        oe=copy.deepcopy(outcome);oe['record_hash']='SYNTHETIC_OUT_'+str(i);o=oe['payload']
        o.update(protocol_hash=ph,prediction_hash=pe['record_hash'],outcome_endpoint=q['outcome_sessions'][-1],
            metrics=dict(ridge=.03+.05*np.sin(i*.27),momentum=.01*np.cos(i*.13),delta_ic=.03+.05*np.sin(i*.27)-.01*np.cos(i*.13),n=33))
        events += [pe,oe]
    return events


def test_F06_terminal_sample_immutable_despite_later_correction_or_source_loss(system):
    a,p,c,t,b,_=system;pred=record(system);out=outcome_bundle(system);o=a.outcome(pred['record_hash'],c,out)
    events=terminal_series(pred,o,sha(p));data=terminal_payload(events,'2030-01-01',now='2040-06-01T00:00:00Z')
    data['snapshot_hash']=sha(data);terminal=dict(kind='B493_TERMINAL',record_hash='SYNTHETIC_FROZEN',payload=data)
    events.append(terminal);frozen=copy.deepcopy(data)
    events.append(dict(kind='B493_INVALIDATION',record_hash='SYNTHETIC_CORRECTION',payload=dict(protocol_hash=sha(p),prediction_hash='SYNTHETIC_PRED_0')))
    result=evaluate(events,p,sha(p),now='2040-06-01T00:00:00Z',namespace='SYNTHETIC_QA',first_signal='2030-01-01')
    assert result['collection_stopped'] and result['frozen_primary']==frozen
    assert result['formal_inference'] is None and 'REVISIONED' in result['status']
    b.unlink();again=evaluate(events,p,sha(p),now='2040-06-01T00:00:00Z',namespace='SYNTHETIC_QA',first_signal='2030-01-01')
    assert again['frozen_primary']==frozen


def test_F06_historical_threshold_latches_after_crash_before_marker(system):
    a,p,c,t,b,_=system;pred=record(system);out=outcome_bundle(system);o=a.outcome(pred['record_hash'],c,out)
    events=terminal_series(pred,o,sha(p));original=terminal_payload(events,'2030-01-01',now='2040-06-01T00:00:00Z')
    events.append(dict(kind='B493_INVALIDATION',record_hash='SYNTHETIC_LATE',payload=dict(protocol_hash=sha(p),prediction_hash='SYNTHETIC_PRED_0')))
    assert terminal_payload(events,'2030-01-01',now='2040-06-01T00:00:00Z')==original


def test_F06_atomic_terminal_rollback_and_retry(system,monkeypatch):
    import research.safety_b493.adapter as mod
    a,p,c,t,b,_=system
    def fake(events,first,**kwargs):
        if any(e['kind']=='B493_CHECKPOINT' for e in events):
            return dict(protocol_hash=sha(p),statistics=dict(formal_inference=None,decision='SYNTHETIC_TX_ONLY'),membership=[],collection_stopped=True)
    monkeypatch.setattr(mod,'terminal_payload',fake)
    l=Ledger(a.config['ledger'],test=True,now=t)
    with l.connect() as db:db.execute("CREATE TRIGGER fail_terminal BEFORE INSERT ON events WHEN NEW.kind='B493_TERMINAL' BEGIN SELECT RAISE(ABORT,'SYNTHETIC_TERMINAL_CRASH'); END")
    with pytest.raises(sqlite3.DatabaseError):a.checkpoint(c)
    assert not a._own()
    with l.connect() as db:db.execute('DROP TRIGGER fail_terminal')
    a.checkpoint(c);assert len([e for e in a._own() if e['kind']=='B493_TERMINAL'])==1
    a.checkpoint(c);assert len([e for e in a._own() if e['kind']=='B493_TERMINAL'])==1
    assert record(system)['reason']=='TERMINAL_PRIMARY_FROZEN'


def test_F06_cap_without_predictions_freezes_durably(system):
    a,p,c,t,b,_=system;t.value=instant('2042-01-01T00:00:00Z');a.checkpoint()
    f=terminal_event(a._own());assert f and f['payload']['statistics']['matched_months']==0
    assert a.evaluate()['collection_stopped']


@pytest.mark.parametrize('path',['research/prospective_b45/data.py','research/protocol_b49/registry.py','research/nse_data_recovery/controls.py','research/safety_b493/adapter.py','outputs/b4_6/v2/official/CMTR71775.json'])
def test_F07_runtime_dependencies_reject_tamper(design,monkeypatch,path):
    assert path in design['processing']['data_hashes' if path.endswith('.json') else 'code_hashes']
    original=binding.digest
    monkeypatch.setattr(binding,'digest',lambda p:'0'*64 if str(p)==str(ROOT/path) else original(p))
    with pytest.raises(ValueError):validate(design,sha(design))


def test_F07_no_hash_gaps_cycles_or_runtime_evidence_in_code_closure(design):
    pins=design['processing']['code_hashes'];assert set(pins)==set(binding.closure())
    assert not any('/outputs/' in p or '.env' in p or '__pycache__' in p for p in pins)
    assert 'research/safety_b493/binding.py' in pins;validate(design,sha(design))


def test_default_off_wrong_binding_and_runtime_namespace_refuse(system):
    a,p,c,t,b,_=system;cfg=binding.read(a.path);cfg['mode']='OFF';cfg['paused']=True;rewrite(a.path,cfg)
    with pytest.raises(PermissionError):record(system)
    assert not a._events()
    cfg['namespace']='REAL_OBSERVATION';cfg['ledger']=p['recorder']['genuine_destination'];cfg['first_signal']=None;cfg['design_approval']=cfg['passive_approval']=None;rewrite(a.path,cfg)
    real=SafetyRecorder(a.path)
    with pytest.raises(PermissionError):real._approved()  # guard only; never invoke a real operation
    with pytest.raises(PermissionError):SafetyRecorder(a.path,qa=True,now=t)


def test_atomic_crash_duplicate_and_concurrent_restart_receipts(system,monkeypatch):
    a,p,c,t,b,_=system;old=a._write
    def after(*args,**kwargs):
        old(*args,**kwargs);raise OSError('SYNTHETIC_COMMITTED_ACK_LOST')
    monkeypatch.setattr(a,'_write',after)
    with pytest.raises(OSError):record(system)
    monkeypatch.setattr(a,'_write',old);restart=SafetyRecorder(a.path,qa=True,now=t)
    with ThreadPoolExecutor(2) as pool:results=list(pool.map(lambda _:restart.record(c,b,'2026-11-02'),range(2)))
    assert results[0]['record_hash']==results[1]['record_hash']
    assert len([e for e in restart._own() if e['kind']=='B491_PREDICTION'])==1


def test_conflicting_historical_subinterval_support_cannot_enter_prediction(system):
    a,p,c,t,b,_=system
    edit_review(b,lambda r:r['rows'][0]['identity'].update(intervals=[dict(start='2026-01-01',end='2026-10-30',supported=False)]))
    result=record(system);assert result['status']=='ABSTAIN' and 'SCOPE_SUPPORT' in result['reason']
    assert not any(e['kind']=='B491_PREDICTION' for e in a._own())


def test_review_ack_must_follow_actual_abstention_receipts(system):
    a,p,c,t,b,root=system
    for signal,stamp in [('2026-11-02','2026-11-03'),('2026-12-01','2026-12-02'),('2027-01-01','2027-01-02')]:
        t.value=instant(stamp+'T12:00:00+05:30');a._abstain(signal,'SYNTHETIC_REVIEW_CASE',c,b)
    ack=root/'SYNTHETIC_review_ack.json';value=dict(kind='B493_OPERATIONAL_REVIEW_NO_RETUNING',protocol_hash=sha(p),
        processing_hash=sha(p['processing']),namespace='SYNTHETIC_QA',through_month='2027-01',no_retuning=True,
        operator_instruction_ref='SYNTHETIC_NOT_OPERATOR_APPROVAL',reviewed_at='2026-10-31T10:00:00Z')
    json_new(ack,value);cfg=binding.read(a.path);cfg['review_ack']=reference(ack);rewrite(a.path,cfg);a._settings()
    assert a._review_required(a._own(),c)
    t.value=instant('2027-01-03T12:00:00+05:30');value['reviewed_at']='2027-01-03T11:00:00+05:30';rewrite(ack,value)
    cfg['review_ack']=reference(ack);rewrite(a.path,cfg);a._settings();assert not a._review_required(a._own(),c)


def test_F06_no_formal_primary_until_terminal_marker_is_durable(system):
    a,p,c,t,b,_=system;pred=record(system);out=outcome_bundle(system);o=a.outcome(pred['record_hash'],c,out)
    events=terminal_series(pred,o,sha(p))
    result=evaluate(events,p,sha(p),now='2040-06-01T00:00:00Z',namespace='SYNTHETIC_QA',first_signal='2030-01-01')
    assert result['status']=='TERMINAL_LATCH_REQUIRED' and result['formal_inference'] is None and result['collection_stopped']


def test_F04_abstention_crash_rolls_back_and_retry_is_durable(tmp_path,design):
    p,c,t,b=fixture(tmp_path/'input',14,p=design);a=operator(tmp_path/'op',p,t);l=Ledger(a.config['ledger'],test=True,now=t)
    with l.connect() as db:db.execute("CREATE TRIGGER stop_abstention BEFORE INSERT ON events WHEN NEW.kind='B493_ABSTENTION' BEGIN SELECT RAISE(ABORT,'SYNTHETIC_ABORT'); END")
    with pytest.raises(sqlite3.DatabaseError):a.record(c,b,'2026-11-02')
    assert not a._own()
    with l.connect() as db:db.execute('DROP TRIGGER stop_abstention')
    result=a.record(c,b,'2026-11-02');assert result['operational_receipt_hash']
    assert len([e for e in a._own() if e['kind']=='B493_ABSTENTION'])==1
