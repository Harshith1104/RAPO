"""Existing ledger format, with admission and timestamp checked UNDER its lock.

No changes to the sealed B45 ledger implementation or its existing events.
"""
from research.prospective_b45.ledger import canonical,instant,sha


def append_checked(ledger,kind,key,payload,*,expected_head,guard):
    encoded=canonical(payload)
    if any(s in encoded.lower() for s in ('authorization','access_token','bearer ','signed_url')):
        raise ValueError('credential material forbidden')
    c=ledger.connect()
    try:
        c.execute('BEGIN IMMEDIATE')
        rows=ledger._read(c)
        existing=next((r for r in rows if r['event_key']==key),None)
        if existing:
            if existing['kind']!=kind or canonical(existing['payload'])!=encoded:raise ValueError('idempotency conflict')
            c.rollback();return existing
        if expected_head!=(rows[-1]['record_hash'] if rows else '0'*64):raise ValueError('INPUT_SNAPSHOT_CHANGED_RETRY')
        guard()  # config, approvals, input bytes and deadline AFTER lock wait
        stamp=instant(ledger.now()).isoformat()
        if rows and instant(stamp)<instant(rows[-1]['created_at']):raise ValueError('backdated event rejected')
        seq=rows[-1]['seq']+1 if rows else 1;previous=rows[-1]['record_hash'] if rows else '0'*64
        body=dict(seq=seq,event_key=key,kind=kind,created_at=stamp,payload=payload,previous_hash=previous)
        event=body|dict(record_hash=sha(body))
        c.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?)',(seq,key,kind,stamp,encoded,previous,event['record_hash']))
        c.commit();return event
    except Exception:
        c.rollback();raise
    finally:c.close()
