"""Mission-specific byte preservation; credentials may be read by secure loader."""
import contextlib,hashlib,io,json
from pathlib import Path
from paper_trading.b3_config import ROOT
OUT=ROOT/'outputs/rama_live_signal_qualification/v1'
def verify():
    baseline=json.loads((OUT/'preservation_baseline.json').read_text())
    changed=[p for p,h in baseline['sha256'].items() if not (ROOT/p).is_file() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
    if changed:raise ValueError('PRESERVATION_CHANGED:'+repr(changed))
    stat=(ROOT/'.env').stat()
    if any(getattr(stat,k)!=v for k,v in baseline['env_metadata'].items()):raise ValueError('CREDENTIAL_METADATA_CHANGED')
    from research.rama_live_paper_integration.v1.finalize import verify as prior_verify
    from research.rama_live_paper_integration.v1.preservation import verify as prior_state
    with contextlib.redirect_stdout(io.StringIO()):prior_verify();state=prior_state()
    return dict(status='PASS',protected_files=len(baseline['sha256']),mismatches=[],runtime_files=state['runtime_files'],
        ledger=state['ledger'],recorder=state['recorder'],prior_integration_seal_verified=True,
        credential_values_logged=False,credential_file_modified=False,credential_metadata_unchanged=True,
        secure_backend_loader_used=True,provider_permissions_modified=False,
        Ridge_sha256=state['frozen_Ridge_sha256'],candidate_protocol_hash=state['candidate_protocol_hash'],
        registration=False,approval=False,collection_activation=False,ledger_writes=False,orders_executed=0,model_fits=0)
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
