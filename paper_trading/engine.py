"""Immediate DEMO-only fills. Integer ledger; one local account, epoch resets.

BEGIN IMMEDIATE serializes quotes/reservations/fills/resets across processes.
Reservations are held and released within the SAME atomic fill transaction;
order_events records both transitions. No resting or asynchronous orders in B0.
"""
from contextlib import contextmanager
from datetime import datetime,timezone
import hashlib,json,sqlite3,uuid
from pathlib import Path

FILL='B0 immediate full synthetic quote fill; no spread, queue, liquidity or exchange execution claim'
PNL='SYNTHETIC_DEMONSTRATION_PNL_NOT_STRATEGY_PERFORMANCE'

class DomainError(Exception):
    def __init__(self,code,message,status=409):
        self.code,self.message,self.status=code,message,status
        super().__init__(message)

def now(): return datetime.now(timezone.utc)
def iso(dt): return dt.isoformat()
def fee(notional,bps): return (notional*bps+9999)//10000  # ceil to paise

class Engine:
    fill_assumption=FILL
    pnl_label=PNL
    def __init__(self,path,instruments,clock=now):
        self.path=Path(path);self.instruments=instruments;self.clock=clock
        self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connection() as db:
            version=db.execute('PRAGMA user_version').fetchone()[0]
            if version not in (0,1):raise RuntimeError('unsupported database schema')
            if version==0:db.executescript((Path(__file__).parent/'migrations/001_initial.sql').read_text())

    @contextmanager
    def connection(self,write=False):
        db=sqlite3.connect(self.path,timeout=15,isolation_level=None)
        db.row_factory=sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON');db.execute('PRAGMA busy_timeout=15000')
        try:
            db.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
            yield db
            if db.in_transaction:db.commit()
        except BaseException:
            if db.in_transaction:db.rollback()
            raise
        finally:db.close()

    def instrument(self,symbol):
        if symbol not in self.instruments:raise DomainError('UNKNOWN_INSTRUMENT','Unknown NSE research instrument',404)
        return self.instruments[symbol]

    def quote_view(self,q):
        d=dict(q);age=(self.clock()-datetime.fromisoformat(q['market_timestamp'])).total_seconds()
        received=(self.clock()-datetime.fromisoformat(q['receive_timestamp'])).total_seconds()
        instrument=self.instruments.get(q['symbol'],{})
        valid=(q['source_type']=='DEMO_SYNTHETIC' and q['quality']=='SYNTHETIC_TEST_ONLY'
               and q['isin']==instrument.get('isin') and q['series']=='EQ' and q['price_paise']>0
               and 0<=age<=30 and 0<=received<=30)
        d.update(freshness_seconds=age,eligible_for_demo=valid);return d

    def issue_quote(self,symbol):
        i=self.instrument(symbol);stamp=iso(self.clock())
        with self.connection(True) as db:
            seq=db.execute('SELECT coalesce(max(sequence),0)+1 FROM quotes WHERE symbol=?',(symbol,)).fetchone()[0]
            base=10_000+int(hashlib.sha256(('B0:'+symbol).encode()).hexdigest()[:8],16)%490_000
            price=base+((seq-1)%9-4)*5
            q=dict(id=str(uuid.uuid4()),symbol=symbol,isin=i['isin'],series='EQ',source_type='DEMO_SYNTHETIC',
                   source_name='B0 deterministic demo generator v1 (not NSE prices)',market_timestamp=stamp,
                   receive_timestamp=stamp,price_paise=price,sequence=seq,quality='SYNTHETIC_TEST_ONLY')
            db.execute('INSERT INTO quotes VALUES (:id,:symbol,:isin,:series,:source_type,:source_name,:market_timestamp,:receive_timestamp,:price_paise,:sequence,:quality)',q)
        return self.quote_view(q)

    def account_row(self,db):
        a=db.execute('SELECT * FROM account WHERE id=1').fetchone()
        if a is None:raise DomainError('NO_ACCOUNT','Initialize a local virtual account first')
        return a

    def post(self,db,epoch,tx,order,entries):
        if sum(x[1] for x in entries)!=0:raise RuntimeError('unbalanced journal transaction')
        db.executemany('INSERT INTO journal(epoch,transaction_id,order_id,bucket,amount_paise,timestamp) VALUES(?,?,?,?,?,?)',
                       [(epoch,tx,order,bucket,amount,iso(self.clock())) for bucket,amount in entries])

    def create(self,request):
        with self.connection(True) as db:
            if db.execute('SELECT 1 FROM account').fetchone():raise DomainError('ACCOUNT_EXISTS','Only one local account is supported')
            db.execute('INSERT INTO account VALUES(1,1,?,?,0,?,?)',(request.initial_paise,request.initial_paise,request.fee_bps,iso(self.clock())))
            self.post(db,1,str(uuid.uuid4()),None,[('CASH',request.initial_paise),('CAPITAL',-request.initial_paise)])
        return self.account()

    def submit(self,request):
        self.instrument(request.symbol)
        payload=request.model_dump();fingerprint=hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
        with self.connection(True) as db:
            a=self.account_row(db)
            if request.epoch!=a['epoch']:raise DomainError('STALE_EPOCH','Account was reset; refresh before submitting')
            old=db.execute('SELECT * FROM orders WHERE epoch=? AND idempotency_key=?',(a['epoch'],request.idempotency_key)).fetchone()
            if old:
                if old['fingerprint']!=fingerprint:raise DomainError('IDEMPOTENCY_CONFLICT','Key reused with different order parameters')
                return dict(old)
            q=db.execute('SELECT * FROM quotes WHERE id=?',(request.quote_id,)).fetchone()
            if q is None:raise DomainError('QUOTE_NOT_FOUND','Unknown server-issued quote',404)
            accepted_price=getattr(request,'accepted_price_paise',None)
            if accepted_price is not None:
                latest=db.execute('SELECT price_paise FROM quotes WHERE symbol=? AND source_name=? ORDER BY sequence DESC LIMIT 1',(request.symbol,q['source_name'])).fetchone()
                if accepted_price!=q['price_paise'] or (latest and latest[0]!=accepted_price) or not self.quote_view(q)['eligible_for_demo']:
                    raise DomainError('REQUOTE_REQUIRED','Price changed or quote expired. Review a fresh quote and confirm again.')
            oid=str(uuid.uuid4());stamp=iso(self.clock())
            db.execute('INSERT INTO orders(id,epoch,idempotency_key,fingerprint,symbol,side,quantity,quote_id,status,created_at,source_type,fill_assumption) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                       (oid,a['epoch'],request.idempotency_key,fingerprint,request.symbol,request.side,request.quantity,request.quote_id,'SUBMITTED',stamp,q['source_type'],self.fill_assumption))
            def reject(reason):
                db.execute("UPDATE orders SET status='REJECTED',reason=? WHERE id=?",(reason,oid))
                db.execute('INSERT INTO order_events(order_id,event,reserved_paise,timestamp) VALUES(?,?,0,?)',(oid,'REJECTED:'+reason,stamp))
            pos=db.execute('SELECT * FROM positions WHERE symbol=?',(request.symbol,)).fetchone()
            n=q['price_paise']*request.quantity;f=fee(n,a['fee_bps']);gross=0
            if q['symbol']!=request.symbol or not self.quote_view(q)['eligible_for_demo']:reject('INELIGIBLE_OR_STALE_QUOTE')
            elif request.side=='BUY' and a['cash_paise']-a['reserved_paise']<n+f:reject('INSUFFICIENT_CASH_INCLUDING_FEES')
            elif request.side=='SELL' and (pos is None or pos['quantity']<request.quantity):reject('INSUFFICIENT_HOLDINGS')
            else:
                reserve=n+f if request.side=='BUY' else 0
                db.execute('UPDATE account SET reserved_paise=reserved_paise+? WHERE id=1',(reserve,))
                db.execute('INSERT INTO order_events(order_id,event,reserved_paise,timestamp) VALUES(?,?,?,?)',(oid,'RESERVED',reserve,stamp))
                if request.side=='BUY':
                    db.execute('INSERT INTO positions VALUES(?,?,?) ON CONFLICT(symbol) DO UPDATE SET quantity=quantity+excluded.quantity,cost_paise=cost_paise+excluded.cost_paise',(request.symbol,request.quantity,n))
                    cashchange=-(n+f);entries=[('CASH',cashchange),('INVENTORY',n),('FEES',f)]
                else:
                    cost=pos['cost_paise']*request.quantity//pos['quantity'];gross=n-cost;cashchange=n-f
                    if pos['quantity']==request.quantity:db.execute('DELETE FROM positions WHERE symbol=?',(request.symbol,))
                    else:db.execute('UPDATE positions SET quantity=quantity-?,cost_paise=cost_paise-? WHERE symbol=?',(request.quantity,cost,request.symbol))
                    entries=[('CASH',cashchange),('INVENTORY',-cost),('FEES',f),('REALIZED_GAIN',-gross)]
                # Release reservation and debit in one statement so CHECK constraints also hold.
                db.execute('UPDATE account SET reserved_paise=reserved_paise-?,cash_paise=cash_paise+? WHERE id=1',(reserve,cashchange))
                self.post(db,a['epoch'],oid,oid,entries)
                db.execute("UPDATE orders SET status='FILLED',price_paise=?,fee_paise=?,gross_realized_paise=?,filled_at=? WHERE id=?",(q['price_paise'],f,gross,stamp,oid))
                db.execute('INSERT INTO order_events(order_id,event,reserved_paise,timestamp) VALUES(?,?,0,?)',(oid,'FILLED_RESERVATION_RELEASED',stamp))
            result=dict(db.execute('SELECT * FROM orders WHERE id=?',(oid,)).fetchone())
        return result

    def account(self):
        with self.connection() as db:
            a=db.execute('SELECT * FROM account WHERE id=1').fetchone()
            if a is None:return dict(initialized=False)
            positions=[];total=0;unrealized=0;valid=True
            for p in db.execute('SELECT * FROM positions ORDER BY symbol'):
                q=db.execute('SELECT * FROM quotes WHERE symbol=? ORDER BY sequence DESC LIMIT 1',(p['symbol'],)).fetchone()
                eligible=q is not None and self.quote_view(q)['eligible_for_demo']
                mark=q['price_paise'] if eligible else None;value=mark*p['quantity'] if mark else None
                pnl=value-p['cost_paise'] if value is not None else None
                positions.append(dict(p,mark_paise=mark,market_value_paise=value,unrealized_paise=pnl,mark_status='FRESH_SYNTHETIC' if eligible else 'UNAVAILABLE_OR_STALE'))
                if value is None:valid=False
                else:total+=value;unrealized+=pnl
            realized=db.execute("SELECT coalesce(sum(gross_realized_paise-fee_paise),0) FROM orders WHERE epoch=? AND status='FILLED'",(a['epoch'],)).fetchone()[0]
            return dict(initialized=True,revision=db.execute('SELECT coalesce(max(id),0) FROM journal').fetchone()[0],epoch=a['epoch'],initial_paise=a['initial_paise'],cash_paise=a['cash_paise'],reserved_paise=a['reserved_paise'],available_paise=a['cash_paise']-a['reserved_paise'],fee_bps=a['fee_bps'],positions=positions,
                        valuation_paise=a['cash_paise']+total if valid else None,realized_net_fees_paise=realized,unrealized_paise=unrealized if valid else None,
                        total_pnl_paise=a['cash_paise']+total-a['initial_paise'] if valid else None,label=self.pnl_label)

    def reset(self,request):
        with self.connection(True) as db:
            a=self.account_row(db)
            if a['epoch']!=request.epoch:raise DomainError('STALE_EPOCH','Reset already performed or stale account view')
            positions=[dict(p) for p in db.execute('SELECT * FROM positions')]
            db.execute('INSERT INTO resets(old_epoch,new_epoch,old_cash_paise,old_positions_json,timestamp) VALUES(?,?,?,?,?)',(a['epoch'],a['epoch']+1,a['cash_paise'],json.dumps(positions),iso(self.clock())))
            db.execute('DELETE FROM positions')
            db.execute('UPDATE account SET epoch=epoch+1,cash_paise=initial_paise,reserved_paise=0 WHERE id=1')
            self.post(db,a['epoch']+1,str(uuid.uuid4()),None,[('CASH',a['initial_paise']),('CAPITAL',-a['initial_paise'])])
        return self.account()

    def activity(self):
        with self.connection() as db:
            return {table:[dict(x) for x in db.execute(f'SELECT * FROM {table} ORDER BY rowid DESC LIMIT 500')] for table in ('orders','journal','order_events','resets')}
