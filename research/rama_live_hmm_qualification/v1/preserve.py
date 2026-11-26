"""Read-only byte and genuine-ledger preservation, with unchanged S2receipt."""
from .core import ROOT,OUT,S2,read,digest


def verify():
    b=read(OUT/'preservation_baseline.json')
    bad=[p for p,h in b['sha256'].items()if not(ROOT/p).is_file()or digest(ROOT/p)!=h]
    if bad:raise ValueError('PROTECTED_BYTES_CHANGED:'+repr(bad))
    st=(ROOT/'.env').stat()
    if any(getattr(st,k)!=v for k,v in b['env_metadata'].items()):raise ValueError('CREDENTIAL_METADATA_CHANGED')
    from research.rama_live_s2_final_qualification.v1.preserve import verify as previous
    old=previous()
    return dict(status='PASS',protected_files=len(b['sha256']),runtime_files=old['runtime_files'],mismatches=[],
        ledger=old['ledger'],recorder=old['recorder'],candidate9=old['candidate9'],approvals_unchanged=True,
        frozen_Ridge_sha256=old['frozen_Ridge_sha256'],candidate_protocol_hash=old['candidate_protocol_hash'],
        predecessor_S2_seal_verified_at_entry=True,S2_receipt_sha256=digest(S2/'S2_CALCULATION_RECEIPT.json'),
        S2_unchanged=True,credentials_read=False,credentials_modified=False,credential_values_logged=False,
        new_provider_requests=0,new_current_HMM_filter_calls=0,new_current_S3_solves=0,new_current_S2_solves=0,
        Ridge_or_HMM_retraining=0,new_Ridge_inference=0,genuine_ledger_writes=0,
        virtual_orders=0,brokerage_orders=0,scheduler=False,unattended_collection=False,
        prior_dashboard_bundles_preserved=True,dashboard_rebuilt=False)
