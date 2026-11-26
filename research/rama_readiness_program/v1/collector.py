"""INACTIVE local source archive. No transport, scheduling or prediction API.

Only synthetic and already-exposed samples can be persisted, strictly below this
mission's scratch directory. Raw objects and intents commit before finalization;
manifest events and acknowledgements commit together. Restart explicitly resumes
pending intents. SQLite triggers/chain checks detect ordinary mutation; they do
not protect against an administrator rewriting the entire archive.
"""
import hashlib
import json
import sqlite3
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from common import B,canonical,sha,now
from validation import validate

ALLOWED_CLASSES={'SYNTHETIC_QA','RETROSPECTIVE_EXPOSED'}
ALLOWED_META={'kind','logical_key','format','source_url','embedded_date','version_label','amends','http_status'}
KINDS={'MASTER','BARS','ACTIONS','STATUS','EXIT','CALENDAR'}


def scratch_root(path):
    p=Path(path).absolute()
    if p.is_symlink() or any(x.is_symlink() for x in p.parents):raise PermissionError('SCRATCH_SYMLINK_FORBIDDEN')
    p=p.resolve()
    if p==B/'scratch' or not p.is_relative_to(B/'scratch'):raise PermissionError('MISSION_SCRATCH_ONLY')
    return p


def instant(s):
    t=datetime.fromisoformat(s)
    if t.tzinfo is None:raise ValueError('TIMEZONE_REQUIRED')
    return t.astimezone(timezone.utc)


class InactiveCollector:
    @classmethod
    def verify_existing(cls,root,*,capture_class):
        if capture_class not in ALLOWED_CLASSES:raise PermissionError('FORWARD_COLLECTION_DISABLED')
        obj=object.__new__(cls);obj.root=scratch_root(root);obj.capture_class=capture_class;obj.path=obj.root/'source_archive.sqlite3'
        if obj.path.is_symlink() or not obj.path.is_file():raise ValueError('EXISTING_CLOSED_ARCHIVE_REQUIRED')
        if any(Path(str(obj.path)+s).exists() for s in ['-journal','-wal','-shm']):raise ValueError('QUIESCENT_ARCHIVE_REQUIRED')
        with sqlite3.connect(obj.path.as_uri()+'?mode=ro&immutable=1',uri=True) as c:
            c.row_factory=sqlite3.Row;c.execute('PRAGMA query_only=ON');return obj._verify(c)

    def __init__(self,root,*,capture_class):
        if capture_class not in ALLOWED_CLASSES:raise PermissionError('FORWARD_COLLECTION_DISABLED')
        self.root=scratch_root(root);self.capture_class=capture_class;self.path=self.root/'source_archive.sqlite3'
        if self.path.is_symlink():raise PermissionError('ARCHIVE_SYMLINK_FORBIDDEN')
        self.root.mkdir(parents=True,exist_ok=True)
        c=self.connect()
        try:
            c.execute('BEGIN IMMEDIATE')
            tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")}
            if tables and tables!={'archive_meta','objects','intents','events','commits'}:raise ValueError('NOT_THIS_RESEARCH_ARCHIVE')
            for sql in [
                'CREATE TABLE IF NOT EXISTS archive_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)',
                'CREATE TABLE IF NOT EXISTS objects(sha256 TEXT PRIMARY KEY,raw BLOB NOT NULL)',
                'CREATE TABLE IF NOT EXISTS intents(request_key TEXT PRIMARY KEY,payload TEXT NOT NULL,intent_hash TEXT NOT NULL)',
                'CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY,request_key TEXT UNIQUE NOT NULL,payload TEXT NOT NULL,previous_hash TEXT NOT NULL,event_hash TEXT UNIQUE NOT NULL)',
                'CREATE TABLE IF NOT EXISTS commits(request_key TEXT PRIMARY KEY,event_hash TEXT UNIQUE NOT NULL)']:
                c.execute(sql)
            for table in ['archive_meta','objects','intents','events','commits']:
                for action in ['UPDATE','DELETE']:
                    c.execute(f"CREATE TRIGGER IF NOT EXISTS no_{table}_{action.lower()} BEFORE {action} ON {table} BEGIN SELECT RAISE(ABORT,'APPEND_ONLY'); END")
            for key,value in [('schema','RAMA_INACTIVE_SOURCE_ARCHIVE_V1'),('capture_class',capture_class),('forward_enabled','false')]:
                c.execute('INSERT OR IGNORE INTO archive_meta VALUES(?,?)',(key,value))
                if c.execute('SELECT value FROM archive_meta WHERE key=?',(key,)).fetchone()[0]!=value:raise PermissionError('ARCHIVE_CLASS_OR_SCHEMA_MISMATCH')
            self._verify(c);c.commit()
        except BaseException:c.rollback();raise
        finally:c.close()

    def connect(self):
        if self.capture_class not in ALLOWED_CLASSES:raise PermissionError('FORWARD_COLLECTION_DISABLED')
        if self.path!=scratch_root(self.root)/'source_archive.sqlite3' or self.path.is_symlink():raise PermissionError('ARCHIVE_DESTINATION_DRIFT')
        c=sqlite3.connect(self.path,timeout=20);c.row_factory=sqlite3.Row
        c.execute('PRAGMA busy_timeout=20000');c.execute('PRAGMA synchronous=FULL');return c

    def _verify(self,c):
        if c.execute("SELECT value FROM archive_meta WHERE key='capture_class'").fetchone()[0]!=self.capture_class:raise PermissionError('ARCHIVE_CLASS_OR_SCHEMA_MISMATCH')
        for r in c.execute('SELECT * FROM objects'):
            if hashlib.sha256(r['raw']).hexdigest()!=r['sha256']:raise ValueError('RAW_OBJECT_HASH_MISMATCH')
        intents={}
        for r in c.execute('SELECT * FROM intents'):
            d=json.loads(r['payload'])
            if d['capture_class']!=self.capture_class:raise PermissionError('INTENT_CLASS_MISMATCH')
            if sha(d)!=r['intent_hash'] or d['request_key']!=r['request_key']:raise ValueError('INTENT_HASH_MISMATCH')
            if c.execute('SELECT 1 FROM objects WHERE sha256=?',(d['body_sha256'],)).fetchone() is None:raise ValueError('INTENT_OBJECT_MISSING')
            intents[r['request_key']]=d
        previous='0'*64;events=[];last=None
        for i,r in enumerate(c.execute('SELECT * FROM events ORDER BY seq'),1):
            d=json.loads(r['payload']);body=dict(seq=r['seq'],request_key=r['request_key'],payload=d,previous_hash=previous)
            if r['seq']!=i or r['previous_hash']!=previous or sha(body)!=r['event_hash']:raise ValueError('MANIFEST_CHAIN_MISMATCH')
            intent=intents.get(r['request_key'])
            if intent is None or d['intent']!=intent:raise ValueError('EVENT_INTENT_MISMATCH')
            if instant(d['committed_at_utc'])<instant(intent['first_seen_at_utc']) or last and instant(d['committed_at_utc'])<last:raise ValueError('MANIFEST_CLOCK_REGRESSED')
            if d['qualified'] is not False or d['capture_class']!=self.capture_class:raise PermissionError('INACTIVE_ARCHIVE_CANNOT_QUALIFY_FORWARD_DATA')
            previous=r['event_hash'];last=instant(d['committed_at_utc']);events.append(body|dict(event_hash=previous))
        commits={r['request_key']:r['event_hash'] for r in c.execute('SELECT * FROM commits')}
        if commits!={r['request_key']:r['event_hash'] for r in events}:raise ValueError('ACK_MANIFEST_MISMATCH')
        return events

    def prepare(self,request_key,body,metadata):
        if not isinstance(body,bytes) or not 0<len(body)<=2000000:raise ValueError('RAW_BYTE_LIMIT')
        if not isinstance(request_key,str) or not request_key or len(request_key)>200:raise ValueError('REQUEST_KEY_REQUIRED')
        metadata=json.loads(canonical(metadata))
        if set(metadata)-ALLOWED_META:raise ValueError('CLIENT_CLOCK_OR_UNREVIEWED_METADATA_FORBIDDEN')
        if metadata.get('kind') not in KINDS or not metadata.get('logical_key') or not metadata.get('version_label'):raise ValueError('SOURCE_IDENTITY_REQUIRED')
        u=urlsplit(metadata.get('source_url',''))
        if u.scheme!='https' or not u.hostname or u.username or u.password or u.query or u.fragment:raise ValueError('PRECISE_PUBLIC_SOURCE_URL_REQUIRED')
        if any(t in canonical(metadata).lower() for t in ['access_token','bearer ','signed_url']):raise ValueError('CREDENTIAL_MATERIAL_FORBIDDEN')
        bodyhash=hashlib.sha256(body).hexdigest();semantic=sha(dict(capture_class=self.capture_class,body_sha256=bodyhash,metadata=metadata))
        c=self.connect()
        try:
            c.execute('BEGIN IMMEDIATE');events=self._verify(c)
            old=c.execute('SELECT payload FROM intents WHERE request_key=?',(request_key,)).fetchone()
            if old:
                value=json.loads(old[0])
                if value['semantic_hash']!=semantic:raise ValueError('IDEMPOTENCY_CONFLICT')
                c.rollback();return value
            amends=metadata.get('amends')
            if amends:
                target=next((r for r in events if r['event_hash']==amends),None)
                if target is None:raise ValueError('AMENDMENT_REFERENCE_UNKNOWN')
                prior=target['payload']['intent']['metadata']
                if any(prior.get(k)!=metadata.get(k) for k in ['kind','logical_key']):raise ValueError('AMENDMENT_SCOPE_MISMATCH')
            current=c.execute('SELECT COALESCE(SUM(length(raw)),0) FROM objects').fetchone()[0]
            additional=0 if c.execute('SELECT 1 FROM objects WHERE sha256=?',(bodyhash,)).fetchone() else len(body)
            if current+additional>64000000:raise ValueError('SCRATCH_ARCHIVE_BYTE_CAP')
            intent=dict(request_key=request_key,capture_class=self.capture_class,body_sha256=bodyhash,metadata=metadata,semantic_hash=semantic,first_seen_at_utc=now())
            c.execute('INSERT OR IGNORE INTO objects VALUES(?,?)',(bodyhash,body))
            c.execute('INSERT INTO intents VALUES(?,?,?)',(request_key,canonical(intent),sha(intent)))
            c.commit();return intent
        except BaseException:c.rollback();raise
        finally:c.close()

    def finalize(self,request_key):
        c=self.connect()
        try:
            c.execute('BEGIN IMMEDIATE');events=self._verify(c)
            old=next((r for r in events if r['request_key']==request_key),None)
            if old:c.rollback();return old
            row=c.execute('SELECT payload FROM intents WHERE request_key=?',(request_key,)).fetchone()
            if row is None:raise ValueError('REQUEST_NOT_PREPARED')
            intent=json.loads(row[0]);raw=c.execute('SELECT raw FROM objects WHERE sha256=?',(intent['body_sha256'],)).fetchone()[0]
            verdict=validate(raw,intent['metadata'])
            if intent['metadata'].get('http_status',200)!=200:verdict=dict(verdict,format_status='REJECTED',errors=verdict['errors']+['HTTP_UNSUCCESSFUL'])
            payload=dict(intent=intent,validation=verdict,committed_at_utc=now(),capture_class=self.capture_class,qualified=False,
                source_class='SYNTHETIC' if self.capture_class=='SYNTHETIC_QA' else 'EXPOSED_RETROSPECTIVE',genuine_prediction=False,genuine_outcome=False)
            event=dict(seq=len(events)+1,request_key=request_key,payload=payload,previous_hash=events[-1]['event_hash'] if events else '0'*64)
            if events and instant(payload['committed_at_utc'])<instant(events[-1]['payload']['committed_at_utc']):raise ValueError('MANIFEST_CLOCK_REGRESSED')
            event['event_hash']=sha(event)
            c.execute('INSERT INTO events VALUES(?,?,?,?,?)',(event['seq'],request_key,canonical(payload),event['previous_hash'],event['event_hash']))
            c.execute('INSERT INTO commits VALUES(?,?)',(request_key,event['event_hash']))
            c.commit();return event
        except BaseException:c.rollback();raise
        finally:c.close()

    def ingest(self,request_key,body,metadata):
        self.prepare(request_key,body,metadata);return self.finalize(request_key)

    def recover(self,*,limit=64):
        if not isinstance(limit,int) or not 1<=limit<=64:raise ValueError('BOUNDED_RECOVERY_REQUIRED')
        with self.connect() as c:
            self._verify(c)
            pending=[r[0] for r in c.execute('SELECT request_key FROM intents WHERE request_key NOT IN (SELECT request_key FROM commits) ORDER BY rowid LIMIT ?',(limit,))]
        return [self.finalize(key) for key in pending]

    def events(self):
        with self.connect() as c:return self._verify(c)

    def as_of(self,cutoff):
        cut=instant(cutoff)
        # Conservative usable availability requires both observation and durable
        # validated manifest commit. All versions returned, never auto-resolved.
        return [e for e in self.events() if instant(e['payload']['intent']['first_seen_at_utc'])<cut and instant(e['payload']['committed_at_utc'])<cut]

    def record_prediction(self,*args,**kwargs):raise PermissionError('RESEARCH_PREDICTION_RECORDING_DISABLED')
    def acquire(self,*args,**kwargs):raise PermissionError('NETWORK_ACQUISITION_DISABLED')
