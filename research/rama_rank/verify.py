"""Executed regression receipts, with the known security-ignore mismatch retained."""
import json,subprocess,sys,os
from datetime import datetime,timezone
from research.nse_data_recovery.controls import json_new,digest
from .data import ROOT,OUT

def verify(files):
    if any(str(p).startswith('.env') for p in files):raise ValueError('private configuration cannot be hashed')
    bad=[str(p) for p,h in files.items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    return dict(total=len(files),unchanged=len(files)-len(bad),changed=bad)

def integrity():
    original=json.loads((ROOT/'outputs/b0/v1/protected_before.json').read_text())['files']
    b4=json.loads((ROOT/'outputs/b4/v1/partial_handoff_receipt.json').read_text())['sha256']
    rama=json.loads((ROOT/'outputs/b4_2/v2/completion_receipt.json').read_text())['sha256']
    before=json.loads((ROOT/'outputs/b3_1/v1/before.json').read_text())['env_metadata_only']
    st=(ROOT/'.env').stat()
    # Only metadata, never bytes/hash of private configuration.
    env=dict(mode=st.st_mode & 0o777,size=st.st_size,inode=st.st_ino,mtime_ns=str(st.st_mtime_ns))
    return dict(recorded_at=datetime.now(timezone.utc).isoformat(),original=verify(original),b4=verify(b4),rama_x=verify(rama),
                env_metadata_unchanged=all(str(env[k])==str(v) for k,v in before.items() if k in env),
                private_config_never_read_or_hashed=True,preservation_manifests_not_rebased=True,
                expected_changes=['paper_trading/frontend/src/QuantTerminal.tsx','paper_trading/frontend/dist/*'],
                known_preexisting_mismatch='.gitignore (secure .env ignore preserved)')

def main(tag=''):
    commands=[('python_tests.log',[sys.executable,'-m','pytest','tests','research','paper_trading/tests','-q']),
              ('frontend_tests.log',['npm','--prefix','paper_trading/frontend','test']),
              ('frontend_build.log',['npm','--prefix','paper_trading/frontend','run','build']),
              ('cpp_release.log',['ctest','--test-dir','hft_engine/build-release','--output-on-failure'])]
    receipts=[]
    for name,cmd in commands:
        name=tag+name
        with (OUT/name).open('x') as log:
            p=subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        receipts.append(dict(command=cmd,exit_code=p.returncode,log=name,sha256=digest(OUT/name)))
        print(name,'exit',p.returncode,flush=True)
    json_new(OUT/(tag+'regression_receipt.json'),dict(recorded_at=datetime.now(timezone.utc).isoformat(),commands=receipts))
    json_new(OUT/(tag+'archive_integrity.json'),integrity())

if __name__=='__main__':main()
