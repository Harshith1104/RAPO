"""Candidate7 exact B496 counterexamples and distinct bounded regressions.

Original sources/assertions stay unchanged;only isolated module aliases select
the new class/binding. All deliberate writes are fused to pytest scratch paths.
"""
import copy
import importlib.util
import json
import sqlite3
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import pytest
from research.prospective_b45.ledger import Ledger as OriginalLedger,instant,sha
from research.safety_stabilization.adapter import SafetyRecorder
from research.safety_stabilization.storage import Ledger
from research.safety_stabilization import binding
from research.safety_b495.operations import AuditRejection,PersistenceUnresolved

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('_STABILIZATION_B496_UNCHANGED',ROOT/'tests/test_adversarial_b496.py')
old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
old.SafetyRecorder=SafetyRecorder;old.binding=binding
old.original.SafetyRecorder=SafetyRecorder;old.original.source=old.source
lab=old.lab;scratch_only=old.scratch_only
read=old.read;put=old.put;ref=old.ref;decision=old.decision;endpoint=old.endpoint;revised=old.revised

@pytest.fixture(scope='session')
def protocol():
    p=binding.OUT/'candidate_protocol_revision7.json'
    value=binding.read(p) if p.exists() else binding.candidate();binding.validate(value,sha(value));return value

# Exact unedited assertion functions,including all6counterexamples.
test_A1_late_history=old.test_F01_review_must_follow_all_consumed_observations
test_A2_mixed_action_gap=old.test_F02_positive_action_not_erased_by_other_unsupported_action_and_gap
test_A3_batch_invalidation=old.test_F01_F02_batch_retry_does_not_represent_invalidated_metrics_as_current
test_A4_intent_ack=old.test_F04_intent_ack_loss_must_not_claim_intent_absent
test_A5_namespace_race=old.test_F04_namespace_initialization_race_is_explicitly_unresolved

# Existing exact regression assertions retain frozen definitions.
test_F01_original=old.test_original_F01
test_F02_original=old.test_original_F02
test_F04_original=old.test_original_F04
test_F06_original=old.test_original_F06
test_positive_control=old.test_original_replay_helpers_have_consistent_prices_and_no_prior_invalidation
test_F01_times=old.test_F01_equal_before_missing_and_naive_timestamps
test_F02_scope=old.test_F02_effective_boundaries_and_unrelated_scope
test_F02_restart=old.test_F02_known_correction_survives_restart_and_reverse_clean_review
test_F04_storage=old.test_F04_storage_faults_never_claim_false_durable_success
test_F04_lock=old.test_F04_under_lock_source_change_records_rejection
test_F04_duplicates=old.test_F04_concurrent_duplicate_and_OFF_rejection_isolation
test_F03_calendar=old.test_F03_calendar_gaps_and_special_session_damage_reject
test_F05_F06_cap=old.test_F05_F06_invalid_and_missing_slots_do_not_extend_cap
test_F06_freeze_retry=old.test_F06_failed_freeze_retries_once_and_post_freeze_correction_does_not_reopen
test_F06_correction=old.test_F06_matured_terminal_remains_immutable_after_correction
test_F06_prefix=old.test_F06_first126_membership_is_latched_from_original_prefix
test_F07_pins=old.test_F07_missing_pin_and_library_version_changes_reject

# Preserve the independently added same-clock price-revision rejection while
# allowing only a frozen-deadline pending->censored disposition transition.
spec5=importlib.util.spec_from_file_location('_STABILIZATION_B495_REFERENCE',ROOT/'tests/test_safety_b495.py')
prior=importlib.util.module_from_spec(spec5);spec5.loader.exec_module(prior)
prior.decision=old.decision;prior.endpoint=old.endpoint
test_F01_same_clock_price_changes_still_reject=prior.test_F01_old_or_ambiguous_finality_cannot_supersede_current_labels


@pytest.mark.parametrize('target',['research/safety_stabilization/finality.py','research/safety_stabilization/adapter.py','research/safety_stabilization/storage.py','research/prospective_b45/data.py'])
def test_F07_actual_new_and_transitive_code_tampering(lab,monkeypatch,request,target):
    tree=lab.root/'COPIED_RUNTIME';tree.mkdir()
    for name in lab.p['processing']['code_hashes']|lab.p['processing']['data_hashes']:
        dest=tree/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,dest)
    binding.closure();monkeypatch.setattr(binding,'ROOT',tree);monkeypatch.setattr(binding,'PARENT',tree/'outputs/b4_9_5/v1/candidate_protocol_revision6.json')
    binding.validate(lab.p,sha(lab.p));p=tree/target;p.write_text(p.read_text()+'\n# NEW_COPY_TAMPER\n')
    with pytest.raises(ValueError,match='DEPENDENCY_HASH_CHANGED'):binding.validate(lab.p,sha(lab.p))
    assert old.h(ROOT/target)==lab.p['processing']['code_hashes'][target]


def test_routing_candidate7_and_exact_scientific_preservation(lab):
    p=decision(lab)
    assert type(lab.a).__module__=='research.safety_stabilization.adapter' and p['payload']['protocol_revision']==7
    parent=read(binding.PARENT)
    assert all(lab.p[k]==parent[k] for k in binding.SCIENCE)
    assert lab.p['safety_candidate']['registered'] is lab.p['safety_candidate']['approved'] is False


@pytest.mark.parametrize('late,equal',[(False,False),(True,True)])
def test_A1_exact_endorsement_bound_and_valid_late_review(lab,late,equal):
    bundle=old.split_late_history(lab,lab.start)
    new=revised(lab,bundle,'endorsed_history',lambda r:r.update(reviewed_at='2026-10-30T17:10:07+05:30' if equal else '2026-10-30T17:11:00+05:30'))
    value=lab.a.record(lab.cal,new,'2026-11-02')
    assert value['kind']=='B491_PREDICTION'
    assert instant(value['payload']['finality']['source_observed_at'])<=instant(value['payload']['finality']['reviewed_at'])


def test_A1_lookback_ignores_unconsumed_ancient_receipts(lab):
    # A later observation entirely BEFORE the consumed190close scope is not an
    # endorsement dependency. Replace one split-history payload with that slice.
    bundle=old.split_late_history(lab,lab.start);m=read(bundle);item=m['series'][0]
    dates=[r['date'] for r in lab.cal['sessions'] if r['date']<='2026-10-30'];first=dates[-190]
    # Restore ordinary full history receipts as the main pair.
    original=read(lab.start)['series'][0];item['receipts']=original['receipts']
    for i,value in enumerate(item['history_receipts']):
        meta=read(value['file']);body=read(meta['payload_file']);body['data']['candles']=[v for v in body['data']['candles'] if v[0][:10]<first]
        f=put(lab.root/f'ancient{i}.payload.json',body);meta.update(payload_file=str(f),payload_sha256=old.h(f))
        item['history_receipts'][i]=ref(put(lab.root/f'ancient{i}.receipt.json',meta))
    bundle=put(lab.root/'ancient_snapshot.json',m)
    assert lab.a.record(lab.cal,bundle,'2026-11-02')['kind']=='B491_PREDICTION'


@pytest.mark.parametrize('action',['Dividend','Split','Bonus','Rights','Demerger'])
def test_A2_each_positive_fact_survives_unknown_companion_and_partial_export(lab,action):
    pred=decision(lab);out=endpoint(lab)
    def change(r):
        r['rows'][0]['actions'].update(export_complete=False,events=[dict(event_type=action,ex_date='2026-09-15'),dict(event_type='Unknown',ex_date='2026-09-16')])
    q=revised(lab,out,'positive_'+action,change);m=read(q);m['series'][0]['receipts']=[];q=put(lab.root/('missing_'+action+'.json'),m)
    value=lab.a.review_inputs(lab.cal,q)[pred['record_hash']]
    assert value['changed'] and value['incomplete'] and value['known_corrections']
    restart=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value);restart.review_inputs(lab.cal,out)
    assert pred['record_hash'] in restart.evaluate(lab.cal)['invalidated_predictions']


def test_A3_cache_interleaving_invalidation_and_restart_cannot_return_old_metrics(lab,monkeypatch):
    pred=decision(lab);out=endpoint(lab);lab.a.mature_due(lab.cal,out);lab.a.mature_due(lab.cal,out)
    edit=revised(lab,out,'raced_basis',lambda r:r['rows'][3]['basis'].update(unit='CORRECTED'))
    original=lab.a._run;done=[False]
    def interleaved(phase,*a,**kw):
        if phase=='MATURATION_BATCH' and not done[0]:
            done[0]=True;lab.a.review_inputs(lab.cal,edit)
        return original(phase,*a,**kw)
    monkeypatch.setattr(lab.a,'_run',interleaved)
    values=lab.a.mature_due(lab.cal,out)
    assert not any(v.get('payload',{}).get('metrics') for v in values)
    restart=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value)
    assert not any(v.get('payload',{}).get('metrics') for v in restart.mature_due(lab.cal,out))


def test_A3_cached_batch_detects_unavailable_nested_source(lab):
    pred=decision(lab);out=endpoint(lab);lab.a.mature_due(lab.cal,out);lab.a.mature_due(lab.cal,out)
    meta=read(read(out)['series'][0]['receipts'][0]['file']);Path(meta['payload_file']).unlink()
    values=lab.a.mature_due(lab.cal,out)
    assert not any(v.get('payload',{}).get('metrics') for v in values)


@pytest.mark.parametrize('initial_source',['snapshot','payload'])
def test_A3_prediction_only_source_change_invalidates_cached_summary(lab,initial_source):
    pred=decision(lab);out=endpoint(lab);lab.a.mature_due(lab.cal,out);lab.a.mature_due(lab.cal,out)
    path=lab.start
    if initial_source=='payload':path=Path(read(read(lab.start)['series'][0]['receipts'][0]['file'])['payload_file'])
    with path.open('a') as f:f.write('\n')
    result=lab.a.mature_due(lab.cal,out)
    assert not any(q.get('payload',{}).get('metrics') for q in result)
    assert lab.a.evaluate(lab.cal)['mean_delta_ic'] is None


def test_A3_pending_batch_cache_expires_at_frozen_censor_deadline(lab):
    pred=decision(lab);out=endpoint(lab);m=read(out);symbol=pred['payload']['eligible'][0]
    item=next(q for q in m['series'] if q['symbol']==symbol)
    for i,value in enumerate(item['receipts']):
        meta=read(value['file']);raw=read(meta['payload_file']);raw['data']['candles']=[v for v in raw['data']['candles'] if v[0][:10]!='2026-11-30']
        f=put(lab.root/f'no_endpoint{i}.json',raw);meta.update(payload_file=str(f),payload_sha256=old.h(f));item['receipts'][i]=ref(put(lab.root/f'no_endpoint_receipt{i}.json',meta))
    missing=put(lab.root/'pending_endpoint_snapshot.json',m)
    one=lab.a.mature_due(lab.cal,missing);two=lab.a.mature_due(lab.cal,missing)
    assert symbol in one[0]['payload']['pending'] and symbol in two[0]['payload']['pending']
    lab.clock.value=instant('2026-12-08T10:00:00+05:30')
    later=lab.a.mature_due(lab.cal,missing)
    assert not later[0]['payload']['pending'] and symbol in later[0]['payload']['censored']


def test_A3_unavailable_cached_current_view_is_explicitly_unresolved(lab,monkeypatch):
    decision(lab);out=endpoint(lab);lab.a.mature_due(lab.cal,out);lab.a.mature_due(lab.cal,out)
    original=lab.a._completed
    def unavailable(events,operation):
        value=original(events,operation)
        if value and operation['phase']=='MATURATION_BATCH':
            monkeypatch.setattr(lab.a,'_own',lambda:(_ for _ in ()).throw(sqlite3.OperationalError('CURRENT_VIEW_UNAVAILABLE')))
        return value
    monkeypatch.setattr(lab.a,'_completed',unavailable)
    with pytest.raises(PersistenceUnresolved,match='CURRENT_BATCH_READ_UNAVAILABLE'):lab.a.mature_due(lab.cal,out)


def test_A4_unreadable_ack_recovery_is_unknown_not_false_or_success(lab,monkeypatch):
    original=lab.a._write
    def lost(kind,*a,**kw):
        result=original(kind,*a,**kw)
        if kind=='B495_ATTEMPT':
            monkeypatch.setattr(lab.a,'_own',lambda:(_ for _ in ()).throw(sqlite3.OperationalError('READ_UNAVAILABLE')))
            raise OSError('ACK_LOSS')
        return result
    monkeypatch.setattr(lab.a,'_write',lost)
    with pytest.raises(PersistenceUnresolved) as err:decision(lab)
    assert err.value.intent_persisted is None and not err.value.business_success_claimed


def test_A4_before_intent_permission_failure_reports_verified_absence(lab,monkeypatch):
    monkeypatch.setattr(lab.a,'_write',lambda *a,**kw:(_ for _ in ()).throw(PermissionError('SCRATCH_PERMISSION_ERROR')))
    with pytest.raises(PersistenceUnresolved) as err:decision(lab)
    assert err.value.intent_persisted is False and not err.value.durable


def test_A5_atomic_namespace_crash_rolls_back_all_schema(lab,monkeypatch):
    original=OriginalLedger.connect;stopped=[False]
    class Proxy:
        def __init__(self,c):self.c=c
        def __getattr__(self,n):return getattr(self.c,n)
        def execute(self,sql,*a,**kw):
            if sql.startswith('INSERT OR IGNORE INTO namespace') and not stopped[0]:stopped[0]=True;raise SystemExit('CRASH_BEFORE_NAMESPACE')
            return self.c.execute(sql,*a,**kw)
    monkeypatch.setattr(OriginalLedger,'connect',lambda obj:Proxy(original(obj)))
    with pytest.raises(SystemExit):decision(lab)
    with sqlite3.connect(lab.a.config['ledger']) as c:assert not list(c.execute("SELECT name FROM sqlite_master WHERE type='table'"))
    monkeypatch.setattr(OriginalLedger,'connect',original)
    # Empty-file rollback is recoverable by the initializer;reader reports its
    # incomplete availability explicitly,not a fabricated scientific receipt.
    with pytest.raises(PersistenceUnresolved):decision(lab)
    Ledger(lab.a.config['ledger'],test=True,now=lambda:lab.clock.value,binding=lab.a.config)
    assert decision(lab)['kind']=='B491_PREDICTION'


def test_A5_conflicting_initial_bindings_cannot_share_namespace(lab):
    path=lab.root/'CONFLICTING_SCRATCH.sqlite3';barrier=Barrier(2)
    c=copy.deepcopy(lab.a.config);c['processing_hash']='0'*64
    def initialize(config):
        barrier.wait()
        try:Ledger(path,test=True,now=lambda:lab.clock.value,binding=config);return 'INITIALIZED'
        except ValueError as ex:return str(ex)
    with ThreadPoolExecutor(2) as pool:values=list(pool.map(initialize,[lab.a.config,c]))
    assert values.count('INITIALIZED')==1 and values.count('INITIAL_PROCESSING_BINDING_CONFLICT')==1


def test_A5_partial_store_does_not_get_silently_migrated(lab):
    path=lab.root/'PARTIAL.sqlite3'
    with sqlite3.connect(path) as c:c.execute('CREATE TABLE namespace(id INTEGER PRIMARY KEY,kind TEXT)')
    with pytest.raises(ValueError,match='PARTIAL'):Ledger(path,test=True,now=lambda:lab.clock.value,binding=lab.a.config)
    with sqlite3.connect(path) as c:assert {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}=={'namespace'}


def test_A5_independent_process_initialization_and_duplicate_decision(lab):
    config=lab.a.config;cfg=lab.a.path;cal=put(lab.root/'process_calendar.json',lab.cal)
    program='''import json,sys\nfrom pathlib import Path\nfrom research.prospective_b45.ledger import Ledger,instant\nfrom research.safety_stabilization.adapter import SafetyRecorder\nroot=Path(sys.argv[1]);original=Ledger.connect\ndef fused(obj):\n assert obj.path.resolve().is_relative_to(root.resolve())\n return original(obj)\nLedger.connect=fused\na=SafetyRecorder(sys.argv[2],qa=True,now=lambda:instant('2026-11-01T10:00:00+05:30'))\ntry:\n r=a.record(json.loads(Path(sys.argv[3]).read_text()),sys.argv[4],'2026-11-02');print(json.dumps(dict(kind=r.get('kind'),hash=r.get('record_hash'))))\nexcept Exception as ex:\n print(json.dumps(dict(error=type(ex).__name__,unresolved=getattr(ex,'audit_state',None))))'''
    args=[sys.executable,'-c',program,str(lab.root),str(cfg),str(cal),str(lab.start)]
    children=[subprocess.Popen(args,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
    values=[]
    for child in children:
        stdout,stderr=child.communicate(timeout=45);assert child.returncode==0,stderr;values.append(json.loads(stdout))
    assert any(v.get('kind')=='B491_PREDICTION' for v in values)
    assert all(v.get('kind')=='B491_PREDICTION' or v.get('unresolved')=='UNRESOLVED_REQUIRES_EXPLICIT_RECOVERY' for v in values)
    assert len([e for e in lab.a._own() if e['kind']=='B491_PREDICTION'])==1

