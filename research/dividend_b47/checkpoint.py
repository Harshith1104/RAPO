"""Preserve existing seals, research, runtime and secret metadata before work."""
import json
from pathlib import Path
from paper_trading.b3_config import ROOT
from research.nse_data_recovery.controls import digest,json_new

OUT=ROOT/'outputs/b4_7/v1'
SEALS=[('B43','outputs/b4_3/v2/completion_receipt.json','sha256'),('B44','outputs/b4_4/v1/completion_receipt.json','files'),('B45','outputs/b4_5/v1/completion_receipt.json','sha256'),('B46','outputs/b4_6/v2/completion_receipt.json','sha256')]

def compare(files):
    bad=[p for p,h in files.items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    return dict(total=len(files),matched=len(files)-len(bad),mismatches=bad)

def metadata():
    s=(ROOT/'.env').stat()
    return dict(mode=s.st_mode,size=s.st_size,mtime_ns=str(s.st_mtime_ns),inode=s.st_ino)

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    files={};seals={}
    for name,path,key in SEALS:
        value=json.loads((ROOT/path).read_text())[key];seals[name]=compare(value)
        assert not seals[name]['mismatches'],seals[name]
        files.update(value);files[path]=digest(ROOT/path)
    # Include the older acquisition bytes, archived return inputs and reports.
    for directory in ['outputs/b4_6/v1','research_data/free_sources','outputs/nse_a3_5_direct','outputs/b4_2','outputs/b4_3','outputs/b4_4','outputs/b4_5']:
        files.update({str(p.relative_to(ROOT)):digest(p) for p in (ROOT/directory).rglob('*') if p.is_file()})
    for pattern in ['B4_*.md','A3_*.md']:
        files.update({p.name:digest(p) for p in ROOT.glob(pattern)})
    runtime={str(p.relative_to(ROOT)):digest(p) for p in (ROOT/'paper_trading/runtime').glob('*') if p.is_file()}
    json_new(OUT/'before.json',dict(files=files,seals=seals,runtime=runtime,env_metadata=metadata(),env_contents_not_read=True))
    print(json.dumps(dict(seals=seals,protected=len(files),runtime=len(runtime))))

if __name__=='__main__':main()
