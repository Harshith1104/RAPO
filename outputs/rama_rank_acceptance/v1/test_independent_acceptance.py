"""Bounded candidate7 independent challenge. No on-disk implementation edits.

Six original assertions are imported unchanged under private module aliases.
All mutable stores and data use tmp_path; the runner adds a protected-state fuse.
"""
import copy
import importlib.util
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import pytest

from research.safety_stabilization.adapter import SafetyRecorder
from research.safety_stabilization import binding
from research.safety_b495.operations import AuditRejection, PersistenceUnresolved
from research.prospective_b45.ledger import instant, sha

ROOT = Path(__file__).resolve().parents[3]


def private(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT/path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


old = private('_ACCEPTANCE_ORIGINAL_B496', 'tests/test_adversarial_b496.py')
old.SafetyRecorder = SafetyRecorder
old.binding = binding
old.original.SafetyRecorder = SafetyRecorder
old.original.source = old.source
lab = old.lab
scratch_only = old.scratch_only
decision, endpoint, revised = old.decision, old.endpoint, old.revised
read, put = old.read, old.put


@pytest.fixture(scope='session')
def protocol():
    p = binding.read(binding.OUT/'candidate_protocol_revision7.json')
    binding.validate(p, sha(p))
    return p


# Exactly the original function objects and pytest parameter marks. [4] is a
# positive contrast; [0] and the other five cases are the six prior failures.
test_original_late_history = old.test_F01_review_must_follow_all_consumed_observations
test_original_action_gap = old.test_F02_positive_action_not_erased_by_other_unsupported_action_and_gap
test_original_batch_invalidation = old.test_F01_F02_batch_retry_does_not_represent_invalidated_metrics_as_current
test_original_intent_ack = old.test_F04_intent_ack_loss_must_not_claim_intent_absent
test_original_namespace_window = old.test_F04_namespace_initialization_race_is_explicitly_unresolved


def note(request, **value):
    request.node.user_properties.append(('independent_witness', json.dumps(value)))


def test_independent_routing_and_source_assertion_identity(lab, request):
    pred = decision(lab)
    assert type(lab.a).__module__ == 'research.safety_stabilization.adapter'
    assert pred['payload']['protocol_revision'] == 7
    assert lab.p == read(binding.OUT/'candidate_protocol_revision7.json')
    assert test_original_batch_invalidation is old.test_F01_F02_batch_retry_does_not_represent_invalidated_metrics_as_current
    note(request, adapter=type(lab.a).__module__, revision=7, protocol_hash=sha(lab.p))


def test_independent_three_first_access_appenders(lab, request):
    barrier = Barrier(3)
    def writer(_):
        adapter = SafetyRecorder(lab.a.path, qa=True, now=lambda: lab.clock.value)
        barrier.wait(timeout=30)
        try:
            return adapter.record(lab.cal, lab.start, '2026-11-02')
        except PersistenceUnresolved as ex:
            return dict(unresolved=ex.audit_state, intent_persisted=ex.intent_persisted)
    with ThreadPoolExecutor(3) as pool:
        responses = list(pool.map(writer, range(3)))
    events = lab.a._own()
    predictions = [e for e in events if e['kind'] == 'B491_PREDICTION']
    assert len(predictions) == 1
    assert all(r.get('record_hash') == predictions[0]['record_hash'] or r.get('unresolved') == 'UNRESOLVED_REQUIRES_EXPLICIT_RECOVERY' for r in responses)
    assert decision(lab)['record_hash'] == predictions[0]['record_hash']
    with sqlite3.connect(lab.a.config['ledger']) as conn:
        assert conn.execute('SELECT COUNT(*) FROM namespace').fetchone()[0] == 1
        assert conn.execute('SELECT COUNT(*) FROM processing_binding').fetchone()[0] == 1
    note(request, responses=responses, predictions=1, head=events[-1]['record_hash'])


def test_independent_correction_committed_during_evaluation_is_not_unmarked_current(lab, monkeypatch, request):
    import research.safety_stabilization.adapter as adapter_module
    pred = decision(lab)
    out = endpoint(lab)
    lab.a.outcome(pred['record_hash'], lab.cal, out)
    change = revised(lab, out, 'independent_identity_correction',
                     lambda r: r['rows'][2]['identity'].update(isin='CORRECTED_SYNTHETIC_ISIN'))
    other = SafetyRecorder(lab.a.path, qa=True, now=lambda: lab.clock.value)
    original = adapter_module.evaluate
    witnessed = {}
    def interleaved(events, *args, **kwargs):
        witnessed['snapshot_head'] = events[-1]['record_hash']
        other.review_inputs(lab.cal, change)
        now_events = other._own()
        witnessed['committed_head'] = now_events[-1]['record_hash']
        witnessed['invalidation_committed'] = any(e['kind'] == 'B493_INVALIDATION' and e['payload']['prediction_hash'] == pred['record_hash'] for e in now_events)
        return original(events, *args, **kwargs)
    monkeypatch.setattr(adapter_module, 'evaluate', interleaved)
    result = lab.a.evaluate(lab.cal)
    monkeypatch.setattr(adapter_module, 'evaluate', original)
    current = other.evaluate(lab.cal)
    assert witnessed['invalidation_committed'] and current['mean_delta_ic'] is None
    note(request, **witnessed, returned_mean_delta_ic=result['mean_delta_ic'],
         returned_as_of_head=result.get('as_of_ledger_head'), returned_view=result.get('view'),
         next_read_mean_delta_ic=current['mean_delta_ic'])
    # Either suppress stale metrics, or explicitly bind the result to the older
    # ledger snapshot. No impossible guarantee about changes AFTER return.
    assert result['mean_delta_ic'] is None or (
        result.get('as_of_ledger_head') == witnessed['snapshot_head'] and
        result.get('view') in ['HISTORICAL_AS_OF_LEDGER_HEAD', 'CURRENT_AS_OF_LEDGER_HEAD']), \
        'Evaluation returned unmarked accepted metrics after a durable correction completed before calculation'


def test_independent_lost_durable_rejection_ack_recovers_exact_receipt(lab, monkeypatch, request):
    decision(lab)
    original = lab.a._write
    lost = []
    def wrapped(kind, *args, **kwargs):
        event = original(kind, *args, **kwargs)
        if kind == 'B493_ASSESSMENT_REJECTED':
            lost.append(event['record_hash'])
            raise OSError('INDEPENDENT_REJECTION_COMMITTED_ACK_LOST')
        return event
    monkeypatch.setattr(lab.a, '_write', wrapped)
    with pytest.raises(AuditRejection) as err:
        lab.a.outcome('0'*64, lab.cal, lab.start)
    assert err.value.durable and err.value.receipt_hash in lost
    assert not any(e['kind'] == 'B491_OUTCOME' for e in lab.a._own())
    note(request, receipt=err.value.receipt_hash, durable=err.value.durable, error=str(err.value))


def test_independent_batch_read_interleaving_has_explicit_snapshot_boundary(lab, monkeypatch, request):
    pred = decision(lab)
    out = endpoint(lab)
    lab.a.mature_due(lab.cal, out)
    change = revised(lab, out, 'independent_batch_correction',
                     lambda r: r['rows'][1]['basis'].update(unit='CORRECTED_SYNTHETIC_UNIT'))
    original = lab.a._batch_current_view
    captured = {}
    def read_interleaving(response, events):
        captured['read_head'] = events[-1]['record_hash']
        lab.a.review_inputs(lab.cal, change)
        captured['after_head'] = lab.a._own()[-1]['record_hash']
        return original(response, events)
    monkeypatch.setattr(lab.a, '_batch_current_view', read_interleaving)
    values = lab.a.mature_due(lab.cal, out)
    for value in values:
        if value.get('payload', {}).get('metrics'):
            assert value.get('as_of_ledger_head') == captured['read_head']
            assert value.get('view') == 'CURRENT_AS_OF_LEDGER_HEAD'
    assert lab.a.evaluate(lab.cal)['mean_delta_ic'] is None
    assert captured['read_head'] != captured['after_head']
    note(request, **captured, returned_views=[v.get('view', v.get('status')) for v in values])


def test_independent_terminal_snapshot_then_correction_and_censoring_do_not_reopen(lab, request):
    pred = decision(lab)
    out = endpoint(lab)
    accepted = lab.a.outcome(pred['record_hash'], lab.cal, out)
    lab.clock.value = instant('2041-11-01T18:00:00+05:30')
    lab.a.checkpoint()
    frozen = copy.deepcopy(lab.a.evaluate()['frozen_primary'])
    assert frozen and len(frozen['membership']) == 1
    change = revised(lab, out, 'post_terminal_dividend',
                     lambda r: r['rows'][0]['actions']['events'].append(dict(event_type='Dividend', ex_date='2026-10-01', amount=2)))
    lab.a.review_inputs(lab.cal, change)
    after = lab.a.evaluate()
    assert after['frozen_primary'] == frozen and after['collection_stopped']
    assert after['primary_decision'] == 'REQUIRES_REVISIONED_REVIEW_NO_REOPENING'
    assert len([e for e in lab.a._own() if e['kind'] == 'B493_TERMINAL']) == 1
    assert len([e for e in lab.a._own() if e['kind'] == 'B491_OUTCOME']) == 1
    note(request, frozen_hash=frozen['snapshot_hash'], status=after['status'], outcome_hash=accepted['record_hash'])


def test_independent_occupied_exclusive_create_preserves_os_error_without_allowing_write():
    path = ROOT/'outputs/rama_x_ax1/v1/research_protocol.json'
    original = path.read_bytes()
    with pytest.raises(FileExistsError):
        path.open('x')
    for mode in ['w', 'a', 'r+']:
        with pytest.raises(PermissionError, match='MISSION_FORBIDS_PROTECTED_WRITE'):
            path.open(mode)
    assert path.read_bytes() == original


ax1 = private('_ACCEPTANCE_AX1_UNCHANGED', 'tests/test_rama_x_ax1.py')
test_corrected_harness_original_ax1_assertions = ax1.test_registry_input_hashes_and_namespace_isolation


# This distinct transition is retained as an unchanged regression, not counted
# as a newly authored adversary or pooled with the earlier 63 passing cases.
author = private('_ACCEPTANCE_CENSOR_REGRESSION', 'tests/test_safety_stabilization.py')
test_pending_to_censored_deadline_regression = author.test_A3_pending_batch_cache_expires_at_frozen_censor_deadline
