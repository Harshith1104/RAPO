"""Clarify the red stricter probe: explicit uncertainty followed by read recovery.

The initial failing assertion required an immediate durable receipt, which is
stronger than the actual no-false-success/no-false-absence safety requirement.
This additive observation does not modify or remove that failing evidence.
"""
import importlib.util
from pathlib import Path
import pytest
from research.safety_b495.operations import AuditRejection, PersistenceUnresolved

spec = importlib.util.spec_from_file_location('_ACK_INDEPENDENT_FIXTURES', Path(__file__).with_name('test_independent_acceptance.py'))
fixtures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixtures)
lab, protocol, scratch_only = fixtures.lab, fixtures.protocol, fixtures.scratch_only


def test_lost_rejection_ack_is_explicitly_unknown_then_same_receipt_recovers(lab, monkeypatch, request):
    fixtures.decision(lab)
    write = lab.a._write
    committed = []
    def lose(kind, *args, **kwargs):
        event = write(kind, *args, **kwargs)
        if kind == 'B493_ASSESSMENT_REJECTED':
            committed.append(event['record_hash'])
            raise OSError('INDEPENDENT_REJECTION_COMMITTED_ACK_LOST')
        return event
    monkeypatch.setattr(lab.a, '_write', lose)
    with pytest.raises(PersistenceUnresolved) as uncertain:
        lab.a.outcome('0'*64, lab.cal, lab.start)
    ex = uncertain.value
    assert ex.intent_persisted is True and ex.business_success_claimed is False
    assert ex.audit_state == 'UNRESOLVED_REQUIRES_EXPLICIT_RECOVERY'
    monkeypatch.setattr(lab.a, '_write', write)
    with pytest.raises(AuditRejection) as recovered:
        lab.a.outcome('0'*64, lab.cal, lab.start)
    assert recovered.value.receipt_hash == committed[0]
    events = lab.a._own()
    assert len([e for e in events if e['kind'] == 'B493_ASSESSMENT_REJECTED']) == 1
    assert not any(e['kind'] == 'B491_OUTCOME' for e in events)
    fixtures.note(request, first_state=ex.audit_state, intent_persisted=ex.intent_persisted,
                  business_success_claimed=ex.business_success_claimed,
                  retry_state=recovered.value.audit_state, exact_receipt=recovered.value.receipt_hash)
