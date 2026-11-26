"""Fresh B494 adversaries; no implementation fixes, all writers fused to tmp.

Unmarked failures are audit counterexamples, NOT expected failures to suppress.
The synthetic generator and test scenarios are independent of B493 test helpers.
"""
import copy
import hashlib
import json
import os
import shutil
import sqlite3
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from research.safety_b493 import binding
from research.safety_b493.adapter import SafetyRecorder
from research.safety_b493.calendar import window,for_candidate
from research.safety_b493.lifecycle import accounting,terminal_event
from research.prospective_b45.ledger import Ledger,instant,sha

ROOT=Path(__file__).resolve().parents[1]


def read(f):return json.loads(Path(f).read_text())
def put(f,d):
    Path(f).parent.mkdir(parents=True,exist_ok=True)
    with Path(f).open('x') as s:json.dump(d,s,allow_nan=False)
def h(f):return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def ref(f):return dict(file=str(Path(f).resolve()),sha256=h(f))
def witness(request,**value):request.node.user_properties.append(('audit_witness',json.dumps(value)))


@pytest.fixture(autouse=True)
def scratch_writer_fuse(tmp_path,monkeypatch):
    original=Ledger.connect
    def guarded(ledger):
        if not ledger.path.resolve().is_relative_to(tmp_path.resolve()):raise AssertionError('AUDIT_FUSE_FORBIDS_NON_SCRATCH_LEDGER')
        return original(ledger)
    monkeypatch.setattr(Ledger,'connect',guarded)


@pytest.fixture(scope='session')
def protocol():return read(ROOT/'outputs/b4_9_3/v1/candidate_protocol_revision5.json')


def source(folder,p,calendar,cutoff):
    folder.mkdir();dates=[r['date'] for r in calendar['sessions'] if r['date']<=cutoff]
    origin=folder/'SYNTHETIC_NOT_MARKET_DATA.json';put(origin,dict(namespace='SYNTHETIC_QA',authentic_NSE=False))
    series=[];rows=[]
    for j,stock in enumerate(p['population']):
        values=[]
        for i,d in enumerate(dates):
            close=100+j*3+.03*i+.9*np.sin(i/13+j*.8)
            values.append([d+'T00:00:00+05:30',close,close*1.01,close*.99,close,10000+j,0])
        payload=folder/(stock['symbol']+'.SYNTHETIC.json');put(payload,dict(status='success',data=dict(candles=values)))
        refs=[]
        for n,stamp in enumerate(['16:47:00','16:47:05']):
            receipt=folder/(stock['symbol']+f'.observation{n}.json')
            put(receipt,dict(namespace='SYNTHETIC_QA',http_status=200,instrument_key=stock['instrument_key'],
                source_url='https://audit-fixture.invalid/NOT_REAL',payload_file=str(payload),payload_sha256=h(payload),retrieved_at=cutoff+'T'+stamp+'+05:30'))
            refs.append(ref(receipt))
        series.append(dict(symbol=stock['symbol'],cutoff=cutoff,receipts=refs))
        support=dict(supported=True,start=dates[0],end=cutoff,source_refs=[str(origin)])
        rows.append(dict(symbol=stock['symbol'],instrument_key=stock['instrument_key'],cutoff=cutoff,origin_verified=True,
            identity=copy.deepcopy(support),basis=copy.deepcopy(support),actions=copy.deepcopy(support)|dict(events=[]),
            closing_class='UNKNOWN',final_daily_close_supported=True,blockers=[]))
    review=folder/'review.json';put(review,dict(schema_version='B491_SCOPED_REVIEW_V1',namespace='SYNTHETIC_QA',
        reviewed_at=cutoff+'T16:48:00+05:30',source_refs=[ref(origin)],rows=rows))
    snapshot=folder/'snapshot.json';put(snapshot,dict(schema_version='B491_SOURCE_SNAPSHOT_V1',namespace='SYNTHETIC_QA',
        cutoff=cutoff,review=ref(review),series=series))
    return snapshot


@pytest.fixture
def lab(tmp_path,protocol):
    cal=read(ROOT/'outputs/b4_9_1/v1/exchange_calendar_revision4.json');cal['reviewed_at']='2026-10-30T16:49:00+05:30'
    now=SimpleNamespace(value=instant('2026-11-01T18:00:00+05:30'))
    start=source(tmp_path/'initial',protocol,cal,'2026-10-30');f=tmp_path/'candidate.json';put(f,protocol)
    db=tmp_path/'AUDIT_DRY_RUN_ONLY.sqlite3';approvals=[]
    for i,kind in enumerate(['B491_DESIGN_APPROVAL','B491_PASSIVE_ACTIVATION']):
        path=tmp_path/(kind+'.SYNTHETIC_NOT_USER_APPROVAL.json')
        put(path,dict(kind=kind,approved=True,namespace='SYNTHETIC_QA',protocol_hash=sha(protocol),model_hash=protocol['model']['artifact_hash'],
            processing_hash=sha(protocol['processing']),ledger=str(db),operator_instruction_ref='AUDIT_FIXTURE_ONLY_NOT_USER_APPROVAL',
            approved_at=(instant(protocol['registered_at'])+timedelta(hours=i+1)).isoformat(),expires_at='2060-01-01T00:00:00Z',
            first_signal='2026-11-02',mode='PASSIVE_ONLY',trading=False));approvals.append(ref(path))
    config=tmp_path/'SYNTHETIC_config.json';put(config,dict(schema_version='B491_OPERATOR_CONFIG_V1',namespace='SYNTHETIC_QA',
        mode='PASSIVE',paused=False,protocol_file=str(f),protocol_sha256=h(f),protocol_hash=sha(protocol),processing_hash=sha(protocol['processing']),
        ledger=str(db),design_approval=approvals[0],passive_approval=approvals[1],first_signal='2026-11-02',review_ack=None))
    engine=SafetyRecorder(config,qa=True,now=lambda:now.value)
    return SimpleNamespace(a=engine,p=protocol,cal=cal,clock=now,start=start,root=tmp_path)


def decision(lab):return lab.a.record(lab.cal,lab.start,'2026-11-02')
def endpoint(lab):
    out=source(lab.root/'endpoint',lab.p,lab.cal,'2026-11-30')
    lab.cal['reviewed_at']='2026-11-30T16:49:00+05:30';lab.clock.value=instant('2026-11-30T18:00:00+05:30');return out
def reviewed_copy(lab,bundle,label,change):
    m=read(bundle);r=read(m['review']['file']);change(r)
    review=lab.root/(label+'.review.json');put(review,r);m['review']=ref(review)
    new=lab.root/(label+'.snapshot.json');put(new,m);return new


def test_independent_40_stock_positive_control(lab,request):
    pred=decision(lab);out=endpoint(lab);result=lab.a.outcome(pred['record_hash'],lab.cal,out)
    witness(request,eligible=pred['payload']['eligible_count'],metrics=result['payload']['metrics'])
    assert pred['payload']['eligible_count']==40 and result['payload']['metrics']['n']==40


@pytest.mark.parametrize('reject',['custom_provenance','missing_identity_refs','basis_false','unknown_structural_action','mixed_cutoff'])
def test_F01_single_row_rejection_cannot_leak_into_partial_outcome(lab,request,reject):
    pred=decision(lab);out=endpoint(lab);s=lab.p['population'][7]['symbol']
    def alter(r):
        row=r['rows'][7]
        if reject=='custom_provenance':row['blockers']=['AUDITOR_SOURCE_AUTHENTICATION_REVOKED']
        if reject=='missing_identity_refs':row['identity']['source_refs']=[]
        if reject=='basis_false':row['basis']['supported']=False
        if reject=='unknown_structural_action':row['actions']['events']=[dict(event_type='UnknownAction',ex_date='2026-11-12')]
        if reject=='mixed_cutoff':row['cutoff']='2026-11-29'
    new=reviewed_copy(lab,out,'rejected_'+reject,alter);result=lab.a.outcome(pred['record_hash'],lab.cal,new)
    q=result.get('payload',{});witness(request,status=result.get('status',q.get('status')),reasons=q.get('rejection_reasons'),affected=s)
    assert s not in q.get('returns',{}) and q.get('metrics') is None


def test_F01_final_source_review_cannot_predate_the_source_session(lab,request):
    pred=decision(lab);out=endpoint(lab)
    new=reviewed_copy(lab,out,'prewritten_finality',lambda r:r.update(reviewed_at='2026-10-28T10:00:00+05:30'))
    result=lab.a.outcome(pred['record_hash'],lab.cal,new);q=result.get('payload',{})
    witness(request,claimed_review='2026-10-28',actual_endpoint='2026-11-30',accepted=q.get('metrics'),status=q.get('status'))
    assert q.get('metrics') is None,'Final daily-close and complete endpoint action review was accepted before the endpoint existed'


@pytest.mark.parametrize('missing',['other_asset_source','same_asset_source'])
def test_F02_known_correction_cannot_be_suppressed_by_missing_dependency(lab,request,missing):
    pred=decision(lab);out=endpoint(lab);old=lab.a.outcome(pred['record_hash'],lab.cal,out)
    new=reviewed_copy(lab,out,'corrected_'+missing,lambda r:r['rows'][0]['actions']['events'].append(dict(event_type='Dividend',ex_date='2026-09-15')))
    m=read(new);index=1 if missing=='other_asset_source' else 0
    m['series'][index]['receipts']=[dict(file=str(lab.root/'NO_RESPONSE.json'),sha256='0'*64)]*2
    second=lab.root/(missing+'.incomplete.json');put(second,m)
    source_before={s['symbol']:h(read(s['receipts'][0]['file'])['payload_file']) for s in read(out)['series']}
    assessment=lab.a.review_inputs(lab.cal,second);current=lab.a.evaluate(lab.cal)
    source_after={s['symbol']:h(read(s['receipts'][0]['file'])['payload_file']) for s in read(out)['series']}
    witness(request,assessment=assessment[pred['record_hash']],matched_after=current['matched_months'],invalidations=current['invalidated_predictions'],raw_bytes_identical=source_before==source_after)
    assert source_before==source_after
    assert current['matched_months']==0 and current['mean_delta_ic'] is None,'Known mask correction lost when any consumed raw dependency was missing'


def test_F02_action_amount_outside_scope_does_not_invalidate_an_unrelated_signal(lab,request):
    pred=decision(lab);out=endpoint(lab)
    new=reviewed_copy(lab,out,'future_action',lambda r:r['rows'][9]['actions']['events'].append(dict(event_type='Dividend',ex_date='2026-12-31',amount=100)))
    assessed=lab.a.review_inputs(lab.cal,new)
    witness(request,assessment=assessed[pred['record_hash']]);assert not assessed[pred['record_hash']]['changed']


@pytest.mark.parametrize('fault',['deadline_barrier_missing','deadline_month_missing','closure_day_added'])
def test_F03_only_deadline_dependency_damage_still_blocks(lab,request,fault):
    cal=copy.deepcopy(lab.cal)
    if fault=='deadline_barrier_missing':next(r for r in cal['sessions'] if r['date']=='2026-12-07').pop('completion_barrier')
    if fault=='deadline_month_missing':cal['complete_months']=[x for x in cal['complete_months'] if x!='2026-12']
    if fault=='closure_day_added':
        row=copy.deepcopy(next(r for r in cal['sessions'] if r['date']=='2026-12-04'));row['date']='2026-12-05';cal['sessions'].append(row)
    with pytest.raises(ValueError) as ex:window(cal,'2026-11-02',now=lab.clock.value)
    witness(request,rejection=str(ex.value))


def test_F03_independent_session_index_and_actual_December_counterexample(lab,request):
    dates=[r['date'] for r in lab.cal['sessions']];i=dates.index('2026-11-02')
    assert dates[i+19]=='2026-11-30' and dates[i+24]=='2026-12-07' and '2026-11-08' in dates[i:i+20]
    lab.cal['reviewed_at']='2026-11-30T16:49:00+05:30'
    with pytest.raises(ValueError,match='DEADLINE_CALENDAR_COVERAGE_MISSING'):
        window(lab.cal,'2026-12-01',now='2026-11-30T18:00:00+05:30')
    witness(request,December_endpoint=dates[dates.index('2026-12-01')+19],remaining_after_endpoint=len(dates)-dates.index('2026-12-29')-1)


def test_F04_source_rejection_just_before_commit_must_leave_durable_reason(lab,monkeypatch,request):
    original=lab.a.preflight
    def raced(*args,**kwargs):
        result=original(*args,**kwargs)
        # Only this freshly generated temporary snapshot changes. No earlier
        # evidence or runtime file is touched.
        with lab.start.open('a') as f:f.write('\n')
        return result
    monkeypatch.setattr(lab.a,'preflight',raced)
    with pytest.raises(ValueError,match='SOURCE_CHANGED_BEFORE_APPEND'):decision(lab)
    events=lab.a._own();witness(request,kinds=[e['kind'] for e in events],predictions=sum(e['kind']=='B491_PREDICTION' for e in events))
    assert any(e['kind']=='B493_ABSTENTION' for e in events),'Authorized attempted slot vanished on append-time source rejection'


def test_F04_failure_after_abstention_commit_recovers_single_receipt(lab,monkeypatch,request):
    original=lab.a._write
    def lost(*a,**k):
        value=original(*a,**k);raise OSError('AUDIT_ACK_LOST')
    monkeypatch.setattr(lab.a,'_write',lost)
    # Non-monthly day intentionally causes a normal operational abstention.
    with pytest.raises(OSError):lab.a.record(lab.cal,lab.start,'2026-11-03')
    restart=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value)
    result=restart.record(lab.cal,lab.start,'2026-11-03')
    receipts=[e for e in restart._own() if e['kind']=='B493_ABSTENTION']
    witness(request,receipt_count=len(receipts),receipt_hash=result['operational_receipt_hash'])
    assert len(receipts)==1 and not any(e['kind']=='B491_PREDICTION' for e in restart._own())


@pytest.mark.parametrize('slots',[179,180,181])
def test_F05_independent_month_counter_with_missed_and_duplicate_attempts(lab,request,slots):
    first=pd.Period('2026-11',freq='M');month=first+slots-1
    events=[dict(kind='B493_ABSTENTION',payload=dict(signal_session='2026-11-02'))]*3
    result=accounting(events,'2026-11-02',now=str(month.start_time.date())+'T00:01:00+05:30')
    expected=min(slots,180)
    witness(request,actual=result,expected_months=expected)
    assert result['scheduled_slots']==expected and result['attempted_slots']==1 and result['abstained_slots']==1
    assert result['collection_cap_closed']==(slots>180)
    assert result['missed_slots']==min(slots-1,180)-1


def test_F05_slot180_opening_is_inclusive_and_not_reopened(lab,request):
    first='2026-11-02';month=pd.Period('2026-11',freq='M')+179;d=str(month.start_time.date())
    synthetic_calendar=dict(sessions=[dict(date=d,start=d+'T09:15:00+05:30')],label='SYNTHETIC_COUNTER_ONLY_NOT_OFFICIAL_CALENDAR')
    before=accounting([],first,now=d+'T09:14:59+05:30',calendar=synthetic_calendar)
    after=accounting([],first,now=d+'T09:15:00+05:30',calendar=synthetic_calendar)
    witness(request,before=before,after=after)
    assert not before['collection_cap_closed'] and after['collection_cap_closed']


def test_F06_cap_must_freeze_an_invalidated_prediction_without_an_outcome(lab,request):
    pred=decision(lab);out=endpoint(lab)
    revised=reviewed_copy(lab,out,'known_input_revision',lambda r:r['rows'][3]['basis'].update(unit='CORRECTED_RAW_UNIT'))
    result=lab.a.review_inputs(lab.cal,revised);assert result[pred['record_hash']]['changed']
    assert any(e['kind']=='B493_INVALIDATION' for e in lab.a._own())
    lab.clock.value=instant('2042-01-01T00:00:00Z');lab.a.checkpoint()
    restart=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value);state=restart.evaluate()
    witness(request,event_kinds=[e['kind'] for e in restart._own()],cap_closed=state['slot_accounting']['collection_cap_closed'],terminal=state['frozen_primary'])
    assert terminal_event(restart._own()) is not None,'Invalidated/no-outcome prediction prevents terminal freeze indefinitely at180cap'


def test_F06_empty_terminal_primary_rejects_later_prediction_atomically(lab,request):
    lab.clock.value=instant('2042-01-01T00:00:00Z');lab.a.checkpoint()
    frozen=copy.deepcopy(terminal_event(lab.a._own()));old_count=len(lab.a._own())
    result=lab.a.record(lab.cal,lab.start,'2042-02-03')
    witness(request,result=result,terminal_hash=frozen['record_hash'])
    assert result['reason']=='TERMINAL_PRIMARY_FROZEN' and terminal_event(lab.a._own())==frozen
    assert not any(e['kind']=='B491_PREDICTION' for e in lab.a._own())


@pytest.mark.parametrize('which',['research/prospective_b45/data.py','research/nse_data_recovery/controls.py','research/rama_rank/core.py'])
def test_F07_real_transitive_file_change_in_copied_tree_rejected(lab,monkeypatch,request,which):
    tree=lab.root/'copied_runtime';tree.mkdir()
    for name in lab.p['processing']['code_hashes']|lab.p['processing']['data_hashes']:
        target=tree/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,target)
    binding.closure()  # capture existing structure; byte checks remain active
    monkeypatch.setattr(binding,'ROOT',tree);monkeypatch.setattr(binding,'PARENT',tree/'outputs/b4_9_1/v1/proposed_protocol_revision4.json')
    binding.validate(lab.p,sha(lab.p))
    with (tree/which).open('a') as f:f.write('\n# AUDIT_CHANGED_COPY_ONLY\n')
    with pytest.raises(ValueError,match='DEPENDENCY_HASH_CHANGED') as ex:binding.validate(lab.p,sha(lab.p))
    witness(request,changed_copy=which,rejected=str(ex.value),original_unchanged=h(ROOT/which)==lab.p['processing']['code_hashes'][which])


def test_F07_missing_pin_and_timestamp_only_changes_are_distinguished(lab,monkeypatch,request):
    omitted=copy.deepcopy(lab.p);omitted['processing']['code_hashes'].pop('research/prospective_b45/data.py')
    with pytest.raises(ValueError,match='CLOSURE_CHANGED'):binding.validate(omitted,sha(omitted))
    tree=lab.root/'stable_copy';tree.mkdir()
    for name in lab.p['processing']['code_hashes']|lab.p['processing']['data_hashes']:
        f=tree/name;f.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,f)
    binding.closure();monkeypatch.setattr(binding,'ROOT',tree);monkeypatch.setattr(binding,'PARENT',tree/'outputs/b4_9_1/v1/proposed_protocol_revision4.json')
    f=tree/'research/prospective_b45/data.py';os.utime(f,(1,1));binding.validate(lab.p,sha(lab.p))
    witness(request,omitted_pin_rejected=True,mtime_only_change_accepted=True)


def test_OFF_guard_never_reaches_any_writer(lab,monkeypatch,request):
    # QA-only OFF configuration, not a real-mode operation.
    config=read(lab.a.path);config.update(mode='OFF',paused=True,design_approval=None,passive_approval=None,first_signal=None)
    copy_config=lab.root/'OFF_TEST_ONLY.json';put(copy_config,config)
    a=SafetyRecorder(copy_config,qa=True,now=lambda:lab.clock.value)
    def writer(*args,**kwargs):raise AssertionError('WRITER_REACHED_FROM_OFF')
    monkeypatch.setattr(a,'_write',writer)
    with pytest.raises(PermissionError,match='OFF_OR_PAUSED'):a.record(lab.cal,lab.start,'2026-11-02')
    witness(request,writer_reached=False,real_ledger_referenced=False)
