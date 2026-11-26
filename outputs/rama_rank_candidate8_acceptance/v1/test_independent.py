"""One bounded candidate8 challenge. Production and previous tests stay sealed.

Imported original race assertions remain unchanged; new probes exercise different
interleavings, scratch control files and independently recomputed receipt hashes.
"""
import copy
import hashlib
import importlib.util
import json
import sqlite3
from pathlib import Path

import pytest
from research.prospective_b45.ledger import sha,instant
from research.safety_snapshot.adapter import SafetyRecorder
from research.safety_snapshot import binding
from research.safety_snapshot.evaluation import verify_receipt
from research.safety_stabilization import adapter as calculation

ROOT=Path(__file__).resolve().parents[3]


def private(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


old=private('_C8_ACCEPT_ORIGINAL_RACE','outputs/rama_rank_acceptance/v1/test_independent_acceptance.py')
old.SafetyRecorder=SafetyRecorder;old.binding=binding
old.old.SafetyRecorder=SafetyRecorder;old.old.binding=binding
old.old.original.SafetyRecorder=SafetyRecorder
lab=old.lab;scratch_only=old.scratch_only
decision,endpoint,revised=old.decision,old.endpoint,old.revised


@pytest.fixture(scope='session')
def protocol():
    p=binding.read(binding.OUT/'candidate_protocol_revision8.json');binding.validate(p,sha(p));return p


test_original_race_unchanged=old.test_independent_correction_committed_during_evaluation_is_not_unmarked_current
test_harness_exclusive_create_and_denied_writes=old.test_independent_occupied_exclusive_create_preserves_os_error_without_allowing_write
test_harness_original_assertions=old.test_corrected_harness_original_ax1_assertions


def note(request,**v):request.node.user_properties.append(('acceptance_witness',json.dumps(v)))


def mature(lab):
    p=decision(lab);out=endpoint(lab);lab.a.outcome(p['record_hash'],lab.cal,out);return p,out


def bytehash(value):return hashlib.sha256(value).hexdigest()


def test_correction_after_source_integrity_check_suppresses_current_metrics(lab,monkeypatch,request):
    import research.monthly_b491.evaluation as monthly
    pred,out=mature(lab);change=revised(lab,out,'during_integrity_check',lambda r:r['rows'][3]['identity'].update(isin='NEW_QA_IDENTITY'))
    original=monthly.sources_intact;fired=[False];before=lab.a._events()[-1]['record_hash']
    def interleaved(*groups):
        valid=original(*groups)
        if not fired[0]:
            fired[0]=True
            SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value).review_inputs(lab.cal,change)
        return valid
    monkeypatch.setattr(monthly,'sources_intact',interleaved)
    result=lab.a.evaluate(lab.cal)
    assert fired[0] and result['as_of_ledger_head']==before
    assert result['retry_required'] and result['mean_delta_ic'] is None
    assert result['view']=='STALE_OR_INVALID_REQUIRES_RETRY'
    assert 'LEDGER_ADVANCED_DURING_CALCULATION' in result['evaluation_validation']['reasons']
    assert verify_receipt(result,lab.a._events())
    note(request,snapshot_head=before,validated_head=result['evaluation_validation']['validated_ledger_head'],state=result['evaluation_state'])


def test_control_change_during_calculation_without_ledger_advance(lab,monkeypatch,request):
    mature(lab);original=calculation.evaluate;events=lab.a._events()
    saved=lab.a.path.read_bytes()
    def interleaved(*a,**kw):
        value=original(*a,**kw)
        c=json.loads(saved);c.update(mode='OFF',paused=True)
        lab.a.path.write_text(json.dumps(c))
        return value
    monkeypatch.setattr(calculation,'evaluate',interleaved)
    result=lab.a.evaluate(lab.cal)
    monkeypatch.setattr(calculation,'evaluate',original)
    assert lab.a._events()==events
    assert result['retry_required'] and result['mean_delta_ic'] is None
    assert 'INPUT_DEPENDENCIES_CHANGED_DURING_CALCULATION' in result['evaluation_validation']['reasons']
    lab.a.path.write_bytes(saved)
    retry=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value).evaluate(lab.cal)
    assert not retry['retry_required'] and retry['mean_delta_ic'] is not None
    assert verify_receipt(retry,events)
    note(request,head_unchanged=True,retry_view=retry['view'],stale_view=result['view'])


def test_configuration_read_and_digest_must_describe_same_version(lab,monkeypatch,request):
    """Race BEFORE snapshot capture: parsed config and separately read digest."""
    import research.safety_snapshot.adapter as adapter_module
    mature(lab);events=lab.a._events();saved=lab.a.path.read_bytes();parsed_old=json.loads(saved)
    replacement=copy.deepcopy(parsed_old)
    replacement['first_signal']='2026-12-01'  # conflicts with the bound existing namespace/start
    new_bytes=json.dumps(replacement).encode();read=adapter_module.read;fired=[False]
    def changed_after_parse(path):
        value=read(path)
        if Path(path)==lab.a.path and not fired[0]:
            fired[0]=True;lab.a.path.write_bytes(new_bytes)
        return value
    monkeypatch.setattr(adapter_module,'read',changed_after_parse)
    try:
        result=lab.a.evaluate(lab.cal)
    except (ValueError,RuntimeError):
        # A typed rejection/retry is an acceptable fail-closed outcome.
        note(request,rejected=True,old_hash=bytehash(saved),new_hash=bytehash(new_bytes));return
    finally:
        monkeypatch.setattr(adapter_module,'read',read)
    observed_used_config=copy.deepcopy(lab.a.config)
    assert fired[0] and observed_used_config['first_signal']==parsed_old['first_signal']
    actual_control=json.loads(lab.a.path.read_bytes())
    assert actual_control['first_signal']!=observed_used_config['first_signal']
    assert lab.a._events()==events
    valid=verify_receipt(result,events)
    note(request,rejected=False,calculation_first_signal=observed_used_config['first_signal'],
         hashed_file_first_signal=actual_control['first_signal'],old_control_hash=bytehash(saved),new_control_hash=bytehash(new_bytes),
         receipt_control_hash=result['evaluation_snapshot']['configuration_hash'],view=result['view'],
         retry_required=result['retry_required'],IC=result['mean_delta_ic'],receipt_verifier_accepted=valid,
         reasons=result['evaluation_validation']['reasons'],ledger_head_unchanged=True)
    assert result['retry_required'] or result['evaluation_snapshot']['configuration_hash']==bytehash(saved), \
        'Receipt calls the snapshot consistent but binds new config bytes while calculation used old parsed controls'


def test_validation_probe_failure_then_restart_recovery(lab,monkeypatch,request):
    import research.safety_snapshot.evaluation as snapshots
    mature(lab);events=lab.a._events();observe=snapshots.observe;calls=[0]
    def fail_second(bindings):
        calls[0]+=1
        if calls[0]==2:raise OSError('INDEPENDENT_VALIDATION_INTERRUPTED')
        return observe(bindings)
    monkeypatch.setattr(snapshots,'observe',fail_second)
    result=lab.a.evaluate(lab.cal)
    assert result['retry_required'] and result['mean_delta_ic'] is None
    assert 'VALIDATION_UNAVAILABLE_RETRY' in result['evaluation_validation']['reasons']
    assert verify_receipt(result,events)
    monkeypatch.setattr(snapshots,'observe',observe)
    restart=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value)
    one=restart.evaluate(lab.cal);two=restart.evaluate(lab.cal)
    assert one==two and not one['retry_required']
    assert lab.a._events()==events and verify_receipt(one,events)
    note(request,retry_after_interrupted_validation=True,repeat_and_restart_equal=True)


def test_terminal_correction_at_calculation_end_never_mutates_sample(lab,monkeypatch,request):
    pred,out=mature(lab);lab.clock.value=instant('2041-11-01T18:00:00+05:30');lab.a.checkpoint()
    original=calculation.evaluate;prior=lab.a.evaluate();frozen=copy.deepcopy(prior['frozen_primary'])
    terminal=next(e for e in lab.a._events() if e['kind']=='B493_TERMINAL')
    change=revised(lab,out,'terminal_end_correction',lambda r:r['rows'][1]['basis'].update(unit='QA_CORRECTED_UNIT'))
    def after_calculation(*a,**kw):
        value=original(*a,**kw);lab.a.review_inputs(lab.cal,change);return value
    monkeypatch.setattr(calculation,'evaluate',after_calculation)
    result=lab.a.evaluate()
    monkeypatch.setattr(calculation,'evaluate',original)
    assert result['frozen_primary']==frozen and result['formal_inference'] is None and result['retry_required']
    assert result['collection_stopped'] and result['frozen_primary_scope']=='IMMUTABLE_HISTORICAL_TERMINAL_SNAPSHOT'
    assert next(e for e in lab.a._events() if e['kind']=='B493_TERMINAL')==terminal
    assert len([e for e in lab.a._events() if e['kind']=='B493_TERMINAL'])==1
    assert verify_receipt(result,lab.a._events())
    note(request,terminal_hash=terminal['record_hash'],frozen_sample_unchanged=True)


def test_tampered_receipt_cross_fields_and_prefix_reject(lab,request):
    mature(lab);events=lab.a._events();r=lab.a.evaluate(lab.cal);assert verify_receipt(r,events)
    changed=copy.deepcopy(r);changed['as_of_ledger_head']='f'*64
    changed['evaluation_result_sha256']=sha({k:v for k,v in changed.items() if k!='evaluation_result_sha256'})
    with pytest.raises(ValueError,match='LEDGER_HEAD_MISMATCH'):verify_receipt(changed,events)
    changed=copy.deepcopy(r);changed['evaluation_snapshot']['input_dependency_fingerprint']='e'*64
    changed['evaluation_snapshot_id']=sha(changed['evaluation_snapshot'])
    changed['evaluation_result_sha256']=sha({k:v for k,v in changed.items() if k!='evaluation_result_sha256'})
    with pytest.raises(ValueError,match='DEPENDENCY_FINGERPRINT'):verify_receipt(changed,events)
    changed=copy.deepcopy(r);changed['mean_delta_ic']=999
    with pytest.raises(ValueError,match='RESULT_HASH'):verify_receipt(changed,events)
    with pytest.raises(ValueError,match='LEDGER_PREFIX'):verify_receipt(r,events[:-1])
    # Hash verification is not an origin signature; fully re-forged unsigned
    # receipts are outside this test's integrity guarantee.
    note(request,plain_tamper_rejected=True,resealed_cross_field_conflicts_rejected=True,truncated_prefix_rejected=True)
