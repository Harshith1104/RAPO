"""Same append-only format; business+result+terminal marker commit atomically."""
from research.prospective_b45.ledger import canonical,instant,sha


def transact(ledger,kind,key,payload,*,guard,start_payload,terminal_factory,operation=None):
    encoded=canonical(payload)
    if any(s in encoded.lower() for s in ('authorization','access_token','bearer ','signed_url')):raise ValueError('CREDENTIAL_MATERIAL_FORBIDDEN')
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
            e=dict(seq=events[-1]['seq']+1 if events else 1,event_key=ident,kind=k,created_at=stamp,payload=data,
                previous_hash=events[-1]['record_hash'] if events else '0'*64)
            e['record_hash']=sha(e)
            c.execute('INSERT INTO events VALUES(?,?,?,?,?,?,?)',(e['seq'],ident,k,stamp,canonical(data),e['previous_hash'],e['record_hash']))
            events.append(e);return e
        ph=payload['protocol_hash'];own=lambda:[e for e in events if e['payload'].get('protocol_hash')==ph]
        if not any(e['kind']=='B493_START' for e in own()):insert('B493_START','B493_START:'+ph,start_payload)
        def latch():
            frozen=next((e for e in own() if e['kind']=='B493_TERMINAL'),None)
            pending=terminal_factory(own()) if frozen is None else None
            if pending:
                pending['snapshot_hash']=sha(pending);frozen=insert('B493_TERMINAL','B493_TERMINAL:'+ph,pending)
            return frozen
        frozen=latch()
        if frozen and kind in ['B491_PREDICTION','B491_OUTCOME']:
            c.commit();return dict(status='ABSTAIN',reason='TERMINAL_PRIMARY_FROZEN',recorded=False,terminal_hash=frozen['record_hash'])
        result=insert(kind,key,payload);latch()
        final_kind=kind in ['B491_PREDICTION','B491_OUTCOME','B493_ABSTENTION','B493_ASSESSMENT_REJECTED','B493_CHECKPOINT']
        if operation and final_kind:
            disposition='REJECTED_EXCEPTION' if payload.get('raised_reason') else 'ABSTAIN' if kind=='B493_ABSTENTION' else 'ASSESSMENT_REJECTED' if kind=='B493_ASSESSMENT_REJECTED' else 'SUCCESS'
            data=dict(protocol_hash=ph,operation_id=operation['operation_id'],disposition=disposition,
                receipt_hash=result['record_hash'],reason=payload.get('raised_reason',payload.get('reason')),namespace=payload['namespace'],genuine=payload['genuine'])
            ident='B495_ATTEMPT_RESULT:'+operation['operation_id']
            prior=next((e for e in own() if e['event_key']==ident),None)
            if prior is None:insert('B495_ATTEMPT_RESULT',ident,data)
            elif prior['payload']!=data:raise ValueError('CONFLICTING_OPERATION_RESULT')
        c.commit();return result
    except Exception:
        c.rollback();raise
    finally:c.close()
