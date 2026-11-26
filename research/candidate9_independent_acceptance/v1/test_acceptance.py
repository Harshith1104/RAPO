"""Independent candidate-9 acceptance; old assertions and sources stay intact.

Only the prior audit's deterministic synthetic fixture generator is reused.
No candidate-9 developer test aliases or routing fixtures are imported.
"""
import base64
import copy
import hashlib
import importlib
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest
from research.prospective_b45.ledger import sha

ROOT=Path(__file__).resolve().parents[3]
VERSION=int(os.environ.get('RAMA_ACCEPT_VERSION','9'))
NAMES={7:'safety_stabilization',8:'safety_snapshot',9:'safety_control_capture'}
actual=importlib.import_module('research.'+NAMES[VERSION]+'.adapter')
binding=importlib.import_module('research.'+NAMES[VERSION]+'.binding')
SafetyRecorder=actual.SafetyRecorder
snapshots=importlib.import_module('research.'+NAMES[VERSION]+'.evaluation') if VERSION>=8 else None


def private(name,path):
    spec=importlib.util.spec_from_file_location(name,ROOT/path)
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


generator=private('_C9_INDEPENDENT_GENERATOR','tests/test_adversarial_b496.py')
generator.SafetyRecorder=SafetyRecorder;generator.binding=binding
generator.original.SafetyRecorder=SafetyRecorder;generator.original.source=generator.source
scratch_only=generator.scratch_only
lab=generator.lab
race=private('_C9_EXACT_C7_ASSERTION','outputs/rama_rank_acceptance/v1/test_independent_acceptance.py')
race.SafetyRecorder=SafetyRecorder;race.binding=binding
race.old.SafetyRecorder=SafetyRecorder;race.old.binding=binding;race.old.original.SafetyRecorder=SafetyRecorder
c8=private('_C9_EXACT_C8_ASSERTION','outputs/rama_rank_candidate8_acceptance/v1/test_independent.py')
c8.SafetyRecorder=SafetyRecorder;c8.binding=binding
c8.old.SafetyRecorder=SafetyRecorder;c8.old.binding=binding;c8.old.old.SafetyRecorder=SafetyRecorder
c8.old.old.original.SafetyRecorder=SafetyRecorder


@pytest.fixture(scope='session')
def protocol():
    p=binding.read(binding.OUT/f'candidate_protocol_revision{VERSION}.json');binding.validate(p,sha(p));return p


@pytest.fixture(autouse=True)
def route_exact_C8_instrumentation(monkeypatch):
    # The unchanged C8 assertion names its old module explicitly. Route only
    # that import in this process to the actual candidate9 same-buffer reader.
    if VERSION==9:
        import research.safety_snapshot as package
        monkeypatch.setattr(package,'adapter',actual)
        monkeypatch.setitem(sys.modules,'research.safety_snapshot.adapter',actual)


test_original_C7_race=race.test_independent_correction_committed_during_evaluation_is_not_unmarked_current
test_handoff_original_C8_case=c8.test_configuration_read_and_digest_must_describe_same_version
test_affected_source_check_correction=c8.test_correction_after_source_integrity_check_suppresses_current_metrics
test_affected_terminal_snapshot=c8.test_terminal_correction_at_calculation_end_never_mutates_sample


def mature(lab):
    p=generator.decision(lab);out=generator.endpoint(lab);lab.a.outcome(p['record_hash'],lab.cal,out)


def note(request,**value):request.node.user_properties.append(('independent_c9_witness',json.dumps(value)))


def verify(value,events):
    assert snapshots.verify_receipt(value,events)
    ident=value['evaluation_snapshot'];docs={d['kind']:d for d in ident['captured_configuration_documents']}
    for doc in docs.values():
        raw=base64.b64decode(doc['bytes_base64'],validate=True)
        assert hashlib.sha256(raw).hexdigest()==doc['sha256']
    control=json.loads(base64.b64decode(docs['operator']['bytes_base64']))
    assert control==ident['effective_controls']
    assert docs['operator']['sha256']==ident['configuration_hash']
    return ident


def suppressed(value):
    assert value['retry_required'] and value['view']=='STALE_OR_INVALID_REQUIRES_RETRY'
    assert all(value[k] is None for k in ['mean_ridge_ic','mean_momentum_ic','mean_delta_ic','formal_inference'])
    assert value['nonoverlap_sensitivity']==[]
    for row in value.get('dates',[]):
        assert all(row.get(k) is None for k in ['metrics','secondary16','top10_NON_EXECUTABLE'])


def test_handoff_one_buffer_capture_and_effective_controls(lab,monkeypatch,request):
    mature(lab);events=lab.a._events();read=actual.read;seen=[];post=snapshots.observe;validations=[]
    def capture(path):seen.append(str(Path(path).absolute()));return read(path)
    def live(bound):validations.append(dict(bound));return post(bound)
    monkeypatch.setattr(actual,'read',capture);monkeypatch.setattr(snapshots,'observe',live)
    value=lab.a.evaluate(lab.cal);ident=verify(value,events)
    assert seen==[str(lab.a.path.absolute()),str(Path(lab.a.config['protocol_file']).absolute())]
    assert len(validations)==1 and not value['retry_required']
    assert type(lab.a).__module__=='research.safety_control_capture.adapter'
    assert ident['processing_version']==binding.VERSION and ident['effective_controls']==lab.a.config
    assert lab.a._events()==events
    note(request,candidate=9,capture_paths=seen,snapshot_id=value['evaluation_snapshot_id'],live_validation_calls=1)


@pytest.mark.parametrize('kind',['operator','protocol'])
def test_handoff_atomic_byte_replacement_before_parse(lab,monkeypatch,request,kind):
    mature(lab);events=lab.a._events();target=lab.a.path if kind=='operator' else Path(lab.a.config['protocol_file'])
    saved=target.read_bytes();read=Path.read_bytes;fired=[]
    replacement=json.dumps(dict(json.loads(saved),first_signal='2026-12-01')).encode() if kind=='operator' else saved+b'\n'
    def replace_after_bytes(path):
        raw=read(path)
        if path==target and not fired:
            fired.append(True);temp=target.with_name('ATOMIC_NEW_'+target.name);temp.write_bytes(replacement);os.replace(temp,target)
        return raw
    monkeypatch.setattr(Path,'read_bytes',replace_after_bytes)
    value=lab.a.evaluate(lab.cal);suppressed(value);ident=verify(value,events)
    assert fired and lab.a._events()==events
    doc=next(d for d in ident['captured_configuration_documents'] if d['kind']==kind)
    assert base64.b64decode(doc['bytes_base64'])==saved
    assert doc['sha256']==hashlib.sha256(saved).hexdigest()
    monkeypatch.setattr(Path,'read_bytes',read);target.write_bytes(saved)
    retry=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value).evaluate(lab.cal)
    assert not retry['retry_required'];verify(retry,events);assert lab.a._events()==events
    note(request,kind=kind,hook_fired=True,captured_sha256=doc['sha256'],live_sha256=hashlib.sha256(replacement).hexdigest(),metrics_suppressed=True,retry_after_restore=True)


def test_handoff_equal_timestamp_equal_size_replacement(lab,monkeypatch,request):
    mature(lab);events=lab.a._events();c=json.loads(lab.a.path.read_bytes());c['independent_nonce']='NONCE_A'
    saved=json.dumps(c).encode();lab.a.path.write_bytes(saved);metadata=lab.a.path.stat();new=saved.replace(b'NONCE_A',b'NONCE_B')
    read=actual.read;fired=[]
    def capture(path):
        value=read(path)
        if Path(path)==lab.a.path and not fired:
            fired.append(True);lab.a.path.write_bytes(new);os.utime(lab.a.path,ns=(metadata.st_atime_ns,metadata.st_mtime_ns))
        return value
    monkeypatch.setattr(actual,'read',capture)
    value=lab.a.evaluate(lab.cal);suppressed(value);ident=verify(value,events)
    assert fired and lab.a.path.stat().st_size==metadata.st_size and lab.a.path.stat().st_mtime_ns==metadata.st_mtime_ns
    assert ident['effective_controls']['independent_nonce']=='NONCE_A' and lab.a._events()==events
    note(request,same_size=True,same_mtime=True,changed_bytes=True,ledger_unchanged=True,metrics_suppressed=True)


@pytest.mark.parametrize('fault',['effective_controls','captured_bytes','configuration_hash'])
def test_handoff_inconsistent_receipt_proofs(lab,fault,request):
    mature(lab);events=lab.a._events();value=lab.a.evaluate(lab.cal);verify(value,events)
    modified=copy.deepcopy(value);ident=modified['evaluation_snapshot']
    if fault=='effective_controls':ident['effective_controls']['first_signal']='2026-12-01'
    elif fault=='captured_bytes':ident['captured_configuration_documents'][0]['bytes_base64']=base64.b64encode(b'{}').decode()
    else:ident['configuration_hash']='f'*64
    modified['evaluation_snapshot_id']=sha(ident)
    modified['evaluation_result_sha256']=sha({k:v for k,v in modified.items() if k!='evaluation_result_sha256'})
    with pytest.raises(ValueError):snapshots.verify_receipt(modified,events)
    note(request,fault=fault,recomputed_outer_hashes=True,rejected=True)


@pytest.mark.parametrize('fault',['source_bytes','missing_source','return_probe_error'])
def test_independent_live_dependency_change_without_ledger_advance(lab,monkeypatch,request,fault):
    mature(lab);events=lab.a._events();original=snapshots.inherited.evaluate
    manifest=generator.read(lab.start);meta=generator.read(manifest['series'][0]['receipts'][0]['file']);target=Path(meta['payload_file']);saved=target.read_bytes()
    observer=snapshots.observe
    def interrupt(bound):raise OSError('INDEPENDENT_RETURN_VALIDATION_FAILURE')
    def change(*a,**kw):
        value=original(*a,**kw)
        if fault=='source_bytes':target.write_bytes(saved+b'\n')
        elif fault=='missing_source':target.unlink()
        else:monkeypatch.setattr(snapshots,'observe',interrupt)
        return value
    monkeypatch.setattr(snapshots.inherited,'evaluate',change)
    value=lab.a.evaluate(lab.cal);suppressed(value);verify(value,events);assert lab.a._events()==events
    monkeypatch.setattr(snapshots.inherited,'evaluate',original);monkeypatch.setattr(snapshots,'observe',observer)
    target.write_bytes(saved)
    restarted=SafetyRecorder(lab.a.path,qa=True,now=lambda:lab.clock.value)
    one=restarted.evaluate(lab.cal);two=restarted.evaluate(lab.cal)
    assert one==two and not one['retry_required'];verify(one,events);assert lab.a._events()==events
    note(request,fault=fault,ledger_unchanged=True,stale_reasons=value['evaluation_validation']['reasons'],restored_retry_idempotent=True)


def test_independent_prefix_and_cross_field_corruption(lab,request):
    mature(lab);events=lab.a._events();value=lab.a.evaluate(lab.cal);verify(value,events)
    with pytest.raises(ValueError):snapshots.verify_receipt(value,events[:-1])
    changed=copy.deepcopy(value);changed['as_of_ledger_head']='f'*64
    changed['evaluation_result_sha256']=sha({k:v for k,v in changed.items() if k!='evaluation_result_sha256'})
    with pytest.raises(ValueError):snapshots.verify_receipt(changed,events)
    assert lab.a._events()==events
    note(request,truncated_prefix_rejected=True,resealed_head_mismatch_rejected=True)
