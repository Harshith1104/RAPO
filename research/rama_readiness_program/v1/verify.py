"""Read-only closed-package verifier. No network, collector initialization or writes."""
from common import *
from collector import InactiveCollector
from rank_entrypoint import review


def main():
    seals=[check_seal(out/'completion_receipt.json') for out in [A,B]]
    rank=review(A/'proposed_registration_payload_DRAFT.json')
    synthetic=InactiveCollector.verify_existing(B/'scratch/demo',capture_class='SYNTHETIC_QA')
    exposed=InactiveCollector.verify_existing(B/'scratch/demo_historical',capture_class='RETROSPECTIVE_EXPOSED')
    assert len(synthetic)==len(exposed)==1
    assert all(e['payload']['qualified'] is False for e in synthetic+exposed)
    from research.safety_stabilization.storage import Ledger
    qa=Ledger.readonly(A/'scratch/entrypoint_demo/NEVER_CREATED.sqlite3')
    assert qa.test is True and len(qa.events())==2
    off=read(B/'collector_OFF.json')
    assert off['mode']=='OFF' and off['forward_enabled'] is False
    assert not off['network_transport_implemented'] and not off['prediction_recording_implemented'] and not off['scheduler_implemented']
    protocol=read(B/'prospective_momentum_protocol_PROPOSED.json')
    binding=read(B/'implementation_and_protocol_bindings.json')
    assert digest(B/'prospective_momentum_protocol_PROPOSED.json')==binding['prospective_protocol_file_sha256']
    assert all(v is False for v in protocol['authority'].values())
    for r in read(B/'policy_source_receipts.json'):
        if r.get('file'):assert digest(ROOT/r['file'])==r['sha256']
    print(canonical(dict(verified_at_utc=now(),seals=seals,rank=rank,
        collector='OFF_INACTIVE',synthetic_source_events=len(synthetic),exposed_source_events=len(exposed),
        qualified_forward_observations=0,models_fitted=0,network_calls=0,writes=0)))


if __name__=='__main__':main()
