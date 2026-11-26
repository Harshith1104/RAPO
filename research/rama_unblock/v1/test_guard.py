"""Fresh scratch assertions against unchanged inherited authorization code."""
import copy
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import Mock
import pytest

sys.path.insert(0,str(Path(__file__).parent))
from common import ROOT,A,read,digest
from guard_fixtures import fixture,run_case
from research.safety_control_capture import binding
from research.prospective_b45.ledger import sha
from research.safety_b493 import adapter as guarded


def test_correct_synthetic_approvals_do_not_cross_deliberate_barrier(tmp_path):
    r=run_case(tmp_path,qa=False)
    assert not r['allowed'] and r['reason']=='UNREGISTERED_B493_CANDIDATE_REAL_WRITES_FORBIDDEN'
    assert not r['ledger_created'] and not r['recorder_constructor_called']


def test_base_parser_really_checks_scratch_QA_proofs(tmp_path):
    r=run_case(tmp_path,qa=True)
    assert r['allowed'] and r['proof_source_count']==2 and not r['ledger_created']


@pytest.mark.parametrize('edit,reason',[
    (lambda c,p,d,a:c.update(mode='OFF'),'RECORDER_OFF_OR_PAUSED'),
    (lambda c,p,d,a:c.update(paused=True),'RECORDER_OFF_OR_PAUSED'),
    (lambda c,p,d,a:a.update(processing_hash='d'*64),'APPROVAL_SCOPE_MISMATCH'),
    (lambda c,p,d,a:a.update(namespace='REAL_OBSERVATION'),'EXPLICIT_APPROVAL_MISSING_OR_WRONG_NAMESPACE'),
    (lambda c,p,d,a:a.update(approved_at='2039-12-02T10:00:00+05:30'),'ACTIVATION_MUST_FOLLOW_DISTINCT_DESIGN_APPROVAL'),
    (lambda c,p,d,a:a.update(approved_at='2040-01-03T10:00:00+05:30'),'APPROVAL_NOT_AVAILABLE_BEFORE_APPEND'),
    (lambda c,p,d,a:d.update(approved_at='2039-11-30T10:00:00+05:30'),'APPROVAL_PRECEDES_PROTOCOL_REVISION'),
    (lambda c,p,d,a:a.update(expires_at='2040-01-01T10:00:00+05:30'),'ACTIVATION_EXPIRED_OR_UNSAFE_MODE'),
    (lambda c,p,d,a:a.update(trading=True),'ACTIVATION_EXPIRED_OR_UNSAFE_MODE'),
    (lambda c,p,d,a:a.update(first_signal='2040-01-31'),'EXPERIMENT_START_MUST_MATCH_ACTIVATION_SCOPE'),
])
def test_independent_approval_requirements_fail_before_any_ledger(tmp_path,edit,reason):
    r=run_case(tmp_path,qa=False,edit=edit)
    assert not r['allowed'] and r['reason']==reason and not r['ledger_created']


def test_real_write_method_denies_before_reader_or_ledger_creation(tmp_path,monkeypatch):
    obj,c,p=fixture(tmp_path,qa=False)
    obj._events=Mock(side_effect=AssertionError('EVENT_READER_MUST_NOT_BE_REACHED'))
    ctor=Mock(side_effect=AssertionError('LEDGER_MUST_NOT_BE_CREATED'));monkeypatch.setattr(guarded,'Ledger',ctor)
    with pytest.raises(PermissionError,match='UNREGISTERED_B493'):obj._write('B493_CHECKPOINT','synthetic_key',{})
    obj._events.assert_not_called();ctor.assert_not_called();assert not Path(c['ledger']).exists()


def test_control_and_approval_replacement_is_fail_closed_on_fresh_retry(tmp_path):
    obj,c,p=fixture(tmp_path,qa=False)
    first=json.loads(obj.path.read_bytes());first['mode']='OFF';obj.path.write_text(json.dumps(first))
    with pytest.raises(PermissionError,match='RECORDER_OFF'):obj._approved()
    first['mode']='PASSIVE';obj.path.write_text(json.dumps(first))
    passive=Path(c['passive_approval']['file']);a=json.loads(passive.read_bytes());a['operator_instruction_ref']='CHANGED_SYNTHETIC_BYTES'
    passive.write_text(json.dumps(a))
    with pytest.raises(ValueError,match='SOURCE_HASH_MISMATCH'):obj._approved()
    assert not Path(c['ledger']).exists()


def test_restart_and_duplicate_retries_never_cache_a_prior_authorization(tmp_path):
    reasons=[run_case(tmp_path/str(i))['reason'] for i in range(3)]
    assert reasons==['UNREGISTERED_B493_CANDIDATE_REAL_WRITES_FORBIDDEN']*3


def test_concurrent_isolated_authorization_calls_cannot_promote_QA(tmp_path):
    with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(lambda i:run_case(tmp_path/str(i)),range(12)))
    assert all(not r['allowed'] and not r['ledger_created'] for r in results)
    assert {r['reason'] for r in results}=={'UNREGISTERED_B493_CANDIDATE_REAL_WRITES_FORBIDDEN'}


def test_candidate9_exact_binding_and_false_self_authorization_flag():
    p=read(binding.OUT/'candidate_protocol_revision9.json');binding.validate(p,sha(p))
    original=read(ROOT/'outputs/rama_rank_candidate9_acceptance/v1/candidate9_acceptance_verdict.json')
    assert original['protocol_hash']==sha(p) and original['processing_hash']==sha(p['processing'])
    altered=copy.deepcopy(p);altered['safety_candidate']['registered']=True
    with pytest.raises(PermissionError,match='CANDIDATE_CANNOT_AUTHORIZE'):binding.validate(altered,sha(altered))


def test_changed_processing_source_pin_does_not_inherit_acceptance():
    p=read(binding.OUT/'candidate_protocol_revision9.json');p=copy.deepcopy(p)
    p['processing']['code_hashes']['research/safety_control_capture/adapter.py']='0'*64
    with pytest.raises(ValueError,match='RUNTIME_DEPENDENCY_HASH_CHANGED'):binding.validate(p,sha(p))
