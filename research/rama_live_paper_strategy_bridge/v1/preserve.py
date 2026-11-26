"""Preserve the previous mission and bind every newly inherited sealed byte."""
import json,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'outputs/rama_live_paper_strategy_bridge/v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def capture():
    from research.rama_live_hmm_qualification.v1.finalize import verify as prior
    prior()
    old=read(ROOT/'outputs/rama_live_hmm_qualification/v1/preservation_baseline.json')
    sealpath=ROOT/'outputs/rama_live_hmm_qualification/v1/completion_receipt.json'
    hashes=old['sha256']|read(sealpath)['sha256']
    hashes[str(sealpath.relative_to(ROOT))]=sha(sealpath)
    with (OUT/'preservation_baseline.json').open('x') as f:
        json.dump(dict(sha256=hashes,env_metadata=old['env_metadata']),f,indent=2)
def verify():
    from research.rama_live_hmm_qualification.v1.preserve import verify as prior
    state=prior();b=read(OUT/'preservation_baseline.json')
    bad=[p for p,h in b['sha256'].items() if sha(ROOT/p)!=h]
    if bad:raise ValueError('PROTECTED_BYTES_CHANGED:'+repr(bad))
    state.update(protected_files=len(b['sha256']),HMM_mission_preserved=True)
    return state
if __name__=='__main__':capture()
