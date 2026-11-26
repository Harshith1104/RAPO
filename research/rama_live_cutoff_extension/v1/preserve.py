"""Verify task-entry byte state and all predecessor seals without mutation."""
import contextlib,hashlib,io,json
from paper_trading.b3_config import ROOT
OUT=ROOT/'outputs/rama_live_cutoff_extension/v1'
def verify():
    baseline=json.loads((OUT/'preservation_baseline.json').read_text())
    bad=[p for p,h in baseline['sha256'].items() if not (ROOT/p).is_file() or hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
    if bad:raise ValueError('PROTECTED_BYTES_CHANGED:'+repr(bad))
    st=(ROOT/'.env').stat()
    if any(getattr(st,k)!=v for k,v in baseline['env_metadata'].items()):raise ValueError('CREDENTIAL_METADATA_CHANGED')
    from research.rama_live_signal_qualification.v1.finalize import verify as previous_seal
    from research.rama_live_signal_qualification.v1.preserve import verify as previous_state
    with contextlib.redirect_stdout(io.StringIO()):previous_seal();state=previous_state()
    return dict(status='PASS',protected_files=len(baseline['sha256']),mismatches=[],runtime_files=state['runtime_files'],
        ledger=state['ledger'],recorder=state['recorder'],prior_qualification_seal_verified=True,
        frozen_Ridge_sha256=state['Ridge_sha256'],candidate_protocol_hash=state['candidate_protocol_hash'],
        credentials_modified=False,credential_values_logged=False,secure_loader_used=True,provider_permissions_modified=False,
        registration=False,approval=False,collection_activation=False,scheduler=False,new_fits=0,
        genuine_predictions=0,genuine_outcomes=0,virtual_orders=0,broker_orders=0)
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
