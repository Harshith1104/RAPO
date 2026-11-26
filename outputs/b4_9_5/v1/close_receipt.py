"""Seal closed B495 files only; verify old checkpoint and real ledger again.

No stdout file under this directory may still be open for writing when called.
The seal excludes itself, following previous phase conventions.
"""
from datetime import datetime, timezone
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from research.safety_b495.report import OUT, digest, preservation, binding_review, new_json, read


def seal():
    final = read(OUT / 'final_engineering_verdict.json')
    assert final['safety_acceptance'] == 'PENDING_INDEPENDENT_RE_AUDIT'
    assert final['protocol_approval'] == 'NOT_GRANTED' and final['recorder'] == 'OFF'
    state, binding = preservation(), binding_review()
    files = [p for p in OUT.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    files += list((ROOT / 'research/safety_b495').glob('*.py'))
    files.append(ROOT / 'tests/test_safety_b495.py')
    hashes = {str(p.relative_to(ROOT)): digest(p) for p in sorted(files)}
    new_json('completion_receipt.json', dict(schema_version='B495_COMPLETION_V1',
        recorded_at=datetime.now(timezone.utc).isoformat(), engineering_verdict=final,
        protocol_hash=binding['protocol_hashes']['6'], processing_hash=binding['processing_hashes']['6'],
        preservation=state, sha256=hashes, self_hash_excluded=True,
        no_genuine_or_account_writes=True, no_trading=True, no_fit=True, no_provider_requests=True))


def verify():
    receipt = read(OUT / 'completion_receipt.json')
    wrong = [p for p, h in receipt['sha256'].items() if not (ROOT / p).is_file() or digest(ROOT / p) != h]
    assert not wrong, wrong
    preservation()
    binding_review()
    print(json.dumps(dict(sealed_files=len(receipt['sha256']), matched=len(receipt['sha256']),
                          old_checkpoint='UNCHANGED', recorder='OFF', genuine_predictions=0,
                          genuine_outcomes=0, independent_acceptance='PENDING_INDEPENDENT_RE_AUDIT')))


if __name__ == '__main__':
    if sys.argv[1:] == ['verify']:
        verify()
    elif not sys.argv[1:]:
        seal()
    else:
        raise SystemExit('Use no arguments to create once, or verify to check read-only')
