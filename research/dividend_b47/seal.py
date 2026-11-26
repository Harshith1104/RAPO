"""Post-process seal after the finalizer and its stdout stream have closed.

The first receipt accidentally captured finalization.log before its final
stdout print. Preserve that receipt and disclose the exact mismatch; issue a
superseding seal over the quiescent files, never rewrite historical evidence.
Run directly, without redirecting stdout into the directory being sealed.
"""
import json,socket
from paper_trading.b3_config import ROOT
from research.nse_data_recovery.controls import digest,json_new
from research.prospective_b45.ledger import clock
from .checkpoint import OUT,compare,metadata

def main():
    initial=OUT/'completion_receipt.json';r=json.loads(initial.read_text());check=compare(r['sha256'])
    assert check['mismatches']==['outputs/b4_7/v1/finalization.log'],check
    before=json.loads((OUT/'before.json').read_text())
    assert not compare(before['files'])['mismatches'] and not compare(before['runtime'])['mismatches'] and metadata()==before['env_metadata']
    for port in (8010,5174,9232):
        with socket.socket() as s:assert s.connect_ex(('127.0.0.1',port))!=0
    files=[ROOT/p for p in r['sha256']]+[initial,__import__('pathlib').Path(__file__)]
    bound={str(p.relative_to(ROOT)):digest(p) for p in sorted(set(files))}
    final=dict(r,schema_version='B47_COMPLETION_V2',recorded_at=clock().isoformat(),
        supersedes='outputs/b4_7/v1/completion_receipt.json',initial_receipt_sha256=digest(initial),
        seal_correction=dict(issue='Finalizer stdout log captured before its final print completed',initial_check=check,
            research_or_provider_payload_changes=False,original_receipt_preserved=True,final_log_now_closed_and_bound=True),sha256=bound)
    json_new(OUT/'completion_receipt_v2.json',final)
    verified=compare(bound);assert not verified['mismatches'];print(json.dumps(dict(final_seal='outputs/b4_7/v1/completion_receipt_v2.json',verification=verified)))

if __name__=='__main__':main()
