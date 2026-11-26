"""Only control capture/receipt changes and affected evaluation regressions.

The original C8 assertion function remains unchanged. Private import aliases route
its instrumentation to candidate9's same-buffer reader instead of the sealed old
module. All stores, replacements and restored timestamps are scratch fixtures.
"""
import base64
import copy
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest
from research.prospective_b45.ledger import sha
from research.safety_control_capture import adapter as current
from research.safety_control_capture import evaluation as snapshots
from research.safety_control_capture import binding
from research.safety_control_capture.adapter import SafetyRecorder

ROOT=Path(__file__).resolve().parents[3]


def private(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


prior=private('_C9_ORIGINAL_C8_ASSERTIONS','outputs/rama_rank_candidate8_acceptance/v1/test_independent.py')
prior.SafetyRecorder=SafetyRecorder;prior.binding=binding
prior.old.SafetyRecorder=SafetyRecorder;prior.old.binding=binding
prior.old.old.SafetyRecorder=SafetyRecorder;prior.old.old.binding=binding
prior.old.old.original.SafetyRecorder=SafetyRecorder
lab=prior.lab;scratch_only=prior.scratch_only
mature=prior.mature


@pytest.fixture(scope='session')
def protocol():
    p=binding.read(binding.OUT/'candidate_protocol_revision9.json');binding.validate(p,sha(p));return p


@pytest.fixture(autouse=True)
def route_old_instrumentation_to_new_candidate(monkeypatch):
    import research.safety_snapshot as package
    # Import routing only, scoped to the isolated test. No source files or original
    # assertions are changed. Parent class/functions were already imported above.
    monkeypatch.setattr(package,'adapter',current)
    monkeypatch.setitem(sys.modules,'research.safety_snapshot.adapter',current)
    monkeypatch.setattr(package,'evaluation',snapshots)
    monkeypatch.setitem(sys.modules,'research.safety_snapshot.evaluation',snapshots)


test_exact_C8_adversary_unchanged=prior.test_configuration_read_and_digest_must_describe_same_version
test_prior_C7_evaluation_race=prior.test_original_race_unchanged
test_correction_during_source_check=prior.test_correction_after_source_integrity_check_suppresses_current_metrics
test_control_change_during_calculation=prior.test_control_change_during_calculation_without_ledger_advance
test_terminal_sample_unchanged=prior.test_terminal_correction_at_calculation_end_never_mutates_sample
test_prior_receipt_integrity=prior.test_tampered_receipt_cross_fields_and_prefix_reject


def note(request,**value):request.node.user_properties.append(('control_capture_witness',json.dumps(value)))


def receipt_ok(value,events):
    assert snapshots.verify_receipt(value,events)
    identity=value['evaluation_snapshot'];docs={d['kind']:d for d in identity['captured_configuration_documents']}
    for doc in docs.values():
        raw=base64.b64decode(doc['bytes_base64'],validate=True)
        assert hashlib.sha256(raw).hexdigest()==doc['sha256']
    assert json.loads(base64.b64decode(docs['operator']['bytes_base64']))==identity['effective_controls']
    assert docs['operator']['sha256']==identity['configuration_hash']


def test_capture_reads_each_configuration_once_and_binds_effective_controls(lab,monkeypatch,request):
    mature(lab);events=lab.a._events();read=current.read;observe=snapshots.observe;seen=[];validations=[]
    def counted(path):seen.append(str(Path(path).absolute()));return read(path)
    def postcheck(bound):validations.append(True);return observe(bound)
    monkeypatch.setattr(current,'read',counted);monkeypatch.setattr(snapshots,'observe',postcheck)
    value=lab.a.evaluate(lab.cal)
    expected=[str(lab.a.path.absolute()),str(Path(lab.a.config['protocol_file']).absolute())]
    assert seen==expected and len(validations)==1
    assert not value['retry_required'] and value['view']=='HISTORICAL_AS_OF_LEDGER_HEAD'
    assert value['evaluation_snapshot']['processing_version']==binding.VERSION
    assert value['evaluation_snapshot']['effective_controls']==lab.a.config
    assert lab.a._events()==events
    receipt_ok(value,events)
    note(request,captured_files=seen,capture_reads_each=1,independent_return_validation_reads=1,
         configuration_hash=value['evaluation_snapshot']['configuration_hash'],snapshot_id=value['evaluation_snapshot_id'])


@pytest.mark.parametrize('kind',['operator','protocol'])
def test_atomic_replacement_after_capture_requires_retry(lab,monkeypatch,request,kind):
    mature(lab);events=lab.a._events();read=current.read
    target=lab.a.path if kind=='operator' else Path(lab.a.config['protocol_file'])
    original=target.read_bytes();old_hash=hashlib.sha256(original).hexdigest();fired=[False]
    replacement=(json.dumps(dict(json.loads(original),mode='OFF',paused=True)).encode() if kind=='operator' else original+b'\n')
    def swap(path):
        captured=read(path)
        if Path(path)==target and not fired[0]:
            fired[0]=True;temp=target.with_name('REPLACEMENT_'+target.name);temp.write_bytes(replacement);os.replace(temp,target)
        return captured
    monkeypatch.setattr(current,'read',swap)
    value=lab.a.evaluate(lab.cal)
    assert fired[0] and value['retry_required'] and value['mean_delta_ic'] is None
    assert value['evaluation_validation']['validated_ledger_head']==value['as_of_ledger_head']
    assert 'INPUT_DEPENDENCIES_CHANGED_DURING_CALCULATION' in value['evaluation_validation']['reasons']
    doc=next(d for d in value['evaluation_snapshot']['captured_configuration_documents'] if d['kind']==kind)
    assert doc['sha256']==old_hash and base64.b64decode(doc['bytes_base64'])==original
    receipt_ok(value,events);assert lab.a._events()==events
    monkeypatch.setattr(current,'read',read);target.write_bytes(original)
    retry=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value).evaluate(lab.cal)
    assert not retry['retry_required'];receipt_ok(retry,events)
    note(request,kind=kind,captured_digest=old_hash,live_changed=True,ledger_unchanged=True,retry_after_restore=True)


def test_equal_timestamp_same_length_control_update_is_detected(lab,monkeypatch,request):
    mature(lab);events=lab.a._events();c=json.loads(lab.a.path.read_bytes());c['review_nonce']='TOKEN_A'
    original=json.dumps(c).encode();lab.a.path.write_bytes(original);metadata=lab.a.path.stat()
    replacement=original.replace(b'TOKEN_A',b'TOKEN_B');assert len(original)==len(replacement)
    read=current.read;fired=[False]
    def update(path):
        captured=read(path)
        if Path(path)==lab.a.path and not fired[0]:
            fired[0]=True;lab.a.path.write_bytes(replacement)
            os.utime(lab.a.path,ns=(metadata.st_atime_ns,metadata.st_mtime_ns))
        return captured
    monkeypatch.setattr(current,'read',update)
    value=lab.a.evaluate(lab.cal)
    assert lab.a.path.stat().st_mtime_ns==metadata.st_mtime_ns
    assert lab.a.path.stat().st_size==metadata.st_size
    assert fired[0] and value['retry_required'] and value['mean_delta_ic'] is None
    assert value['evaluation_snapshot']['effective_controls']['review_nonce']=='TOKEN_A'
    assert value['evaluation_snapshot']['configuration_hash']==hashlib.sha256(original).hexdigest()
    assert lab.a._events()==events;receipt_ok(value,events)
    note(request,equal_mtime=True,equal_size=True,changed_bytes=True,ledger_unchanged=True,retry_required=True)


def test_unavailable_live_control_validation_returns_retry(lab,monkeypatch):
    mature(lab);events=lab.a._events();original=snapshots.inherited.evaluate;saved=lab.a.path.read_bytes()
    def remove_after_calculation(*a,**kw):
        value=original(*a,**kw);lab.a.path.unlink();return value
    monkeypatch.setattr(snapshots.inherited,'evaluate',remove_after_calculation)
    value=lab.a.evaluate(lab.cal)
    assert value['retry_required'] and value['mean_delta_ic'] is None
    assert 'INPUT_EVIDENCE_INVALID_OR_UNAVAILABLE_AT_VALIDATION' in value['evaluation_validation']['reasons']
    receipt_ok(value,events);lab.a.path.write_bytes(saved)
    monkeypatch.setattr(snapshots.inherited,'evaluate',original)
    retry=lab.a.evaluate(lab.cal);assert not retry['retry_required'];receipt_ok(retry,events)


def test_repeated_reads_restart_and_changed_control_retry_are_not_cached(lab,monkeypatch):
    mature(lab);events=lab.a._events();first=lab.a.evaluate(lab.cal);saved=lab.a.path.read_bytes()
    assert first==lab.a.evaluate(lab.cal)
    restart=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value)
    assert restart.evaluate(lab.cal)==first
    read=current.read;done=[False]
    changed=json.dumps(dict(json.loads(saved),mode='OFF',paused=True)).encode()
    def swap(path):
        captured=read(path)
        if Path(path)==lab.a.path and not done[0]:done[0]=True;lab.a.path.write_bytes(changed)
        return captured
    monkeypatch.setattr(current,'read',swap)
    stale=lab.a.evaluate(lab.cal);assert stale['retry_required'] and stale['mean_delta_ic'] is None
    monkeypatch.setattr(current,'read',read)
    current_version=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value).evaluate(lab.cal)
    assert not current_version['retry_required']
    assert current_version['evaluation_snapshot']['effective_controls']['mode']=='OFF'
    assert current_version['evaluation_snapshot_id']!=first['evaluation_snapshot_id']
    lab.a.path.write_bytes(saved)
    assert SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value).evaluate(lab.cal)==first
    assert lab.a._events()==events
    for value in [first,stale,current_version]:receipt_ok(value,events)


@pytest.mark.parametrize('fault',['effective_controls','captured_bytes','configuration_hash'])
def test_inconsistent_receipt_controls_reject_even_if_outer_hashes_recomputed(lab,fault):
    mature(lab);events=lab.a._events();value=lab.a.evaluate(lab.cal);receipt_ok(value,events)
    modified=copy.deepcopy(value);identity=modified['evaluation_snapshot']
    if fault=='effective_controls':identity['effective_controls']['first_signal']='2026-12-01'
    elif fault=='captured_bytes':
        doc=next(d for d in identity['captured_configuration_documents'] if d['kind']=='operator')
        doc['bytes_base64']=base64.b64encode(b'{}').decode()
    else:identity['configuration_hash']='f'*64
    modified['evaluation_snapshot_id']=sha(identity)
    modified['evaluation_result_sha256']=sha({k:v for k,v in modified.items() if k!='evaluation_result_sha256'})
    with pytest.raises(ValueError,match='CAPTURE|CONFIGURATION'):snapshots.verify_receipt(modified,events)
