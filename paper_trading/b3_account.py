"""Reuse the B0 transaction engine in a strictly segregated provider ledger."""
import json
from datetime import timedelta
from .b2_api import AuthorizedEngine
from .engine import DomainError

class ProviderAccount(AuthorizedEngine):
    def __init__(self,path,instruments,provider,**kwargs):
        self.provider=provider
        current={s:dict(i) for s,i in instruments.items()}
        for item in provider.mapping.values():current[item['symbol']]=current.get(item['symbol'],{})|dict(isin=item['isin'])
        super().__init__(path,current,**kwargs)
        with self.connection(True) as db:
            db.execute('CREATE TABLE IF NOT EXISTS b3_quote_evidence(quote_id TEXT PRIMARY KEY REFERENCES quotes(id) ON DELETE CASCADE, evidence_json TEXT NOT NULL)')
            db.execute('CREATE TABLE IF NOT EXISTS b3_forward_audit(id INTEGER PRIMARY KEY, timestamp TEXT NOT NULL, kind TEXT NOT NULL, record_json TEXT NOT NULL)')
        provider.on_quote=self.ingest

    def ingest(self,q):
        # Called under provider.lock. One common lock serializes ingestion,
        # market-status changes and order settlement across API threads.
        with self.provider.lock,self.connection(True) as db:
            if q['source_type']!='LIVE_OR_DELAYED_AUTHORIZED' or q['instrument_key'] not in self.provider.mapping:
                raise DomainError('INVALID_PROVIDER_SOURCE','Only authenticated mapped provider observations are accepted')
            q['sequence']=db.execute('SELECT coalesce(max(sequence),0)+1 FROM quotes WHERE symbol=?',(q['symbol'],)).fetchone()[0]
            db.execute('INSERT INTO quotes VALUES (:id,:symbol,:isin,:series,:source_type,:source_name,:market_timestamp,:receive_timestamp,:price_paise,:sequence,:quality)',q)
            db.execute('INSERT INTO b3_quote_evidence VALUES(?,?)',(q['id'],json.dumps(q,sort_keys=True)))
            # Keep a bounded 256-quote review window plus every order's evidence. This is
            # operational ledger retention, not a historical tick archive.
            db.execute('DELETE FROM quotes WHERE symbol=? AND id NOT IN (SELECT quote_id FROM orders) AND id NOT IN (SELECT id FROM quotes WHERE symbol=? ORDER BY sequence DESC LIMIT 256)',(q['symbol'],q['symbol']))
            if self.provider.audit_enabled:self.audit(db,'QUOTE',q)

    def audit(self,db,kind,data):
        # Whitelist normalized fields. No arbitrary upstream bodies, headers,
        # exceptions, URL parameters or configuration can enter the audit.
        fields=('symbol','instrument_key','market_timestamp','provider_timestamp','receive_timestamp','source_type','price_paise','market_state','generation','quote_id','id','side','quantity','status','reason','created_at','fill_assumption')
        record={k:data[k] for k in fields if k in data}
        record.update(data_mode='AUTHORIZED_LIVE',model_version=None,connection_status=self.provider.state,reconnects=self.provider.reconnects,missing_update_gaps=self.provider.gaps)
        stamp=self.clock().isoformat();cutoff=(self.clock()-timedelta(hours=24)).isoformat()
        db.execute('INSERT INTO b3_forward_audit(timestamp,kind,record_json) VALUES(?,?,?)',(stamp,kind,json.dumps(record,sort_keys=True)))
        db.execute('DELETE FROM b3_forward_audit WHERE timestamp<? OR id NOT IN (SELECT id FROM b3_forward_audit ORDER BY id DESC LIMIT 2000)',(cutoff,))

    def quote_view(self,q):
        original=dict(q)
        with self.provider.lock:
            latest=self.provider.latest.get(q['symbol'])
            with self.connection() as db:
                row=db.execute('SELECT evidence_json FROM b3_quote_evidence WHERE quote_id=?',(q['id'],)).fetchone()
            evidence=json.loads(row[0]) if row else None
            valid=bool(evidence and latest and latest['price_paise']==q['price_paise'] and self.provider.eligible(evidence))
            # Synthetic permission is NEVER granted to a provider quote. The
            # legacy internal settlement flag is kept private to this subclass.
            return original|dict(eligible_for_demo=valid,eligible_for_paper=valid)

    def submit(self,request):
        if not getattr(request,'acknowledge_authorized',False):
            raise DomainError('AUTHORIZED_ACK_REQUIRED','Confirm the Upstox LTP virtual-fill contract; no real exchange execution')
        with self.provider.lock:
            result=super().submit(request)
            if self.provider.audit_enabled:
                # A diagnostic logger must not change a committed settlement's
                # result on disk/full or any other independent audit failure.
                try:
                    with self.connection(True) as db:self.audit(db,'ORDER_DECISION',result)
                except Exception:self.provider.error='OPTIONAL_AUDIT_WRITE_FAILED'
            return result

    def account(self):
        with self.provider.lock:
            a=super().account()
            if a.get('initialized'):
                for p in a['positions']:
                    p['mark_status']='FRESH_AUTHORIZED_LTPC' if p['mark_paise'] is not None else 'UNAVAILABLE_OR_STALE'
                    q=self.provider.latest.get(p['symbol'])
                    p['mark_timestamp']=q['market_timestamp'] if q else None
            return a
