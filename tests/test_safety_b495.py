"""B495 repaired-path tests,including exact unedited B494 adversaries.

The prior test module is loaded under a NEW module identity; its source and its
normal production binding are not modified. Only this isolated replay selects
the new candidate. The original test file still tests candidate5 in full-suite.
"""
import copy
import importlib.util
import json
import sqlite3
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
import pandas as pd

from research.safety_b495.adapter import SafetyRecorder
from research.safety_b495 import binding
from research.safety_b495.operations import PersistenceUnresolved,AuditRejection
from research.safety_b495.lifecycle import terminal_payload
from research.prospective_b45.ledger import Ledger,instant,sha

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('_B495_UNMODIFIED_AUDIT_REPLAY',ROOT/'tests/test_adversarial_b494.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
audit.SafetyRecorder=SafetyRecorder
lab=audit.lab
scratch_writer_fuse=audit.scratch_writer_fuse
read=audit.read;put=audit.put;ref=audit.ref;h=audit.h;endpoint=audit.endpoint;decision=audit.decision;reviewed_copy=audit.reviewed_copy


@pytest.fixture(scope='session')
def protocol():
    f=binding.OUT/'candidate_protocol_revision6.json';p=binding.read(f) if f.exists() else binding.candidate()
    binding.validate(p,sha(p));return p


# Exact original failing functions and parameter marks,not rewritten assertions.
test_replay_F01=audit.test_F01_final_source_review_cannot_predate_the_source_session
test_replay_F02=audit.test_F02_known_correction_cannot_be_suppressed_by_missing_dependency
test_replay_F04=audit.test_F04_source_rejection_just_before_commit_must_leave_durable_reason
test_replay_F06=audit.test_F06_cap_must_freeze_an_invalidated_prediction_without_an_outcome
# Previously independently closed invariants are preserved through the layer.
test_regression_F03_damage=audit.test_F03_only_deadline_dependency_damage_still_blocks
test_regression_F03_dates=audit.test_F03_independent_session_index_and_actual_December_counterexample
test_regression_F05_counts=audit.test_F05_independent_month_counter_with_missed_and_duplicate_attempts
test_regression_F05_inclusive=audit.test_F05_slot180_opening_is_inclusive_and_not_reopened


def test_positive_and_idempotent_receipt(lab):
    pred=decision(lab);assert decision(lab)['record_hash']==pred['record_hash']
    out=endpoint(lab);event=lab.a.outcome(pred['record_hash'],lab.cal,out)
    assert event['payload']['metrics']['n']==40
    assert lab.a.outcome(pred['record_hash'],lab.cal,out)['record_hash']==event['record_hash']
    assert lab.a.evaluate(lab.cal)['matched_months']==1
    assert set(pred['payload']['top10_targets'].values())=={.09,.1}


def test_F01_same_day_review_before_second_observation_rejected(lab):
    pred=decision(lab);out=endpoint(lab)
    late=reviewed_copy(lab,out,'before_second',lambda r:r.update(reviewed_at='2026-11-30T16:47:03+05:30'))
    value=lab.a.outcome(pred['record_hash'],lab.cal,late)
    assert value['status']=='ASSESSMENT_REJECTED' and value['metrics'] is None
    assert not any(e['kind']=='B491_OUTCOME' for e in lab.a._own())


@pytest.mark.parametrize('fault',['source_change','fingerprint','ledger_invalidation'])
def test_F01_outcome_commit_rechecks_dependencies(lab,monkeypatch,fault):
    pred=decision(lab);out=endpoint(lab);original=lab.a._write
    def intercepted(kind,key,data,**kwargs):
        if kind=='B491_OUTCOME':
            if fault=='source_change':
                with out.open('a') as f:f.write('\n')
            if fault=='fingerprint':data=copy.deepcopy(data);data['finality']['fingerprint']='0'*64
            if fault=='ledger_invalidation':
                original('B493_INVALIDATION','SYNTHETIC_INTERLEAVED_INVALIDATION',dict(prediction_hash=pred['record_hash'],reason='SYNTHETIC_NEW_KNOWN_CORRECTION'),calendar=lab.cal)
        return original(kind,key,data,**kwargs)
    monkeypatch.setattr(lab.a,'_write',intercepted)
    with pytest.raises(AuditRejection):lab.a.outcome(pred['record_hash'],lab.cal,out)
    assert not any(e['kind']=='B491_OUTCOME' for e in lab.a._own())
    assert any(e['kind']=='B493_ASSESSMENT_REJECTED' for e in lab.a._own())


def test_F01_cached_result_not_promoted_after_nested_source_change(lab):
    pred=decision(lab);out=endpoint(lab);lab.a.outcome(pred['record_hash'],lab.cal,out)
    meta=read(read(out)['series'][0]['receipts'][0]['file']);raw=Path(meta['payload_file'])
    with raw.open('a') as f:f.write('\n')
    value=lab.a.outcome(pred['record_hash'],lab.cal,out)
    assert value.get('status')=='ASSESSMENT_REJECTED' or value.get('payload',{}).get('metrics') is None
    assert lab.a.evaluate(lab.cal)['mean_delta_ic'] is None


@pytest.mark.parametrize('kind',['identity','basis'])
def test_F02_semantic_correction_and_unrelated_gap_always_invalidate(lab,kind):
    pred=decision(lab);out=endpoint(lab);lab.a.outcome(pred['record_hash'],lab.cal,out)
    new=reviewed_copy(lab,out,'semantic_'+kind,lambda r:r['rows'][0][kind].update(evidence_revision='SOURCE_CONFIRMED_CORRECTION_V2'))
    m=read(new);m['series'][4]['receipts']=[];gapped=lab.root/('gapped_'+kind+'.json');put(gapped,m)
    assessed=lab.a.review_inputs(lab.cal,gapped)[pred['record_hash']]
    assert assessed['known_corrections'] and assessed['unknown_components']
    assert assessed['state']=='KNOWN_CORRECTION_WITH_UNKNOWN_COMPONENTS'
    assert lab.a.evaluate(lab.cal)['matched_months']==0


def test_F02_partial_export_cannot_erase_known_correction(lab):
    pred=decision(lab);out=endpoint(lab)
    corrected=reviewed_copy(lab,out,'positive_partial',lambda r:(r['rows'][0]['actions'].update(export_complete=False),r['rows'][0]['actions']['events'].append(dict(event_type='Dividend',ex_date='2026-09-15'))))
    first=lab.a.review_inputs(lab.cal,corrected)[pred['record_hash']]
    assert first['known_corrections'] and first['unknown_components']
    incomplete=reviewed_copy(lab,out,'empty_incomplete',lambda r:r['rows'][0]['actions'].update(events=[],export_complete=False))
    second=lab.a.review_inputs(lab.cal,incomplete)[pred['record_hash']]
    assert second['state']=='UNKNOWN_OR_INCOMPLETE'
    assert pred['record_hash'] in lab.a.evaluate(lab.cal)['invalidated_predictions']


def test_F02_unrelated_future_action_and_excluded_symbol_preserve_scope(lab):
    pred=decision(lab);out=endpoint(lab)
    new=reviewed_copy(lab,out,'future_only',lambda r:r['rows'][0]['actions']['events'].append(dict(event_type='Dividend',ex_date='2026-12-31')))
    value=lab.a.review_inputs(lab.cal,new)[pred['record_hash']]
    assert value['state']=='VERIFIED_NO_RELEVANT_CHANGE'
    assert not lab.a.evaluate(lab.cal)['invalidated_predictions']


def test_F04_unavailable_initial_storage_does_not_claim_durability(lab,monkeypatch):
    original=Ledger.connect
    def unavailable(*args,**kwargs):raise sqlite3.OperationalError('SYNTHETIC_DISK_UNAVAILABLE')
    monkeypatch.setattr(Ledger,'connect',unavailable)
    with pytest.raises(PersistenceUnresolved) as error:decision(lab)
    assert not error.value.durable and not error.value.intent_persisted
    monkeypatch.setattr(Ledger,'connect',original)
    assert not lab.a._own()
    assert decision(lab)['kind']=='B491_PREDICTION'


def test_F04_crash_during_business_insert_leaves_intent_for_restart(lab):
    l=Ledger(lab.a.config['ledger'],test=True,now=lambda:lab.clock.value)
    with l.connect() as c:c.execute("CREATE TRIGGER audit_business_failure BEFORE INSERT ON events WHEN NEW.kind IN ('B491_PREDICTION','B493_ABSTENTION') BEGIN SELECT RAISE(ABORT,'SYNTHETIC_STORAGE_FAILURE'); END")
    with pytest.raises(PersistenceUnresolved) as error:decision(lab)
    assert error.value.intent_persisted and not error.value.durable
    assert any(e['kind']=='B495_ATTEMPT' for e in lab.a._own())
    assert not any(e['kind'] in ['B491_PREDICTION','B495_ATTEMPT_RESULT'] for e in lab.a._own())
    with l.connect() as c:c.execute('DROP TRIGGER audit_business_failure')
    restart=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value)
    assert restart.record(lab.cal,lab.start,'2026-11-02')['kind']=='B491_PREDICTION'
    assert len([e for e in restart._own() if e['kind']=='B491_PREDICTION'])==1


def test_F04_revocation_never_bypassed_to_log_failure(lab,monkeypatch):
    original=lab.a.preflight
    def revoked(*args,**kwargs):
        value=original(*args,**kwargs);cfg=read(lab.a.path);cfg['mode']='OFF';cfg['paused']=True
        Path(lab.a.path).write_text(json.dumps(cfg));return value
    monkeypatch.setattr(lab.a,'preflight',revoked)
    with pytest.raises(PersistenceUnresolved) as error:decision(lab)
    assert error.value.intent_persisted
    assert not any(e['kind'] in ['B491_PREDICTION','B493_ABSTENTION'] for e in lab.a._own())


def test_F04_lost_ack_recovers_committed_subject_exactly(lab,monkeypatch):
    original=lab.a._write
    def lost(kind,*args,**kwargs):
        value=original(kind,*args,**kwargs)
        if kind=='B491_PREDICTION':raise OSError('SYNTHETIC_ACK_LOST')
        return value
    monkeypatch.setattr(lab.a,'_write',lost)
    value=decision(lab)
    assert value['kind']=='B491_PREDICTION'
    assert len([e for e in lab.a._own() if e['kind']=='B491_PREDICTION'])==1
    assert decision(lab)['record_hash']==value['record_hash']


@pytest.mark.parametrize('slot',[179,180,181])
def test_F06_invalidated_exclusion_at_cap_is_not_a_fake_outcome(lab,slot):
    pred=decision(lab);out=endpoint(lab)
    correction=reviewed_copy(lab,out,'cap_correction',lambda r:r['rows'][0]['basis'].update(evidence_revision='KNOWN_NEW_UNIT_PROOF'))
    lab.a.review_inputs(lab.cal,correction)
    month=pd.Period('2026-11',freq='M')+slot-1;lab.clock.value=instant(str(month.start_time.date())+'T00:00:00+05:30')
    lab.a.checkpoint();event=next((e for e in lab.a._own() if e['kind']=='B493_TERMINAL'),None)
    if slot<=180:assert event is None
    else:
        assert event['payload']['statistics']['matched_months']==0
        assert event['payload']['exclusions'][0]['prediction_hash']==pred['record_hash']
        assert not event['payload']['membership']
    assert not any(e['kind']=='B491_OUTCOME' for e in lab.a._own())


def test_F06_freeze_failure_rolls_back_marker_then_retries_without_rescue(lab):
    pred=decision(lab);out=endpoint(lab)
    correction=reviewed_copy(lab,out,'freeze_correction',lambda r:r['rows'][0]['actions']['events'].append(dict(event_type='Dividend',ex_date='2026-09-15')))
    lab.a.review_inputs(lab.cal,correction);lab.clock.value=instant('2042-01-01T00:00:00Z')
    l=Ledger(lab.a.config['ledger'],test=True,now=lambda:lab.clock.value)
    with l.connect() as c:c.execute("CREATE TRIGGER audit_freeze_failure BEFORE INSERT ON events WHEN NEW.kind='B493_TERMINAL' BEGIN SELECT RAISE(ABORT,'SYNTHETIC_FREEZE_FAILURE'); END")
    with pytest.raises(PersistenceUnresolved):lab.a.checkpoint()
    assert not any(e['kind']=='B493_TERMINAL' for e in lab.a._own())
    with l.connect() as c:c.execute('DROP TRIGGER audit_freeze_failure')
    lab.a.checkpoint();frozen=copy.deepcopy(lab.a.evaluate()['frozen_primary'])
    lab.a.checkpoint();assert lab.a.evaluate()['frozen_primary']==frozen


def test_F07_new_transitive_dependency_pin_tamper_rejected(protocol,monkeypatch):
    original=binding.digest;path=ROOT/'research/safety_b495/finality.py'
    monkeypatch.setattr(binding,'digest',lambda p:'0'*64 if Path(p)==path else original(p))
    with pytest.raises(ValueError,match='DEPENDENCY_HASH_CHANGED'):binding.validate(protocol,sha(protocol))


def test_OFF_does_not_create_even_an_operational_intent(lab):
    cfg=read(lab.a.path);cfg.update(mode='OFF',paused=True,design_approval=None,passive_approval=None,first_signal=None)
    Path(lab.a.path).write_text(json.dumps(cfg))
    with pytest.raises(PermissionError):decision(lab)
    assert not lab.a._own()


def test_F04_existing_unreadable_ledger_is_explicitly_unresolved(lab,monkeypatch):
    Ledger(lab.a.config['ledger'],test=True,now=lambda:lab.clock.value)
    original=Ledger.connect
    monkeypatch.setattr(Ledger,'connect',lambda *a,**k:(_ for _ in ()).throw(sqlite3.OperationalError('SYNTHETIC_BUSY')))
    with pytest.raises(PersistenceUnresolved) as error:decision(lab)
    assert error.value.intent_persisted is None and not error.value.business_success_claimed
    monkeypatch.setattr(Ledger,'connect',original)
    assert decision(lab)['kind']=='B491_PREDICTION'


def test_F04_pending_intent_counted_and_explicit_abandonment_not_backfill(lab):
    l=Ledger(lab.a.config['ledger'],test=True,now=lambda:lab.clock.value)
    with l.connect() as c:c.execute("CREATE TRIGGER durable_pending BEFORE INSERT ON events WHEN NEW.kind IN ('B491_PREDICTION','B493_ABSTENTION') BEGIN SELECT RAISE(ABORT,'SYNTHETIC_BUSY'); END")
    with pytest.raises(PersistenceUnresolved) as error:decision(lab)
    state=lab.a.evaluate(lab.cal)
    assert state['slot_accounting']['attempted_slots']==1 and state['pending_operational_attempts']
    with l.connect() as c:c.execute('DROP TRIGGER durable_pending')
    lab.clock.value=instant('2026-11-02T10:00:00+05:30')
    lab.a.resolve_failed_attempt(error.value.operation_id,'SYNTHETIC_OPERATOR_ABANDONMENT')
    assert not lab.a.evaluate(lab.cal)['pending_operational_attempts']
    assert not any(e['kind']=='B491_PREDICTION' for e in lab.a._own())


@pytest.mark.parametrize('malformed',[None,[],dict(review=None,series=None),dict(review=dict(file=False),series=[None,dict(receipts=None)])])
def test_F04_malformed_source_still_has_attributed_history(lab,malformed):
    bad=lab.root/'malformed_source.json';put(bad,malformed)
    value=lab.a.record(lab.cal,bad,'2026-11-02')
    assert value['status']=='ABSTAIN'
    assert any(e['kind']=='B495_ATTEMPT' for e in lab.a._own())
    assert any(e['kind']=='B493_ABSTENTION' for e in lab.a._own())


def test_F01_old_static_identity_metadata_does_not_invent_a_TTL(lab):
    pred=decision(lab);out=endpoint(lab)
    valid=reviewed_copy(lab,out,'static_identity',lambda r:[x['identity'].update(reviewed_at='2020-01-01T00:00:00Z') for x in r['rows']])
    result=lab.a.outcome(pred['record_hash'],lab.cal,valid)
    assert result['payload']['metrics']['n']==40


def test_F01_review_changed_while_waiting_to_append_is_rejected(lab,monkeypatch):
    pred=decision(lab);out=endpoint(lab);original=lab.a._write
    def raced(kind,key,data,**kwargs):
        if kind=='B491_OUTCOME':
            review=Path(read(out)['review']['file'])
            with review.open('a') as f:f.write('\n')
        return original(kind,key,data,**kwargs)
    monkeypatch.setattr(lab.a,'_write',raced)
    with pytest.raises(AuditRejection,match='SOURCE_CHANGED'):lab.a.outcome(pred['record_hash'],lab.cal,out)
    assert not any(e['kind']=='B491_OUTCOME' for e in lab.a._own())


def test_F02_known_fact_survives_later_clean_or_unknown_review(lab):
    pred=decision(lab);out=endpoint(lab)
    new=reviewed_copy(lab,out,'explicit_known',lambda r:r['rows'][5]['basis'].update(evidence_revision='CORRECTED'))
    lab.a.review_inputs(lab.cal,new)
    lab.a.review_inputs(lab.cal,out)
    assert pred['record_hash'] in lab.a.evaluate(lab.cal)['invalidated_predictions']
    with pytest.raises(AuditRejection,match='INVALIDATED_BEFORE_APPEND'):lab.a.outcome(pred['record_hash'],lab.cal,out)


def test_F04_maturation_batch_deadline_failure_logged(lab):
    pred=decision(lab);out=endpoint(lab)
    truncated=copy.deepcopy(lab.cal);truncated['sessions']=[r for r in truncated['sessions'] if r['date']<='2026-11-30']
    with pytest.raises(AuditRejection):lab.a.mature_due(truncated,out)
    assert any(e['kind']=='B493_ASSESSMENT_REJECTED' for e in lab.a._own())
    assert not any(e['kind']=='B491_OUTCOME' for e in lab.a._own())


def corrected_endpoint(lab,out,*,later):
    manifest=read(out);item=manifest['series'][0]
    oldmeta=read(item['receipts'][0]['file']);raw=read(oldmeta['payload_file'])
    raw['data']['candles'][-1][4]*=1.001
    path=lab.root/'corrected_endpoint_payload.json';put(path,raw)
    receipts=[]
    for i,oldref in enumerate(item['receipts']):
        meta=read(oldref['file']);meta['payload_file']=str(path);meta['payload_sha256']=h(path)
        if later:meta['retrieved_at']=f'2026-11-30T17:00:0{i*5}+05:30'
        file=lab.root/f'corrected_endpoint_receipt{i}.json';put(file,meta);receipts.append(ref(file))
    item['receipts']=receipts
    review=read(manifest['review']['file'])
    if later:review['reviewed_at']='2026-11-30T17:01:00+05:30'
    file=lab.root/'corrected_endpoint_review.json';put(file,review);manifest['review']=ref(file)
    result=lab.root/'corrected_endpoint_snapshot.json';put(result,manifest);return result


@pytest.mark.parametrize('later',[True,False])
def test_F01_old_or_ambiguous_finality_cannot_supersede_current_labels(lab,later):
    pred=decision(lab);out=endpoint(lab);old=lab.a.outcome(pred['record_hash'],lab.cal,out)
    new=corrected_endpoint(lab,out,later=later)
    if not later:
        with pytest.raises(AuditRejection,match='CONFLICTING_FINALITY'):lab.a.outcome(pred['record_hash'],lab.cal,new)
        assert len([e for e in lab.a._own() if e['kind']=='B491_OUTCOME'])==1
    else:
        revised=lab.a.outcome(pred['record_hash'],lab.cal,new);assert revised['record_hash']!=old['record_hash']
        with pytest.raises(AuditRejection,match='FINALITY_VERSION_REGRESSED'):lab.a.outcome(pred['record_hash'],lab.cal,out)
        assert [e for e in lab.a._own() if e['kind']=='B491_OUTCOME'][-1]['record_hash']==revised['record_hash']


def test_F04_unavailable_read_after_commit_reports_unknown_then_recovers(lab,monkeypatch):
    original_write=lab.a._write;original_connect=Ledger.connect
    def lost(kind,*args,**kwargs):
        result=original_write(kind,*args,**kwargs)
        if kind=='B491_PREDICTION':
            monkeypatch.setattr(Ledger,'connect',lambda *a,**k:(_ for _ in ()).throw(sqlite3.OperationalError('SYNTHETIC_READ_OUTAGE')))
            raise OSError('SYNTHETIC_ACK_LOST')
        return result
    monkeypatch.setattr(lab.a,'_write',lost)
    with pytest.raises(PersistenceUnresolved) as error:decision(lab)
    assert error.value.business_outcome=='UNKNOWN_UNTIL_READ_RECOVERY'
    monkeypatch.setattr(Ledger,'connect',original_connect);monkeypatch.setattr(lab.a,'_write',original_write)
    result=decision(lab);assert result['kind']=='B491_PREDICTION'
    assert len([e for e in lab.a._own() if e['kind']=='B491_PREDICTION'])==1


def test_F06_unsupported_calendar_cannot_close_last_slot_early(lab):
    month=pd.Period('2026-11',freq='M')+179;date=str(month.start_time.date())
    lab.clock.value=instant(date+'T08:00:00+05:30')
    untrusted=dict(sessions=[dict(date=date,start=date+'T07:00:00+05:30')],label='SYNTHETIC_UNSUPPORTED_NOT_EXCHANGE_EVIDENCE')
    lab.a.checkpoint(untrusted)
    assert not any(e['kind']=='B493_TERMINAL' for e in lab.a._own())


@pytest.mark.parametrize('path',['research/prospective_b45/data.py','research/safety_b495/dependencies.py'])
def test_F07_copied_runtime_source_change_rejected(lab,monkeypatch,path):
    tree=lab.root/'bound_runtime_copy';tree.mkdir()
    for name in lab.p['processing']['code_hashes']|lab.p['processing']['data_hashes']:
        target=tree/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,target)
    binding.closure();monkeypatch.setattr(binding,'ROOT',tree)
    monkeypatch.setattr(binding,'PARENT',tree/'outputs/b4_9_3/v1/candidate_protocol_revision5.json')
    binding.validate(lab.p,sha(lab.p))
    with (tree/path).open('a') as f:f.write('\n# SYNTHETIC_TAMPER_IN_COPY_ONLY\n')
    with pytest.raises(ValueError,match='DEPENDENCY_HASH_CHANGED'):binding.validate(lab.p,sha(lab.p))


def test_F06_invalidation_arriving_at_cap_freezes_atomically(lab):
    pred=decision(lab);out=endpoint(lab)
    correction=reviewed_copy(lab,out,'invalidation_at_cap',lambda r:r['rows'][1]['basis'].update(evidence_revision='CORRECTED_UNIT'))
    lab.clock.value=instant('2042-01-01T00:00:00Z')
    lab.a.review_inputs(lab.cal,correction)
    frozen=lab.a.evaluate()['frozen_primary']
    assert frozen['exclusions'][0]['prediction_hash']==pred['record_hash']
    assert not frozen['membership'] and frozen['statistics']['matched_months']==0
    assert not any(e['kind']=='B491_OUTCOME' for e in lab.a._own())


def test_F06_post_freeze_correction_cannot_mutate_original_primary(lab):
    pred=decision(lab);out=endpoint(lab);lab.a.outcome(pred['record_hash'],lab.cal,out)
    lab.clock.value=instant('2042-01-01T00:00:00Z');lab.a.checkpoint()
    frozen=copy.deepcopy(lab.a.evaluate()['frozen_primary'])
    correction=reviewed_copy(lab,out,'after_terminal',lambda r:r['rows'][2]['actions']['events'].append(dict(event_type='Dividend',ex_date='2026-09-15')))
    lab.a.review_inputs(lab.cal,correction)
    current=lab.a.evaluate();assert current['frozen_primary']==frozen and current['collection_stopped']
    assert 'REVIEW' in current['status'] and current['formal_inference'] is None
    assert len([e for e in lab.a._own() if e['kind']=='B493_TERMINAL'])==1


def test_F04_simultaneous_duplicate_attempts_commit_one_cross_section(lab):
    with ThreadPoolExecutor(2) as pool:values=list(pool.map(lambda _:decision(lab),range(2)))
    assert values[0]['record_hash']==values[1]['record_hash']
    assert len([e for e in lab.a._own() if e['kind']=='B491_PREDICTION'])==1


def test_F04_conflicting_retry_is_attributed_without_second_prediction(lab):
    pred=decision(lab)
    changed=reviewed_copy(lab,lab.start,'different_input_review',lambda r:r.update(reviewed_at='2026-10-30T16:49:00+05:30'))
    with pytest.raises(AuditRejection,match='DIFFERENT_INPUTS'):lab.a.record(lab.cal,changed,'2026-11-02')
    assert [e for e in lab.a._own() if e['kind']=='B491_PREDICTION']==[pred]
    assert any(e['kind']=='B493_ABSTENTION' for e in lab.a._own())


def test_F02_nonconsumed_symbol_correction_does_not_invalidate(lab):
    m=read(lab.start);review=Path(m['review']['file']);r=read(review)
    r['rows'][39]['identity']['supported']=False;review.write_text(json.dumps(r));m['review']=ref(review)
    lab.start.write_text(json.dumps(m))
    pred=decision(lab);assert pred['payload']['eligible_count']==39
    out=endpoint(lab)
    correction=reviewed_copy(lab,out,'nonconsumed_only',lambda x:x['rows'][39]['actions']['events'].append(dict(event_type='Dividend',ex_date='2026-09-15')))
    assessment=lab.a.review_inputs(lab.cal,correction)[pred['record_hash']]
    assert assessment['state']=='VERIFIED_NO_RELEVANT_CHANGE'
    assert not lab.a.evaluate(lab.cal)['invalidated_predictions']


def test_F04_process_interruption_after_intent_restarts_without_backfill(lab,monkeypatch):
    original=lab.a.preflight
    monkeypatch.setattr(lab.a,'preflight',lambda *a,**k:(_ for _ in ()).throw(SystemExit('SYNTHETIC_PROCESS_STOP')))
    with pytest.raises(SystemExit):decision(lab)
    assert lab.a.evaluate(lab.cal)['pending_operational_attempts']
    monkeypatch.setattr(lab.a,'preflight',original)
    restart=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value)
    assert restart.record(lab.cal,lab.start,'2026-11-02')['kind']=='B491_PREDICTION'
    assert not restart.evaluate(lab.cal)['pending_operational_attempts']
    assert len([e for e in restart._own() if e['kind']=='B491_PREDICTION'])==1


def test_F06_original126_statistics_and_latched_prefix_are_preserved(lab):
    spec=importlib.util.spec_from_file_location('_B495_STATISTICAL_REFERENCE',ROOT/'tests/test_safety_b493.py')
    old=importlib.util.module_from_spec(spec);spec.loader.exec_module(old)
    pred=decision(lab);out=endpoint(lab);o=lab.a.outcome(pred['record_hash'],lab.cal,out)
    # Pure explicitly synthetic event structures,not appended anywhere.
    events=old.terminal_series(pred,o,sha(lab.p))
    original=old.terminal_payload(events,'2030-01-01',now='2040-06-01T00:00:00Z')
    current=terminal_payload(events,'2030-01-01',now='2040-06-01T00:00:00Z')
    assert current['statistics']==original['statistics'] and current['membership']==original['membership']
    events.append(dict(kind='B493_INVALIDATION',record_hash='SYNTHETIC_POST_TERMINAL',payload=dict(protocol_hash=sha(lab.p),prediction_hash='SYNTHETIC_PRED_0')))
    assert terminal_payload(events,'2030-01-01',now='2040-06-01T00:00:00Z')==current
