"""Separate C++ process boundary. NOT used for B0 immediate-quote accounting.

Only the fixed existing synthetic demonstration binary can execute. No API
client can supply paths, arguments, market data or orders to this boundary.
"""
from pathlib import Path
import subprocess,tempfile,hashlib

def synthetic_engine_check():
    root=Path(__file__).resolve().parents[1]
    binary=root/'hft_engine/build-release/demo_exchange'
    with tempfile.TemporaryDirectory(prefix='btp-b0-cpp-') as scratch:
        result=subprocess.run([str(binary)],cwd=scratch,capture_output=True,text=True,timeout=15,check=True)
        journal=Path(scratch)/'demo_event_log.csv'
        return dict(status='ISOLATED_SYNTHETIC_CHECK',stdout=result.stdout,
                    journal_sha256=hashlib.sha256(journal.read_bytes()).hexdigest(),
                    used_for_paper_fills=False,exchange_rewritten=False)

if __name__=='__main__':
    import json
    print(json.dumps(synthetic_engine_check(),indent=2))
