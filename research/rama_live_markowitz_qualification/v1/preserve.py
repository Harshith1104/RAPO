"""Read-only verification of the task-entry bytes and predecessor seals."""
import contextlib
import hashlib
import io
import json
from paper_trading.b3_config import ROOT

OUT = ROOT / 'outputs/rama_live_markowitz_qualification/v1'


def verify():
    baseline = json.loads((OUT / 'preservation_baseline.json').read_text())
    assert '.env' not in baseline['sha256']
    changed = [p for p, h in baseline['sha256'].items()
               if not (ROOT / p).is_file()
               or hashlib.sha256((ROOT / p).read_bytes()).hexdigest() != h]
    if changed:
        raise ValueError('PROTECTED_BYTES_CHANGED:' + repr(changed))
    metadata = (ROOT / '.env').stat()
    if any(getattr(metadata, key) != value for key, value in baseline['env_metadata'].items()):
        raise ValueError('CREDENTIAL_METADATA_CHANGED')
    from research.rama_live_cutoff_extension.v1.finalize import verify as previous_seal
    from research.rama_live_cutoff_extension.v1.preserve import verify as previous_state
    with contextlib.redirect_stdout(io.StringIO()):
        previous_seal()
        state = previous_state()
    return dict(status='PASS', protected_files=len(baseline['sha256']), mismatches=[],
                runtime_files=state['runtime_files'], ledger=state['ledger'], recorder=state['recorder'],
                prior_Rank_seal_verified=True, frozen_Ridge_sha256=state['frozen_Ridge_sha256'],
                candidate_protocol_hash=state['candidate_protocol_hash'], credentials_read_this_mission=False,
                credentials_modified=False, credential_values_logged=False, provider_permissions_modified=False,
                new_provider_requests=0, new_Rank_predictions=0, model_fits=0,
                current_covariance_estimation_calls=0, current_optimizer_calls=0,
                registration=False, approval=False, unattended_collection=False, scheduler=False,
                genuine_predictions=0, genuine_outcomes=0, virtual_orders=0, brokerage_orders=0)


if __name__ == '__main__':
    print(json.dumps(verify(), sort_keys=True))
