"""Audit-owned candidate6 adversaries, no repairs or genuine writer calls.

Original B494 assertion functions are replayed unchanged. New tests use an
independent fixture generator and scratch-only connection fuse. Ordinary
failures are audit counterexamples, never xfailed or converted to assertions
that endorse the faulty behavior.
"""
import copy
import hashlib
import importlib.util
import json
import math
import os
import shutil
import sqlite3
import subprocess
import sys
from threading import Event
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from research.prospective_b45.ledger import Ledger,instant,sha
from research.safety_b495.adapter import SafetyRecorder
from research.safety_b495 import binding
from research.safety_b495.operations import PersistenceUnresolved,AuditRejection
from research.safety_b495.lifecycle import accounting,terminal_payload
from research.safety_b493.calendar import window

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(Path(p).read_text())
def put(p,v):
    p=Path(p);p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x') as f:json.dump(v,f,allow_nan=False)
    return p
def h(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ref(p):return dict(file=str(Path(p).resolve()),sha256=h(p))
def note(request,**v):request.node.user_properties.append(('audit_witness',json.dumps(v)))


@pytest.fixture(autouse=True)
def scratch_only(tmp_path,monkeypatch):
    original=Ledger.connect
    def checked(obj):
        assert obj.path.resolve().is_relative_to(tmp_path.resolve()),'B496_REFUSES_NON_SCRATCH_LEDGER'
        return original(obj)
    monkeypatch.setattr(Ledger,'connect',checked)


@pytest.fixture(scope='session')
def protocol():return read(ROOT/'outputs/b4_9_5/v1/candidate_protocol_revision6.json')


def source(folder,p,cal,cutoff):
    folder.mkdir();days=[r['date'] for r in cal['sessions'] if r['date']<=cutoff]
    evidence=put(folder/'EVIDENCE_NOT_NSE.json',dict(namespace='SYNTHETIC_QA',authentic=False,method='B496_NEW_GENERATOR'))
    rows=[];series=[]
    for j,security in enumerate(p['population']):
        bars=[]
        for i,date in enumerate(days):
            close=(190+11*j)*math.exp(.00012*i+.008*math.sin(i/(9+j%5)+j*.4))
            bars.append([date+'T00:00:00+05:30',close*.999,close*1.004,close*.996,close,200000+17*i+j,0])
        payload=put(folder/(security['symbol']+'.NOT_MARKET_DATA.json'),dict(status='success',data=dict(candles=bars)))
        receipts=[]
        for i,stamp in enumerate(['16:50:00','16:50:07']):
            receipts.append(ref(put(folder/(security['symbol']+f'.receipt{i}.json'),dict(namespace='SYNTHETIC_QA',http_status=200,
                instrument_key=security['instrument_key'],source_url='https://b496.invalid/SYNTHETIC_NOT_PROVIDER',
                payload_file=str(payload),payload_sha256=h(payload),retrieved_at=cutoff+'T'+stamp+'+05:30'))))
        support=dict(supported=True,start=days[0],end=cutoff,source_refs=[str(evidence)])
        rows.append(dict(symbol=security['symbol'],instrument_key=security['instrument_key'],origin_verified=True,cutoff=cutoff,
            identity=copy.deepcopy(support),basis=copy.deepcopy(support),actions=copy.deepcopy(support)|dict(events=[]),
            closing_class='UNKNOWN',final_daily_close_supported=True,blockers=[]))
        series.append(dict(symbol=security['symbol'],cutoff=cutoff,receipts=receipts))
    review=put(folder/'review.json',dict(schema_version='B491_SCOPED_REVIEW_V1',namespace='SYNTHETIC_QA',
        reviewed_at=cutoff+'T16:51:00+05:30',source_refs=[ref(evidence)],rows=rows))
    return put(folder/'snapshot.json',dict(schema_version='B491_SOURCE_SNAPSHOT_V1',namespace='SYNTHETIC_QA',cutoff=cutoff,review=ref(review),series=series))


@pytest.fixture
def lab(tmp_path,protocol):
    cal=read(ROOT/'outputs/b4_9_1/v1/exchange_calendar_revision4.json');cal['reviewed_at']='2026-10-30T17:00:00+05:30'
    clock=SimpleNamespace(value=instant('2026-11-01T10:00:00+05:30'))
    p=put(tmp_path/'INACTIVE_CANDIDATE_COPY.json',protocol);db=tmp_path/'B496_SYNTHETIC_ONLY.sqlite3';approvals=[]
    for i,kind in enumerate(['B491_DESIGN_APPROVAL','B491_PASSIVE_ACTIVATION']):
        approvals.append(ref(put(tmp_path/(kind+'.FAKE_QA_ONLY.json'),dict(kind=kind,approved=True,namespace='SYNTHETIC_QA',
            protocol_hash=sha(protocol),model_hash=protocol['model']['artifact_hash'],processing_hash=sha(protocol['processing']),
            ledger=str(db),operator_instruction_ref='B496_FIXTURE_NOT_USER_AUTHORIZATION',
            approved_at=(instant(protocol['registered_at'])+timedelta(minutes=10+i)).isoformat(),
            expires_at='2061-01-01T00:00:00Z',first_signal='2026-11-02',mode='PASSIVE_ONLY',trading=False))))
    config=put(tmp_path/'QA_ONLY_CONFIG.json',dict(schema_version='B491_OPERATOR_CONFIG_V1',namespace='SYNTHETIC_QA',
        mode='PASSIVE',paused=False,protocol_file=str(p),protocol_sha256=h(p),protocol_hash=sha(protocol),
        processing_hash=sha(protocol['processing']),ledger=str(db),design_approval=approvals[0],passive_approval=approvals[1],
        first_signal='2026-11-02',review_ack=None))
    start=source(tmp_path/'inputs',protocol,cal,'2026-10-30')
    a=SafetyRecorder(config,qa=True,now=lambda:clock.value)
    return SimpleNamespace(a=a,cal=cal,clock=clock,start=start,p=protocol,root=tmp_path)


def decision(lab):return lab.a.record(lab.cal,lab.start,'2026-11-02')
def endpoint(lab):
    out=source(lab.root/'future_SYNTHETIC',lab.p,lab.cal,'2026-11-30')
    lab.clock.value=instant('2026-11-30T19:00:00+05:30');lab.cal['reviewed_at']='2026-11-30T17:00:00+05:30'
    return out
def revised(lab,path,name,fn):
    m=read(path);r=read(m['review']['file']);fn(r);m['review']=ref(put(lab.root/(name+'.review.json'),r))
    return put(lab.root/(name+'.snapshot.json'),m)


# Same original failing assertions, new candidate6 class, independent lab.
spec=importlib.util.spec_from_file_location('_B496_ORIGINAL_ASSERTIONS',ROOT/'tests/test_adversarial_b494.py')
original=importlib.util.module_from_spec(spec);spec.loader.exec_module(original)
# Only this audit-owned module alias: original on-disk tests still target5.
# The original F06 body constructs a fresh recorder,so route that restart too.
original.SafetyRecorder=SafetyRecorder
# Original endpoint() must use the SAME independent price history as lab.start.
# Otherwise raw-price changes could make an unrelated invalidation pass a test.
original.source=source
test_original_F01=original.test_F01_final_source_review_cannot_predate_the_source_session
test_original_F02=original.test_F02_known_correction_cannot_be_suppressed_by_missing_dependency
test_original_F04=original.test_F04_source_rejection_just_before_commit_must_leave_durable_reason
test_original_F06=original.test_F06_cap_must_freeze_an_invalidated_prediction_without_an_outcome


def test_candidate6_routing_and_40_name_positive_control(lab,request):
    pred=decision(lab);out=endpoint(lab);result=lab.a.outcome(pred['record_hash'],lab.cal,out)
    note(request,adapter=type(lab.a).__module__,revision=pred['payload']['protocol_revision'],eligible=pred['payload']['eligible_count'],metrics=result['payload']['metrics'])
    assert type(lab.a).__module__=='research.safety_b495.adapter'
    assert pred['payload']['protocol_revision']==6 and result['payload']['metrics']['n']==40
    assert sum(pred['payload']['top10_targets'].values())==pytest.approx(1.)


def test_original_replay_helpers_have_consistent_prices_and_no_prior_invalidation(lab,request):
    pred=original.decision(lab);out=original.endpoint(lab)
    result=lab.a.outcome(pred['record_hash'],lab.cal,out);state=lab.a.evaluate(lab.cal)
    note(request,metrics=result.get('payload',{}).get('metrics'),invalidated=state['invalidated_predictions'],
        dependency_assessment=result.get('payload',{}).get('dependency_assessment'))
    assert result['payload']['metrics']['n']==40 and not state['invalidated_predictions']
    assert result['payload']['dependency_assessment']['state']=='VERIFIED_NO_RELEVANT_CHANGE'


@pytest.mark.parametrize('stamp',['2026-11-30T11:20:07Z','2026-11-30T11:20:06Z',None,'2026-11-30T16:51:00'])
def test_F01_equal_before_missing_and_naive_timestamps(lab,request,stamp):
    pred=decision(lab);out=endpoint(lab)
    def mutate(r):
        if stamp is None:r.pop('reviewed_at')
        else:r['reviewed_at']=stamp
    bad=revised(lab,out,'timestamp_case',mutate);value=lab.a.outcome(pred['record_hash'],lab.cal,bad)
    accepted=value.get('payload',{}).get('metrics');note(request,stamp=stamp,accepted=accepted)
    # 11:20:07 UTC equals16:50:07 IST,exactly the final observation.
    assert (accepted is not None)==(stamp=='2026-11-30T11:20:07Z')


def split_late_history(lab,path):
    m=read(path);item=m['series'][0];history=[];current=[]
    for i,ref0 in enumerate(item['receipts']):
        meta=read(ref0['file']);raw=read(meta['payload_file']);cut=m['cutoff']
        history_raw=copy.deepcopy(raw);history_raw['data']['candles']=[v for v in raw['data']['candles'] if v[0][:10]!=cut]
        current_raw=copy.deepcopy(raw);current_raw['data']['candles']=[v for v in raw['data']['candles'] if v[0][:10]==cut]
        # Source history was obtained AFTER the composite finality review.
        for label,payload,stamp,refs in [('late',history_raw,f'17:10:0{i*7}',history),('early',current_raw,f'16:50:0{i*7}',current)]:
            f=put(lab.root/(label+f'{i}.payload.json'),payload);q=copy.deepcopy(meta)
            q.update(payload_file=str(f),payload_sha256=h(f),retrieved_at=cut+'T'+stamp+'+05:30')
            refs.append(ref(put(lab.root/(label+f'{i}.receipt.json'),q)))
    item['history_receipts']=history;item['receipts']=current
    return put(lab.root/'SPLIT_LATE_HISTORY.snapshot.json',m)


@pytest.mark.parametrize('phase',['prediction','outcome'])
def test_F01_review_must_follow_all_consumed_observations(lab,request,phase):
    if phase=='prediction':
        late=split_late_history(lab,lab.start);result=lab.a.record(lab.cal,late,'2026-11-02')
    else:
        pred=decision(lab);late=split_late_history(lab,endpoint(lab));result=lab.a.outcome(pred['record_hash'],lab.cal,late)
    note(request,phase=phase,accepted_kind=result.get('kind'),reviewed_at=read(read(late)['review']['file'])['reviewed_at'],history_observed_at='17:10:07+05:30')
    assert result.get('kind') not in ['B491_PREDICTION','B491_OUTCOME'],'Composite finality review precedes consumed history observations but scientific event accepted'


@pytest.mark.parametrize('missing_index',[0,4])
def test_F02_positive_action_not_erased_by_other_unsupported_action_and_gap(lab,request,missing_index):
    pred=decision(lab);out=endpoint(lab);lab.a.outcome(pred['record_hash'],lab.cal,out)
    def mutate(r):
        r['rows'][0]['actions']['events']=[dict(event_type='Dividend',ex_date='2026-09-10',amount=3),dict(event_type='UnresolvedRightsIssue',ex_date='2026-09-11')]
    changed=revised(lab,out,'mixed_action_export',mutate);m=read(changed);m['series'][missing_index]['receipts']=[]
    broken=put(lab.root/'MIXED_MISSING.snapshot.json',m);assessed=lab.a.review_inputs(lab.cal,broken)[pred['record_hash']]
    state=lab.a.evaluate(lab.cal)
    later_clean=revised(lab,out,'later_clean_after_known_fact',lambda r:r.update(reviewed_at='2026-11-30T16:52:00+05:30'))
    lab.a.review_inputs(lab.cal,later_clean);after_clean=lab.a.evaluate(lab.cal)
    note(request,assessment=assessed,invalidated=state['invalidated_predictions'],matched_before_clean=state['matched_months'],
        matched_after_clean=after_clean['matched_months'],invalidated_after_clean=after_clean['invalidated_predictions'])
    assert pred['record_hash'] in state['invalidated_predictions'],'Known valid historical Dividend was suppressed by a different unsupported action and a source gap'


@pytest.mark.parametrize('date,changed',[('2026-10-30',True),('2026-11-02',False),('2026-01-01',False)])
def test_F02_effective_boundaries_and_unrelated_scope(lab,request,date,changed):
    pred=decision(lab);out=endpoint(lab)
    edit=revised(lab,out,'boundary',lambda r:r['rows'][2]['actions']['events'].append(dict(event_type='Dividend',ex_date=date)))
    result=lab.a.review_inputs(lab.cal,edit)[pred['record_hash']];note(request,date=date,assessment=result)
    assert result['changed']==changed


def test_F02_known_correction_survives_restart_and_reverse_clean_review(lab,request):
    pred=decision(lab);out=endpoint(lab);edit=revised(lab,out,'corrected_identity',lambda r:r['rows'][1]['identity'].update(isin='SOURCE_CONFIRMED_CORRECTED_ISIN'))
    lab.a.review_inputs(lab.cal,edit)
    restart=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value);restart.review_inputs(lab.cal,out)
    state=restart.evaluate(lab.cal);note(request,invalidated=state['invalidated_predictions'])
    assert pred['record_hash'] in state['invalidated_predictions'] and state['mean_delta_ic'] is None


def test_F01_F02_batch_retry_does_not_represent_invalidated_metrics_as_current(lab,request):
    pred=decision(lab);out=endpoint(lab);lab.a.mature_due(lab.cal,out)
    edit=revised(lab,out,'known_basis_change',lambda r:r['rows'][4]['basis'].update(unit='CORRECTED_UNIT'))
    lab.a.review_inputs(lab.cal,edit);cached=lab.a.mature_due(lab.cal,out)
    note(request,invalidated=lab.a.evaluate(lab.cal)['invalidated_predictions'],batch_kinds=[v.get('kind') for v in cached],batch_metrics=[v.get('payload',{}).get('metrics') for v in cached])
    assert not any(v.get('payload',{}).get('metrics') for v in cached),'Batch response reused an old accepted outcome after durable input invalidation without a stale/sensitivity marker'


@pytest.mark.parametrize('stage',['initial_storage','business_insert','ack_after_business'])
def test_F04_storage_faults_never_claim_false_durable_success(lab,monkeypatch,request,stage):
    original_write=lab.a._write
    def fault(kind,*a,**kw):
        if stage=='initial_storage' and kind=='B495_ATTEMPT':raise sqlite3.OperationalError('B496_STORAGE_UNAVAILABLE')
        if stage=='business_insert' and kind=='B491_PREDICTION':raise sqlite3.OperationalError('B496_BUSINESS_UNAVAILABLE')
        result=original_write(kind,*a,**kw)
        if stage=='ack_after_business' and kind=='B491_PREDICTION':raise OSError('B496_LOST_RESPONSE')
        return result
    monkeypatch.setattr(lab.a,'_write',fault)
    if stage=='initial_storage':
        with pytest.raises(PersistenceUnresolved) as error:decision(lab)
        assert error.value.durable is False
    elif stage=='business_insert':
        with pytest.raises(AuditRejection) as error:decision(lab)
        events=lab.a._own();assert any(e['record_hash']==error.value.receipt_hash for e in events)
    else:
        value=decision(lab);assert value['kind']=='B491_PREDICTION'
        assert len([e for e in lab.a._own() if e['kind']=='B491_PREDICTION'])==1
    note(request,stage=stage,event_kinds=[e['kind'] for e in lab.a._own()])


def test_F04_intent_ack_loss_must_not_claim_intent_absent(lab,monkeypatch,request):
    original_write=lab.a._write
    def lost(kind,*a,**kw):
        result=original_write(kind,*a,**kw)
        if kind=='B495_ATTEMPT':raise OSError('B496_INTENT_ACK_LOST')
        return result
    monkeypatch.setattr(lab.a,'_write',lost)
    with pytest.raises(PersistenceUnresolved) as err:decision(lab)
    events=lab.a._own();actual=any(e['kind']=='B495_ATTEMPT' and e['payload']['operation_id']==err.value.operation_id for e in events)
    note(request,reported_intent_persisted=err.value.intent_persisted,actual_intent_present=actual)
    assert err.value.intent_persisted is not False or not actual,'Persisted intent falsely reported absent after commit acknowledgement loss'


def test_F04_fresh_process_recovers_interrupted_intent(lab,monkeypatch,request):
    monkeypatch.setattr(lab.a,'preflight',lambda *a,**k:(_ for _ in ()).throw(SystemExit('B496_PROCESS_CRASH')))
    with pytest.raises(SystemExit):decision(lab)
    cal=put(lab.root/'CHILD_calendar.json',lab.cal)
    program='''import json,sys\nfrom pathlib import Path\nfrom research.prospective_b45.ledger import Ledger,instant\nfrom research.safety_b495.adapter import SafetyRecorder\nroot=Path(sys.argv[1]);original=Ledger.connect\ndef fused(obj):\n assert obj.path.resolve().is_relative_to(root.resolve())\n return original(obj)\nLedger.connect=fused\na=SafetyRecorder(sys.argv[2],qa=True,now=lambda:instant('2026-11-01T10:00:00+05:30'))\nr=a.record(json.loads(Path(sys.argv[3]).read_text()),sys.argv[4],'2026-11-02')\nprint(json.dumps(dict(kind=r.get('kind'),hash=r.get('record_hash'))))'''
    p=subprocess.run([sys.executable,'-c',program,str(lab.root),str(lab.a.path),str(cal),str(lab.start)],cwd=ROOT,capture_output=True,text=True,timeout=45)
    assert p.returncode==0,p.stderr
    recovered=json.loads(p.stdout);note(request,child_result=recovered,child_returncode=p.returncode)
    assert recovered['kind']=='B491_PREDICTION' and len([e for e in lab.a._own() if e['kind']=='B491_PREDICTION'])==1


def test_F04_under_lock_source_change_records_rejection(lab,monkeypatch,request):
    original_preflight=lab.a.preflight;connect=Ledger.connect;armed=[False]
    def preflight(*a,**kw):
        result=original_preflight(*a,**kw);armed[0]=True;return result
    class Proxy:
        def __init__(self,c):self.c=c
        def __getattr__(self,n):return getattr(self.c,n)
        def __enter__(self):self.c.__enter__();return self
        def __exit__(self,*a):return self.c.__exit__(*a)
        def execute(self,sql,*a,**kw):
            if sql=='BEGIN IMMEDIATE' and armed[0]:
                armed[0]=False
                with lab.start.open('a') as f:f.write('\n')
            return self.c.execute(sql,*a,**kw)
    monkeypatch.setattr(lab.a,'preflight',preflight);monkeypatch.setattr(Ledger,'connect',lambda obj:Proxy(connect(obj)))
    with pytest.raises(AuditRejection,match='SOURCE_CHANGED_BEFORE_APPEND') as err:decision(lab)
    events=lab.a._own();note(request,receipt=err.value.receipt_hash,kinds=[e['kind'] for e in events])
    assert any(e['record_hash']==err.value.receipt_hash for e in events) and not any(e['kind']=='B491_PREDICTION' for e in events)


def test_F04_fresh_process_recovers_business_commit_after_lost_process(lab,monkeypatch,request):
    original_write=lab.a._write
    def crash(kind,*a,**kw):
        result=original_write(kind,*a,**kw)
        if kind=='B491_PREDICTION':raise SystemExit('B496_AFTER_COMMIT_PROCESS_CRASH')
        return result
    monkeypatch.setattr(lab.a,'_write',crash)
    with pytest.raises(SystemExit):decision(lab)
    cal=put(lab.root/'CHILD_RECOVERY_calendar.json',lab.cal)
    program='''import json,sys\nfrom pathlib import Path\nfrom research.prospective_b45.ledger import Ledger,instant\nfrom research.safety_b495.adapter import SafetyRecorder\nroot=Path(sys.argv[1]);original=Ledger.connect\ndef fused(obj):\n assert obj.path.resolve().is_relative_to(root.resolve())\n return original(obj)\nLedger.connect=fused\na=SafetyRecorder(sys.argv[2],qa=True,now=lambda:instant('2026-11-02T10:00:00+05:30'))\nr=a.record(json.loads(Path(sys.argv[3]).read_text()),sys.argv[4],'2026-11-02')\nprint(json.dumps(dict(kind=r.get('kind'),hash=r.get('record_hash'))))'''
    child=subprocess.run([sys.executable,'-c',program,str(lab.root),str(lab.a.path),str(cal),str(lab.start)],cwd=ROOT,capture_output=True,text=True,timeout=45)
    assert child.returncode==0,child.stderr
    result=json.loads(child.stdout);events=lab.a._own();note(request,child_result=result,prediction_count=sum(e['kind']=='B491_PREDICTION' for e in events))
    assert result['kind']=='B491_PREDICTION' and len([e for e in events if e['kind']=='B491_PREDICTION'])==1


def test_F04_concurrent_duplicate_and_OFF_rejection_isolation(lab,monkeypatch,request):
    with ThreadPoolExecutor(2) as pool:values=list(pool.map(lambda _:decision(lab),range(2)))
    assert values[0]['record_hash']==values[1]['record_hash']
    config=read(lab.a.path);config.update(mode='OFF',paused=True)
    off=SafetyRecorder(put(lab.root/'OFF_QA.json',config),qa=True,now=lambda:lab.clock.value)
    monkeypatch.setattr(off,'_write',lambda *a,**k:(_ for _ in ()).throw(AssertionError('OFF_WRITER_REACHED')))
    with pytest.raises(PermissionError):off.record(lab.cal,lab.start,'2026-11-02')
    note(request,committed_predictions=sum(e['kind']=='B491_PREDICTION' for e in lab.a._own()),off_writer_reached=False)


def test_F04_namespace_initialization_race_is_explicitly_unresolved(lab,monkeypatch,request):
    """Force the real DDL/namespace gap seen by the duplicate-attempt probe."""
    reader=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value)
    passed_initial=Event();schema_ready=Event();reader_done=Event();paused=[False]
    own=reader._own;connect=Ledger.connect
    def initial_read():
        value=own()
        if not passed_initial.is_set():
            passed_initial.set();assert schema_ready.wait(20),'SYNTHETIC_BARRIER_TIMEOUT'
        return value
    monkeypatch.setattr(reader,'_own',initial_read)
    class Proxy:
        def __init__(self,c):self.c=c
        def __getattr__(self,n):return getattr(self.c,n)
        def __enter__(self):self.c.__enter__();return self
        def __exit__(self,*a):return self.c.__exit__(*a)
        def execute(self,sql,*a,**kw):
            if sql.startswith('INSERT OR IGNORE INTO namespace') and not paused[0]:
                paused[0]=True;schema_ready.set()
                assert reader_done.wait(20),'SYNTHETIC_BARRIER_TIMEOUT'
            return self.c.execute(sql,*a,**kw)
    monkeypatch.setattr(Ledger,'connect',lambda obj:Proxy(connect(obj)))
    def read_attempt():
        try:return reader.record(lab.cal,lab.start,'2026-11-03')
        except Exception as ex:return ex
        finally:reader_done.set()
    with ThreadPoolExecutor(2) as pool:
        pending=pool.submit(read_attempt);assert passed_initial.wait(20)
        writer=pool.submit(decision,lab);rejected=pending.result(timeout=30);accepted=writer.result(timeout=30)
    note(request,writer_kind=accepted.get('kind'),reader_result=type(rejected).__name__,
        explicit_unresolved=isinstance(rejected,PersistenceUnresolved),reader_message=str(rejected),
        kinds=[e['kind'] for e in lab.a._own()])
    assert isinstance(rejected,PersistenceUnresolved),'Concurrent namespace initialization leaked a bare exception before an attributed intent or explicit unresolved state'


@pytest.mark.parametrize('slot',[179,180,181])
def test_F05_F06_invalid_and_missing_slots_do_not_extend_cap(lab,request,slot):
    pred=decision(lab);out=endpoint(lab);edit=revised(lab,out,'invalid_before_cap',lambda r:r['rows'][6]['basis'].update(basis='CORRECTED'))
    lab.a.review_inputs(lab.cal,edit);month=pd.Period('2026-11',freq='M')+(slot-1)
    lab.clock.value=instant(str(month.start_time.date())+'T00:30:00+05:30');lab.a.checkpoint()
    current=lab.a.evaluate();note(request,slot=slot,accounting=current['slot_accounting'],frozen=current['frozen_primary'])
    assert current['scheduled_month_slots']==min(slot,180)
    assert (current['frozen_primary'] is not None)==(slot==181)
    if slot==181:assert current['frozen_primary']['exclusions'][0]['prediction_hash']==pred['record_hash']


def test_F06_failed_freeze_retries_once_and_post_freeze_correction_does_not_reopen(lab,request):
    lab.a.checkpoint();db=Path(lab.a.config['ledger']);lab.clock.value=instant('2043-01-01T00:00:00Z')
    # Trigger and all writes affect this new scratch DB only.
    with sqlite3.connect(db) as c:c.execute("CREATE TRIGGER fail_terminal BEFORE INSERT ON events WHEN NEW.kind='B493_TERMINAL' BEGIN SELECT RAISE(ABORT,'B496_TERMINAL_IO_FAULT'); END")
    with pytest.raises(PersistenceUnresolved):lab.a.checkpoint()
    with sqlite3.connect(db) as c:c.execute('DROP TRIGGER fail_terminal')
    lab.a.checkpoint();first=copy.deepcopy(lab.a.evaluate()['frozen_primary']);lab.a.checkpoint()
    assert first==lab.a.evaluate()['frozen_primary']
    note(request,terminal_count=sum(e['kind']=='B493_TERMINAL' for e in lab.a._own()),stopped=lab.a.evaluate()['collection_stopped'])
    assert sum(e['kind']=='B493_TERMINAL' for e in lab.a._own())==1


def test_F06_matured_terminal_remains_immutable_after_correction(lab,request):
    pred=decision(lab);out=endpoint(lab);lab.a.outcome(pred['record_hash'],lab.cal,out)
    lab.clock.value=instant('2043-01-01T00:00:00Z');lab.a.checkpoint();frozen=copy.deepcopy(lab.a.evaluate()['frozen_primary'])
    edit=revised(lab,out,'post_terminal_correction',lambda r:r['rows'][9]['identity'].update(evidence_revision='CORRECTED_OFFICIAL_ASSERTION'))
    lab.a.review_inputs(lab.cal,edit);state=lab.a.evaluate()
    note(request,snapshot_same=state['frozen_primary']==frozen,status=state['status'],collection_stopped=state['collection_stopped'])
    assert state['frozen_primary']==frozen and state['collection_stopped'] and state['formal_inference'] is None and 'REVIEW' in state['status']


def test_F06_first126_membership_is_latched_from_original_prefix(lab,request):
    # Pure synthetic event structures test lifecycle math,not acquired history.
    events=[];ph=sha(lab.p)
    for i,month in enumerate(pd.period_range('2030-01',periods=126,freq='M')):
        signal=str(month.start_time.date());pred='B496_SYNTHETIC_PRED_'+str(i)
        events.append(dict(kind='B491_PREDICTION',record_hash=pred,payload=dict(protocol_hash=ph,signal_session=signal)))
        events.append(dict(kind='B491_OUTCOME',record_hash='B496_SYNTHETIC_OUT_'+str(i),payload=dict(protocol_hash=ph,prediction_hash=pred,
            metrics=dict(n=40,ridge=.06+math.sin(i)*.01,momentum=.02,delta_ic=.04+math.sin(i)*.01),pending={},status='MATURED')))
    first=terminal_payload(events,'2030-01-01',now='2041-01-01T00:00:00Z')
    events.append(dict(kind='B493_INVALIDATION',record_hash='B496_LATE_CORRECTION',payload=dict(protocol_hash=ph,prediction_hash='B496_SYNTHETIC_PRED_0')))
    later=terminal_payload(events,'2030-01-01',now='2041-01-01T00:00:00Z')
    note(request,count=len(first['membership']),stopping_reason=first['stopping_reason'],unchanged=later==first)
    assert len(first['membership'])==126 and later==first


@pytest.mark.parametrize('fault',['missing_January','special_removed','deadline_changed'])
def test_F03_calendar_gaps_and_special_session_damage_reject(lab,request,fault):
    cal=copy.deepcopy(lab.cal)
    if fault=='missing_January':
        cal['reviewed_at']='2026-11-30T17:00:00+05:30'
        with pytest.raises(ValueError,match='DEADLINE_CALENDAR_COVERAGE_MISSING'):window(cal,'2026-12-01',now='2026-11-30T19:00:00+05:30')
    else:
        if fault=='special_removed':cal['sessions']=[r for r in cal['sessions'] if r['date']!='2026-11-08']
        else:next(r for r in cal['sessions'] if r['date']=='2026-12-07')['completion_barrier']='2026-12-07T15:30:00+05:30'
        with pytest.raises(ValueError):window(cal,'2026-11-02',now=lab.clock.value)
    note(request,fault=fault,rejected=True)


@pytest.mark.parametrize('target',['research/safety_b495/finality.py','research/safety_b495/commit.py','research/safety_b495/operations.py','research/prospective_b45/data.py'])
def test_F07_new_and_transitive_dependency_tampering_rejects(lab,monkeypatch,request,target):
    tree=lab.root/'COPIED_RUNTIME';tree.mkdir()
    for name in lab.p['processing']['code_hashes']|lab.p['processing']['data_hashes']:
        dest=tree/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,dest)
    binding.closure();monkeypatch.setattr(binding,'ROOT',tree);monkeypatch.setattr(binding,'PARENT',tree/'outputs/b4_9_3/v1/candidate_protocol_revision5.json')
    binding.validate(lab.p,sha(lab.p));p=tree/target;p.write_text(p.read_text()+'\n# B496_COPY_ONLY\n')
    with pytest.raises(ValueError,match='DEPENDENCY_HASH_CHANGED'):binding.validate(lab.p,sha(lab.p))
    note(request,target=target,original_hash_unchanged=h(ROOT/target)==lab.p['processing']['code_hashes'][target])


def test_F07_missing_pin_and_library_version_changes_reject(lab,request):
    omitted=copy.deepcopy(lab.p);omitted['processing']['code_hashes'].pop('research/safety_b495/operations.py')
    with pytest.raises(ValueError,match='CLOSURE_CHANGED'):binding.validate(omitted,sha(omitted))
    changed=copy.deepcopy(lab.p);changed['processing']['library_versions']['numpy']='B496_TAMPER'
    with pytest.raises(ValueError,match='LIBRARY_VERSION_CHANGED'):binding.validate(changed,sha(changed))
    note(request,omitted_pin_rejected=True,library_version_rejected=True)
