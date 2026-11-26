"""Targeted snapshot receipt and unchanged acceptance-race replays; scratch only."""
import copy
import importlib.util
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Event

import pytest
from research.prospective_b45.ledger import sha,instant
from research.safety_snapshot.adapter import SafetyRecorder
from research.safety_snapshot import binding
from research.safety_snapshot.evaluation import EvaluationSnapshotUnavailable,verify_receipt
from research.safety_stabilization import adapter as calculation

ROOT=Path(__file__).resolve().parents[3]


def private(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


review=private('_C8_UNCHANGED_ACCEPTANCE','outputs/rama_rank_acceptance/v1/test_independent_acceptance.py')
review.SafetyRecorder=SafetyRecorder;review.binding=binding
review.old.SafetyRecorder=SafetyRecorder;review.old.binding=binding
review.old.original.SafetyRecorder=SafetyRecorder
lab=review.lab;scratch_only=review.scratch_only
decision,endpoint,revised=review.decision,review.endpoint,review.revised


@pytest.fixture(scope='session')
def protocol():
    p=binding.read(binding.OUT/'candidate_protocol_revision8.json');binding.validate(p,sha(p));return p


# These are unchanged function objects. The original race imports/monkeypatches
# candidate7's calculation boundary, which the new snapshot wrapper also uses.
test_exact_independent_race=review.test_independent_correction_committed_during_evaluation_is_not_unmarked_current
test_first_access_appenders=review.test_independent_three_first_access_appenders
test_batch_read_interleaving=review.test_independent_batch_read_interleaving_has_explicit_snapshot_boundary
test_terminal_correction_regression=review.test_independent_terminal_snapshot_then_correction_and_censoring_do_not_reopen
test_harness_occupied_file=review.test_independent_occupied_exclusive_create_preserves_os_error_without_allowing_write
test_harness_original_assertions=review.test_corrected_harness_original_ax1_assertions

ack=private('_C8_ACK_CONTRACT','outputs/rama_rank_acceptance/v1/test_ack_recovery_contract.py')
ack.fixtures.SafetyRecorder=SafetyRecorder;ack.fixtures.binding=binding
ack.fixtures.old.SafetyRecorder=SafetyRecorder;ack.fixtures.old.binding=binding
ack.fixtures.old.original.SafetyRecorder=SafetyRecorder
test_actual_ack_recovery_contract=ack.test_lost_rejection_ack_is_explicitly_unknown_then_same_receipt_recovers


def mature(lab):
    pred=decision(lab);out=endpoint(lab);lab.a.outcome(pred['record_hash'],lab.cal,out)
    return pred,out


def test_receipt_repeat_restart_and_no_evaluation_writes(lab,request):
    mature(lab);events=lab.a._events()
    one=lab.a.evaluate(lab.cal);two=lab.a.evaluate(lab.cal)
    restarted=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value).evaluate(lab.cal)
    assert one==two==restarted and lab.a._events()==events
    assert one['view']=='HISTORICAL_AS_OF_LEDGER_HEAD' and not one['retry_required']
    assert one['evaluation_snapshot']['ledger_events']==len(events)
    assert one['as_of_ledger_head']==events[-1]['record_hash'] and one['mean_delta_ic'] is not None
    assert verify_receipt(one,events)
    request.node.user_properties.append(('snapshot_witness',json.dumps(one)))


def test_threaded_correction_during_calculation_requires_retry(lab,monkeypatch,request):
    pred,out=mature(lab)
    change=revised(lab,out,'threaded_change',lambda r:r['rows'][1]['basis'].update(unit='NEW_SYNTHETIC_UNIT'))
    entered=Event();committed=Event();original=calculation.evaluate
    def paused(*a,**kw):
        entered.set();assert committed.wait(30)
        return original(*a,**kw)
    monkeypatch.setattr(calculation,'evaluate',paused)
    with ThreadPoolExecutor(1) as pool:
        future=pool.submit(lab.a.evaluate,lab.cal)
        assert entered.wait(30)
        SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value).review_inputs(lab.cal,change)
        committed.set();result=future.result(timeout=60)
    monkeypatch.setattr(calculation,'evaluate',original)
    assert result['retry_required'] and result['mean_delta_ic'] is None
    assert 'LEDGER_ADVANCED_DURING_CALCULATION' in result['evaluation_validation']['reasons']
    assert all(row['metrics'] is None for row in result['dates'])
    assert verify_receipt(result,lab.a._events())
    retry=lab.a.evaluate(lab.cal)
    assert retry['mean_delta_ic'] is None and pred['record_hash'] in retry['invalidated_predictions']
    assert retry['evaluation_snapshot_id']!=result['evaluation_snapshot_id']
    request.node.user_properties.append(('snapshot_witness',json.dumps(result)))


def test_source_byte_change_during_calculation_suppresses_metrics(lab,monkeypatch):
    mature(lab);original=calculation.evaluate
    def changed(*a,**kw):
        value=original(*a,**kw)
        with lab.start.open('a') as f:f.write('\n')
        return value
    monkeypatch.setattr(calculation,'evaluate',changed)
    value=lab.a.evaluate(lab.cal)
    assert value['mean_delta_ic'] is None and value['retry_required']
    assert 'INPUT_DEPENDENCIES_CHANGED_DURING_CALCULATION' in value['evaluation_validation']['reasons']
    assert verify_receipt(value,lab.a._events())


def test_missing_source_then_restoration_is_explicit_retry_without_cached_metrics(lab):
    mature(lab)
    path=Path(review.read(review.read(lab.start)['series'][0]['receipts'][0]['file'])['payload_file'])
    saved=path.read_bytes();path.unlink()
    bad=lab.a.evaluate(lab.cal)
    assert bad['retry_required'] and bad['mean_delta_ic'] is None
    assert 'INPUT_EVIDENCE_INVALID_OR_UNAVAILABLE_AT_CAPTURE' in bad['evaluation_validation']['reasons']
    path.write_bytes(saved)
    good=lab.a.evaluate(lab.cal)
    assert not good['retry_required'] and good['mean_delta_ic'] is not None
    assert good['evaluation_snapshot_id']!=bad['evaluation_snapshot_id']
    assert verify_receipt(good,lab.a._events())


@pytest.mark.parametrize('phase',['capture','validation','calculation'])
def test_read_or_calculation_failure_then_retry_has_no_false_success(lab,monkeypatch,phase):
    mature(lab);events=lab.a._events();read=lab.a._events;compute=calculation.evaluate;calls=[0]
    def failing_read():
        calls[0]+=1
        if phase=='capture' or calls[0]==2:raise sqlite3.OperationalError('ISOLATED_READ_FAILURE')
        return read()
    if phase in ['capture','validation']:monkeypatch.setattr(lab.a,'_events',failing_read)
    else:monkeypatch.setattr(calculation,'evaluate',lambda *a,**kw:(_ for _ in ()).throw(ValueError('ISOLATED_CALCULATION_FAILURE')))
    if phase=='validation':
        value=lab.a.evaluate(lab.cal)
        assert value['retry_required'] and value['mean_delta_ic'] is None
        assert 'VALIDATION_UNAVAILABLE_RETRY' in value['evaluation_validation']['reasons']
        assert verify_receipt(value,events)
    else:
        with pytest.raises(EvaluationSnapshotUnavailable) as err:lab.a.evaluate(lab.cal)
        assert err.value.retry_required and not err.value.business_success_claimed
    monkeypatch.setattr(lab.a,'_events',read);monkeypatch.setattr(calculation,'evaluate',compute)
    value=lab.a.evaluate(lab.cal)
    assert verify_receipt(value,events) and not value['retry_required']
    assert lab.a._events()==events


def test_terminal_race_preserves_frozen_sample_and_suppresses_current_inference(lab,monkeypatch):
    pred,out=mature(lab);lab.clock.value=instant('2041-11-01T18:00:00+05:30');lab.a.checkpoint()
    prior=lab.a.evaluate();frozen=copy.deepcopy(prior['frozen_primary'])
    change=revised(lab,out,'terminal_race',lambda r:r['rows'][3]['actions']['events'].append(dict(event_type='Dividend',ex_date='2026-10-01')))
    original=calculation.evaluate
    def interleaved(*a,**kw):
        lab.a.review_inputs(lab.cal,change)
        return original(*a,**kw)
    monkeypatch.setattr(calculation,'evaluate',interleaved)
    result=lab.a.evaluate()
    assert result['retry_required'] and result['formal_inference'] is None
    assert result['frozen_primary']==frozen and result['collection_stopped']
    assert result['primary_decision']=='REQUIRES_REVISIONED_REVIEW_NO_REOPENING'
    assert len([e for e in lab.a._events() if e['kind']=='B493_TERMINAL'])==1
    assert verify_receipt(result,lab.a._events())


def test_receipt_and_ledger_prefix_tampering_are_detectable(lab):
    mature(lab);events=lab.a._events();value=lab.a.evaluate(lab.cal)
    assert verify_receipt(value,events)
    changed=copy.deepcopy(value);changed['mean_delta_ic']=123
    with pytest.raises(ValueError,match='RESULT_HASH'):verify_receipt(changed)
    changed=copy.deepcopy(value);changed['evaluation_snapshot']['ledger_head']='0'*64
    with pytest.raises(ValueError,match='SNAPSHOT_ID'):verify_receipt(changed)
    changed=copy.deepcopy(events);changed[0]['payload']['fake']='MODIFIED_COPY'
    with pytest.raises(ValueError,match='LEDGER_PREFIX'):verify_receipt(value,changed)


@pytest.mark.parametrize('target',['research/safety_snapshot/adapter.py','research/safety_snapshot/evaluation.py','research/safety_snapshot/binding.py'])
def test_new_candidate_code_pins_detect_copy_tampering(lab,monkeypatch,target):
    import shutil
    tree=lab.root/'COPIED_C8';tree.mkdir()
    for path in lab.p['processing']['code_hashes']|lab.p['processing']['data_hashes']:
        dest=tree/path;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/path,dest)
    binding.closure();monkeypatch.setattr(binding,'ROOT',tree);monkeypatch.setattr(binding,'PARENT',tree/'outputs/b4_9_stabilization/v1/candidate_protocol_revision7.json')
    binding.validate(lab.p,sha(lab.p));path=tree/target
    path.write_text(path.read_text()+'\n# ISOLATED_TAMPER\n')
    with pytest.raises(ValueError,match='DEPENDENCY_HASH_CHANGED'):binding.validate(lab.p,sha(lab.p))
