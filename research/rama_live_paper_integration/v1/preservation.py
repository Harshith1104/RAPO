"""Preserve earlier byte seals, credentials metadata and genuine research state."""
import hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'outputs/rama_live_paper_integration/v1'
def verify():
    baseline=json.loads((OUT/'preservation_baseline.json').read_text())
    changed=[name for name,expected in baseline['sha256'].items()
             if not (ROOT/name).is_file() or hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=expected]
    if changed:raise ValueError('PROTECTED_FILES_CHANGED:'+repr(changed))
    metadata=(ROOT/'.env').stat()
    if any(getattr(metadata,k)!=v for k,v in baseline['env_metadata_only'].items()):raise ValueError('CREDENTIAL_METADATA_CHANGED')
    from research.btp_hmm_contribution.v1.finalize import preservation,verify as verify_prior_completion
    state=preservation();verify_prior_completion()
    return dict(status='PASS',protected_files=len(baseline['sha256']),changed=[],runtime_files=state['runtime_files'],
                ledger=state['ledger'],recorder=state['recorder'],credentials_read=False,credential_metadata_unchanged=True,
                frozen_Ridge_sha256=state['frozen_Ridge_sha256'],candidate_protocol_hash=state['candidate_protocol_hash'],
                prior_completion_seal_verified=True)
if __name__=='__main__':print(json.dumps(verify(),sort_keys=True))
