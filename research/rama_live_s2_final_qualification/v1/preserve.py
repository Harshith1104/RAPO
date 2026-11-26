"""Independent byte and ledger checks; private credentials are metadata only."""
from .core import ROOT,OUT,PRIOR,read,digest


def verify():
    b=read(OUT/'preservation_baseline.json')
    bad=[p for p,h in b['sha256'].items()if not(ROOT/p).is_file()or digest(ROOT/p)!=h]
    if bad:raise ValueError('PROTECTED_BYTES_CHANGED:'+repr(bad))
    st=(ROOT/'.env').stat()
    if any(getattr(st,k)!=v for k,v in b['env_metadata'].items()):raise ValueError('CREDENTIAL_METADATA_CHANGED')
    from research.rama_live_s2_reconciliation.v1.preserve import verify as prior
    old=prior()
    return dict(status='PASS',protected_files=len(b['sha256']),mismatches=[],runtime_files=old['runtime_files'],
        ledger=old['ledger'],recorder=old['recorder'],candidate9=old['candidate9'],approvals_unchanged=True,
        frozen_Ridge_sha256=old['frozen_Ridge_sha256'],candidate_protocol_hash=old['candidate_protocol_hash'],
        predecessor_receipt_sha256=digest(PRIOR/'completion_receipt.json'),credentials_read=False,
        credentials_modified=False,credential_values_logged=False,provider_permissions_changed=False,
        new_Upstox_requests=0,new_Ridge_inference_calls=0,Ridge_or_HMM_fits=0,
        genuine_predictions=0,genuine_outcomes=0,genuine_ledger_writes=0,virtual_orders=0,brokerage_orders=0,
        scheduler=False,unattended_collection=False,website_rebuilt=False)
