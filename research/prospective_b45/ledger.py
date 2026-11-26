"""Transactional append-only local commitments; hashes detect, not prevent admin tampering."""
import hashlib,json,sqlite3
from datetime import datetime,timezone
from pathlib import Path

def instant(value):
    d=datetime.fromisoformat(value) if isinstance(value,str) else value
    if d.tzinfo is None:raise ValueError('UTC-aware event instant required')
    return d.astimezone(timezone.utc)

def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(value):return hashlib.sha256(canonical(value).encode()).hexdigest()
def clock():return datetime.now(timezone.utc)

class Ledger:
    def __init__(self,path,*,test=False,now=clock):
        self.path=Path(path);self.now=now;self.test=test
        if self.path.is_symlink():raise ValueError('ledger symlink forbidden')
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c:
            tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if tables and not {'namespace','events'}.issubset(tables):raise ValueError('not a separate research ledger; existing database left unchanged')
            if tables and c.execute('SELECT kind FROM namespace').fetchone()[0]!=('DRY_RUN' if test else 'REAL_OBSERVATION'):raise ValueError('synthetic/real namespace mismatch')
            c.executescript('''CREATE TABLE IF NOT EXISTS namespace(id INTEGER PRIMARY KEY CHECK(id=1),kind TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT,event_key TEXT UNIQUE NOT NULL,kind TEXT NOT NULL,created_at TEXT NOT NULL,payload TEXT NOT NULL,previous_hash TEXT NOT NULL,record_hash TEXT NOT NULL UNIQUE);
            CREATE TRIGGER IF NOT EXISTS no_event_update BEFORE UPDATE ON events BEGIN SELECT RAISE(ABORT,'append only'); END;
            CREATE TRIGGER IF NOT EXISTS no_event_delete BEFORE DELETE ON events BEGIN SELECT RAISE(ABORT,'append only'); END;
            CREATE TRIGGER IF NOT EXISTS no_namespace_update BEFORE UPDATE ON namespace BEGIN SELECT RAISE(ABORT,'immutable namespace'); END;
            CREATE TRIGGER IF NOT EXISTS no_namespace_delete BEFORE DELETE ON namespace BEGIN SELECT RAISE(ABORT,'immutable namespace'); END;''')
            kind='DRY_RUN' if test else 'REAL_OBSERVATION'
            c.execute('INSERT OR IGNORE INTO namespace VALUES(1,?)',(kind,))
            if c.execute('SELECT kind FROM namespace').fetchone()[0]!=kind:raise ValueError('synthetic/real namespace mismatch')
        self.path.chmod(0o600)
    def connect(self):
        target=self.path.resolve().as_uri()+'?mode=ro' if getattr(self,'read_only',False) else self.path
        c=sqlite3.connect(target,timeout=20,uri=getattr(self,'read_only',False));c.row_factory=sqlite3.Row;c.execute('PRAGMA foreign_keys=ON');c.execute('PRAGMA busy_timeout=20000');return c
    @classmethod
    def readonly(cls,path):
        obj=object.__new__(cls);obj.path=Path(path);obj.now=clock;obj.read_only=True
        if obj.path.is_symlink() or not obj.path.is_file():raise ValueError('research ledger unavailable')
        with obj.connect() as c:
            kind=c.execute('SELECT kind FROM namespace').fetchone()[0]
            if kind not in ('DRY_RUN','REAL_OBSERVATION'):raise ValueError('invalid namespace')
            obj.test=kind=='DRY_RUN';obj._read(c)
        return obj
    @staticmethod
    def _read(c):
        rows=[];previous='0'*64;last=None
        for row in c.execute('SELECT * FROM events ORDER BY seq'):
            d=dict(row);p=json.loads(d['payload']);body=dict(seq=d['seq'],event_key=d['event_key'],kind=d['kind'],created_at=d['created_at'],payload=p,previous_hash=previous)
            if d['previous_hash']!=previous or sha(body)!=d['record_hash'] or (last and instant(d['created_at'])<last):raise ValueError('ledger integrity failure')
            last=instant(d['created_at']);previous=d['record_hash'];rows.append(body|dict(record_hash=previous))
        return rows
    def events(self):
        with self.connect() as c:return self._read(c)
    def append(self,kind,key,payload,*,expected_head=None,reuse_existing=False):
        # No arbitrary event timestamp is accepted; tests use an isolated injected clock.
        stamp=instant(self.now()).isoformat();canonical(payload)
        if any(s in canonical(payload).lower() for s in ('authorization','access_token','bearer ','signed_url')):raise ValueError('credential material forbidden')
        c=self.connect()
        try:
            c.execute('BEGIN IMMEDIATE');rows=self._read(c)
            existing=next((r for r in rows if r['event_key']==key),None)
            if existing:
                if reuse_existing and kind=='PREDICTION' and existing['kind']==kind:
                    c.rollback();return existing
                if existing['kind']!=kind or canonical(existing['payload'])!=canonical(payload):raise ValueError('idempotency conflict')
                c.rollback();return existing
            if expected_head is not None and expected_head!=(rows[-1]['record_hash'] if rows else '0'*64):raise ValueError('INPUT_SNAPSHOT_CHANGED_RETRY')
            if rows and instant(stamp)<instant(rows[-1]['created_at']):raise ValueError('backdated event rejected')
            seq=rows[-1]['seq']+1 if rows else 1;prev=rows[-1]['record_hash'] if rows else '0'*64
            body=dict(seq=seq,event_key=key,kind=kind,created_at=stamp,payload=payload,previous_hash=prev);digest=sha(body)
            c.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?)',(seq,key,kind,stamp,canonical(payload),prev,digest));c.commit()
            return body|dict(record_hash=digest)
        except Exception:c.rollback();raise
        finally:c.close()
