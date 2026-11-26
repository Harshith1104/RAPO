"""Exclusive AX1 outputs and read-only protected-state checkpoints."""
import hashlib
import json
import sqlite3
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/rama_x_ax1/v1'

def read(path):return json.loads(Path(path).read_text())
def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def canonical(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def write_json(path,value):
    path=Path(path)
    if not path.resolve().is_relative_to(OUT.resolve()):raise PermissionError('AX1_OUTPUT_NAMESPACE_REQUIRED')
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def write_frame(path,frame):
    path=Path(path)
    if not path.resolve().is_relative_to(OUT.resolve()):raise PermissionError('AX1_OUTPUT_NAMESPACE_REQUIRED')
    if path.exists():raise FileExistsError(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.suffix=='.parquet':frame.to_parquet(path,index=False)
    else:frame.to_csv(path,index=False)
def compare(files):
    wrong=[name for name,h in files.items() if not (ROOT/name).is_file() or digest(ROOT/name)!=h]
    return dict(total=len(files),matched=len(files)-len(wrong),mismatches=wrong)
def env_stat():
    s=(ROOT/'.env').stat();return dict(mode=s.st_mode,size=s.st_size,mtime_ns=str(s.st_mtime_ns),inode=s.st_ino)
def ledger_state():
    path=ROOT/'paper_trading/runtime/prospective-b45.sqlite3'
    if any(Path(str(path)+s).exists() for s in ['-wal','-shm','-journal']):raise RuntimeError('REQUIRE_QUIESCENT_LEDGER')
    with sqlite3.connect(path.as_uri()+'?mode=ro&immutable=1',uri=True) as c:
        c.execute('PRAGMA query_only=ON');c.row_factory=sqlite3.Row;rows=list(c.execute('SELECT * FROM events ORDER BY seq'))
    previous='0'*64;types={};mode=None
    for i,row in enumerate(rows,1):
        d=dict(row);p=json.loads(d['payload']);body={k:d[k] for k in ['seq','event_key','kind','created_at']}
        body.update(payload=p,previous_hash=previous)
        assert d['seq']==i and d['previous_hash']==previous and canonical(body)==d['record_hash']
        previous=d['record_hash'];types[d['kind']]=types.get(d['kind'],0)+1
        if d['kind']=='MODE':mode=p
    return dict(events=len(rows),head=previous,types=types,mode=mode,predictions=sum(n for k,n in types.items() if k in ['PREDICTION','B491_PREDICTION','SCORE']),outcomes=sum(n for k,n in types.items() if k in ['OUTCOME','B491_OUTCOME']))
def controls():
    values={p:read(ROOT/p) for p in ['outputs/b4_9_1/v1/recorder_OFF_revision4.json','outputs/b4_9_3/v1/candidate_recorder_OFF.json','outputs/b4_9_5/v1/candidate_recorder_OFF.json']}
    for c in values.values():
        assert c['mode']=='OFF' and c['paused'] and all(c.get(k) is None for k in ['design_approval','passive_approval','first_signal','review_ack'])
        assert digest(c['protocol_file'])==c['protocol_sha256']
    p=read(ROOT/'outputs/b4_9_5/v1/candidate_protocol_revision6.json')
    assert not any(p['safety_candidate'][k] for k in ['registered','approved','activation'])
    assert read(ROOT/'outputs/b4_9_6/v1/final_safety_verdict.json')['verdict']=='FAIL'
    return dict(real_configs=values,candidate6=dict(protocol_hash=canonical(p),processing_hash=canonical(p['processing']),registered=False,approved=False),safety='B496_FAIL_UNREPAIRED')
def checkpoint():
    old=read(ROOT/'outputs/b4_9_6/v1/audit_before.json');seal=read(ROOT/'outputs/b4_9_6/v1/completion_receipt.json')
    files=dict(old['files']);files.update(seal['sha256']);name='outputs/b4_9_6/v1/completion_receipt.json';files[name]=digest(ROOT/name)
    assert not compare(files)['mismatches'] and not compare(old['runtime'])['mismatches']
    state=ledger_state();assert state['events']==47 and state['predictions']==state['outcomes']==0 and state['mode']['mode']=='OFF'
    write_json(OUT/'before.json',dict(recorded_at=datetime.now(timezone.utc).isoformat(),files=files,runtime=old['runtime'],ledger=state,env_metadata=env_stat(),env_contents_not_read_or_hashed=True,controls=controls()))
def preservation():
    b=read(OUT/'before.json');state=ledger_state()
    result=dict(protected=compare(b['files']),runtime=compare(b['runtime']),ledger=state,ledger_unchanged=state==b['ledger'],
        runtime_file_set_unchanged=set(b['runtime'])=={str(p.relative_to(ROOT)) for p in (ROOT/'paper_trading/runtime').rglob('*') if p.is_file()},env_metadata_unchanged=env_stat()==b['env_metadata'],env_contents_not_read_or_hashed=True,controls=controls())
    result['prior_seals']={tag:compare(read(ROOT/path)['sha256']) for tag,path in [('B495','outputs/b4_9_5/v1/completion_receipt.json'),('B496','outputs/b4_9_6/v1/completion_receipt.json')]}
    assert not result['protected']['mismatches'] and not result['runtime']['mismatches'] and result['ledger_unchanged'] and result['runtime_file_set_unchanged'] and result['env_metadata_unchanged']
    assert all(not v['mismatches'] for v in result['prior_seals'].values())
    return result

if __name__=='__main__':checkpoint()
