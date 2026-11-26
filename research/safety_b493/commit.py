"""Atomic operational receipts + accepted event + terminal latch, same ledger format."""
from research.prospective_b45.ledger import canonical,instant,sha


def transact(ledger,kind,key,payload,*,guard,start_payload,terminal_factory):
    encoded=canonical(payload)
    if any(x in encoded.lower() for x in ('authorization','access_token','bearer ','signed_url')):raise ValueError('CREDENTIAL_MATERIAL_FORBIDDEN')
    c=ledger.connect()
    try:
        c.execute('BEGIN IMMEDIATE');events=ledger._read(c);guard(events)
        old=next((e for e in events if e['event_key']==key),None)
        if old:
            if old['kind']!=kind or canonical(old['payload'])!=encoded:raise ValueError('IDEMPOTENCY_CONFLICT')
            c.rollback();return old
        def insert(k,ident,data):
            stamp=instant(ledger.now()).isoformat()
            if events and instant(stamp)<instant(events[-1]['created_at']):raise ValueError('BACKDATED_EVENT')
            event=dict(seq=events[-1]['seq']+1 if events else 1,event_key=ident,kind=k,created_at=stamp,
                payload=data,previous_hash=events[-1]['record_hash'] if events else '0'*64)
            event['record_hash']=sha(event)
            c.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?)',(event['seq'],ident,k,stamp,canonical(data),event['previous_hash'],event['record_hash']))
            events.append(event);return event
        ph=payload['protocol_hash']
        own=lambda:[e for e in events if e['payload'].get('protocol_hash')==ph]
        if not any(e['kind']=='B493_START' for e in own()):insert('B493_START','B493_START:'+ph,start_payload)
        frozen=next((e for e in own() if e['kind']=='B493_TERMINAL'),None)
        pending=terminal_factory(own()) if not frozen else None
        if pending:
            pending['snapshot_hash']=sha(pending);frozen=insert('B493_TERMINAL','B493_TERMINAL:'+ph,pending)
        if frozen and kind in ['B491_PREDICTION','B491_OUTCOME']:
            c.commit();return dict(status='ABSTAIN',reason='TERMINAL_PRIMARY_FROZEN',terminal_hash=frozen['record_hash'],recorded=False)
        result=insert(kind,key,payload)
        pending=terminal_factory(own()) if not frozen else None
        if pending:
            pending['snapshot_hash']=sha(pending);insert('B493_TERMINAL','B493_TERMINAL:'+ph,pending)
        c.commit();return result
    except Exception:
        c.rollback();raise
    finally:c.close()
