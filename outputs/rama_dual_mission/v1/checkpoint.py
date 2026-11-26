"""Coordinator-owned stdlib byte/chain checks;no implementation reporter reuse."""
import hashlib,json,sqlite3,sys
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
def read(f):return json.loads(Path(f).read_text())
def digest(f):
    h=hashlib.sha256()
    with Path(f).open('rb') as stream:
        for b in iter(lambda:stream.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def canonical(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def compare(files):
    wrong=[p for p,h in files.items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
    return dict(total=len(files),matched=len(files)-len(wrong),mismatches=wrong)
def new(name,data):
    with (OUT/name).open('x') as f:json.dump(data,f,indent=2,allow_nan=False);f.write('\n')
def environment_metadata():
    s=(ROOT/'.env').stat();return dict(mode=s.st_mode,size=s.st_size,mtime_ns=str(s.st_mtime_ns),inode=s.st_ino)
def ledger():
    p=ROOT/'paper_trading/runtime/prospective-b45.sqlite3'
    assert not any(Path(str(p)+s).exists() for s in ['-wal','-shm','-journal'])
    with sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True) as c:
        c.execute('PRAGMA query_only=ON');c.row_factory=sqlite3.Row;rows=list(c.execute('SELECT * FROM events ORDER BY seq'))
    head='0'*64;types={};mode=None
    for i,row in enumerate(rows,1):
        d=dict(row);q=json.loads(d['payload']);body={k:d[k] for k in ['seq','event_key','kind','created_at']};body.update(payload=q,previous_hash=head)
        assert d['seq']==i and head==d['previous_hash'] and canonical(body)==d['record_hash']
        head=d['record_hash'];types[d['kind']]=types.get(d['kind'],0)+1
        if d['kind']=='MODE':mode=q
    return dict(events=len(rows),head=head,types=types,mode=mode,predictions=sum(n for k,n in types.items() if k in ['PREDICTION','B491_PREDICTION','SCORE']),outcomes=sum(n for k,n in types.items() if k in ['OUTCOME','B491_OUTCOME']))
def controls():
    paths=['outputs/b4_9_1/v1/active_registry.json','outputs/b4_9_1/v1/recorder_OFF_revision4.json','outputs/b4_9_3/v1/candidate_recorder_OFF.json','outputs/b4_9_5/v1/candidate_recorder_OFF.json']
    d={p:read(ROOT/p) for p in paths}
    assert d[paths[0]]['approval'] is d[paths[0]]['activation'] is False
    for name in paths[1:]:
        q=d[name];assert q['mode']=='OFF' and q['paused'] and all(q.get(k) is None for k in ['first_signal','design_approval','passive_approval','review_ack'])
        assert digest(q['protocol_file'])==q['protocol_sha256']
    p=read(ROOT/'outputs/b4_9_5/v1/candidate_protocol_revision6.json');model=p['model']
    assert digest(model['file'])==model['file_sha256']
    return dict(files=d,model=model,candidate6_hash=canonical(p),candidate6_processing_hash=canonical(p['processing']))
def baseline():
    b=read(ROOT/'outputs/rama_x_ax1/v1/before.json');s=read(ROOT/'outputs/rama_x_ax1/v1/completion_receipt.json')
    files=dict(b['files']);files.update(s['sha256']);name='outputs/rama_x_ax1/v1/completion_receipt.json';files[name]=digest(ROOT/name)
    assert not compare(files)['mismatches'] and not compare(b['runtime'])['mismatches']
    state=ledger();assert state['events']==47 and state['predictions']==state['outcomes']==0 and state['mode']['mode']=='OFF'
    new('before.json',dict(recorded_at=datetime.now(timezone.utc).isoformat(),files=files,runtime=b['runtime'],ledger=state,controls=controls(),env_metadata=environment_metadata(),env_contents_not_read_or_hashed=True))
    print(json.dumps(dict(protected=len(files),runtime=len(b['runtime']),ledger=state)))
def verify():
    b=read(OUT/'before.json');state=ledger()
    result=dict(recorded_at=datetime.now(timezone.utc).isoformat(),protected=compare(b['files']),runtime=compare(b['runtime']),ledger=state,ledger_unchanged=state==b['ledger'],controls_unchanged=controls()==b['controls'],env_metadata_unchanged=environment_metadata()==b['env_metadata'],env_contents_not_read_or_hashed=True,
        runtime_file_set_unchanged=set(b['runtime'])=={str(p.relative_to(ROOT)) for p in (ROOT/'paper_trading/runtime').rglob('*') if p.is_file()},prior_seals={})
    for tag,path in [('B491','outputs/b4_9_1/v1/completion_receipt.json'),('B492','outputs/b4_9_2/v1/completion_receipt.json'),('B493','outputs/b4_9_3/v1/completion_receipt.json'),('B494','outputs/b4_9_4/v1/completion_receipt.json'),('B495','outputs/b4_9_5/v1/completion_receipt.json'),('B496','outputs/b4_9_6/v1/completion_receipt.json'),('AX1','outputs/rama_x_ax1/v1/completion_receipt.json')]:result['prior_seals'][tag]=compare(read(ROOT/path)['sha256'])
    assert not result['protected']['mismatches'] and not result['runtime']['mismatches']
    assert all(result[k] for k in ['ledger_unchanged','controls_unchanged','env_metadata_unchanged','runtime_file_set_unchanged'])
    assert all(not v['mismatches'] for v in result['prior_seals'].values())
    return result
if __name__=='__main__':
    if sys.argv[1:]==['baseline']:baseline()
    elif sys.argv[1:]==['verify']:print(json.dumps(verify()))
    elif sys.argv[1:]==['final']:r=verify();new('preservation_final.json',r);print(json.dumps(r))
    else:raise SystemExit('baseline,verify or final')
