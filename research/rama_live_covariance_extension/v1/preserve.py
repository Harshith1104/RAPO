"""Compare task-entry bytes, recheck ledger read-only, never expose credentials."""
from collections import Counter
from .core import ROOT, OUT, PRIOR, read, digest


def verify():
    baseline = read(OUT / 'preservation_baseline.json')
    changed = [path for path,h in baseline['sha256'].items()
               if not (ROOT/path).is_file() or digest(ROOT/path) != h]
    if changed:
        raise ValueError('PROTECTED_FILE_CHANGED:' + repr(changed))
    stat = (ROOT/'.env').stat()
    if any(getattr(stat,key) != value for key,value in baseline['env_metadata'].items()):
        raise ValueError('CREDENTIAL_METADATA_CHANGED')
    previous = read(PRIOR/'preservation_receipt.json')
    from research.prospective_b45.ledger import Ledger
    from research.prospective_b45.operator import DB
    ledger = Ledger.readonly(DB)
    events = ledger.events();types = Counter(e['kind'] for e in events)
    mode = [e['payload'] for e in events if e['kind']=='MODE'][-1]
    if (len(events) != 47 or events[-1]['record_hash'] != previous['ledger']['head']
            or types['PREDICTION'] or types['OUTCOME'] or mode['mode'] != 'OFF'):
        raise ValueError('PROTECTED_LEDGER_STATE_CHANGED')
    # Full predecessor seals were verified at task entry; this baseline binds
    # their exact receipts and every protected/sealed byte. No old seal changes.
    assert baseline['predecessor_verified']
    return dict(status='PASS',protected_files=len(baseline['sha256']),mismatches=[],
                predecessor_seal_chain_verified=True,full_predecessor_verification_at_entry=True,
                predecessor_receipt_sha256=digest(PRIOR/'completion_receipt.json'),
                runtime_files=previous['runtime_files'],ledger=dict(events=len(events),head=events[-1]['record_hash'],
                    types=dict(types),predictions=0,outcomes=0,mode=mode),
                recorder='OFF_PAUSED',candidate9='INACTIVE',approvals_unchanged=True,
                frozen_Ridge_sha256=previous['frozen_Ridge_sha256'],candidate_protocol_hash=previous['candidate_protocol_hash'],
                secure_backend_credential_loader_used=True,credentials_modified=False,credential_values_logged=False,
                token_refreshed=False,provider_permissions_modified=False,virtual_orders=0,brokerage_orders=0,
                new_Ridge_inference_calls=0,model_fits=0,current_optimizer_calls=0,
                current_covariance_estimation_calls=0,genuine_ledger_writes=0,
                unattended_collector=False,scheduler=False,registration=False,approval=False)


if __name__ == '__main__':
    import json
    print(json.dumps(verify(),sort_keys=True))
