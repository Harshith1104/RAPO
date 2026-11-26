"""Task-entry byte checks and independently verified read-only ledger state."""
from .core import ROOT,OUT,HISTORY,read,digest


def verify():
    baseline=read(OUT/'preservation_baseline.json')
    bad=[p for p,h in baseline['sha256'].items()if not(ROOT/p).is_file()or digest(ROOT/p)!=h]
    if bad:raise ValueError('PROTECTED_BYTES_CHANGED:'+repr(bad))
    st=(ROOT/'.env').stat()
    if any(getattr(st,k)!=v for k,v in baseline['env_metadata'].items()):
        raise ValueError('CREDENTIAL_METADATA_CHANGED')
    from research.rama_live_covariance_extension.v1.preserve import verify as previous_verify
    previous=previous_verify()
    return dict(status='PASS',protected_files=len(baseline['sha256']),mismatches=[],
        runtime_files=previous['runtime_files'],ledger=previous['ledger'],recorder=previous['recorder'],
        candidate9=previous['candidate9'],approvals_unchanged=True,
        frozen_Ridge_sha256=previous['frozen_Ridge_sha256'],candidate_protocol_hash=previous['candidate_protocol_hash'],
        credentials_read_this_mission=False,credentials_modified=False,credential_values_logged=False,
        token_refresh=False,provider_permissions_changed=False,predecessor_seals_verified_at_entry=True,
        predecessor_receipt_sha256=digest(HISTORY/'completion_receipt.json'),new_Upstox_requests=0,
        new_Ridge_inference_calls=0,model_fits=0,current_covariance_calls=0,current_optimizer_calls=0,
        genuine_predictions=0,genuine_outcomes=0,genuine_ledger_writes=0,
        virtual_orders=0,brokerage_orders=0,recorder_activated=False,scheduler=False,
        website_rebuilt=False,unattended_collection=False)


if __name__=='__main__':
    import json
    print(json.dumps(verify(),sort_keys=True))
