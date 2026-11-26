"""Atomic namespace initialization under SQLite's existing write lock."""
from pathlib import Path
from research.prospective_b45.ledger import Ledger as PreviousLedger


class Ledger(PreviousLedger):
    def __init__(self,path,*,test=False,now,binding):
        self.path=Path(path);self.now=now;self.test=test
        if self.path.is_symlink():raise ValueError('LEDGER_SYMLINK_FORBIDDEN')
        self.path.parent.mkdir(parents=True,exist_ok=True)
        c=self.connect()
        try:
            c.execute('BEGIN IMMEDIATE')
            tables={r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if tables and not {'namespace','events','processing_binding'}.issubset(tables):raise ValueError('PARTIAL_OR_UNBOUND_LEDGER_REQUIRES_EXPLICIT_RECOVERY')
            statements=[
                'CREATE TABLE IF NOT EXISTS namespace(id INTEGER PRIMARY KEY CHECK(id=1),kind TEXT NOT NULL)',
                'CREATE TABLE IF NOT EXISTS processing_binding(id INTEGER PRIMARY KEY CHECK(id=1),protocol_hash TEXT NOT NULL,processing_hash TEXT NOT NULL,first_signal TEXT NOT NULL)',
                'CREATE TABLE IF NOT EXISTS events(seq INTEGER PRIMARY KEY AUTOINCREMENT,event_key TEXT UNIQUE NOT NULL,kind TEXT NOT NULL,created_at TEXT NOT NULL,payload TEXT NOT NULL,previous_hash TEXT NOT NULL,record_hash TEXT NOT NULL UNIQUE)',
                "CREATE TRIGGER IF NOT EXISTS no_event_update BEFORE UPDATE ON events BEGIN SELECT RAISE(ABORT,'append only'); END",
                "CREATE TRIGGER IF NOT EXISTS no_event_delete BEFORE DELETE ON events BEGIN SELECT RAISE(ABORT,'append only'); END",
                "CREATE TRIGGER IF NOT EXISTS no_namespace_update BEFORE UPDATE ON namespace BEGIN SELECT RAISE(ABORT,'immutable namespace'); END",
                "CREATE TRIGGER IF NOT EXISTS no_namespace_delete BEFORE DELETE ON namespace BEGIN SELECT RAISE(ABORT,'immutable namespace'); END",
                "CREATE TRIGGER IF NOT EXISTS no_binding_update BEFORE UPDATE ON processing_binding BEGIN SELECT RAISE(ABORT,'immutable processing binding'); END",
                "CREATE TRIGGER IF NOT EXISTS no_binding_delete BEFORE DELETE ON processing_binding BEGIN SELECT RAISE(ABORT,'immutable processing binding'); END"]
            for sql in statements:c.execute(sql)
            kind='DRY_RUN' if test else 'REAL_OBSERVATION'
            c.execute('INSERT OR IGNORE INTO namespace VALUES(1,?)',(kind,))
            if c.execute('SELECT kind FROM namespace').fetchone()[0]!=kind:raise ValueError('NAMESPACE_CONFLICT')
            values=(binding['protocol_hash'],binding['processing_hash'],binding['first_signal'])
            c.execute('INSERT OR IGNORE INTO processing_binding VALUES(1,?,?,?)',values)
            if tuple(c.execute('SELECT protocol_hash,processing_hash,first_signal FROM processing_binding').fetchone())!=values:raise ValueError('INITIAL_PROCESSING_BINDING_CONFLICT')
            c.commit()
        except BaseException:
            c.rollback();raise
        finally:c.close()
        self.path.chmod(0o600)

    def verify_binding(self,binding):
        with self.connect() as c:
            row=c.execute('SELECT protocol_hash,processing_hash,first_signal FROM processing_binding').fetchone()
            expected=(binding['protocol_hash'],binding['processing_hash'],binding['first_signal'])
            if row is None or tuple(row)!=expected:raise ValueError('INITIAL_PROCESSING_BINDING_CONFLICT')
