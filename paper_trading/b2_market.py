"""Bounded, restart-stable synthetic prices; never an NSE data source."""
import asyncio,hashlib,json,math,uuid
from collections import deque
from datetime import datetime,timezone
from .engine import iso

STREAM_NAME='B2 seeded synthetic stream v1 — NOT NSE MARKET DATA'
SYNTHETIC_LABEL='SYNTHETIC STREAM — NOT NSE MARKET DATA'

class SyntheticStream:
    def __init__(self,engine,interval=3.,volatility=.0007):
        if not .5<=interval<=30 or not 0<volatility<=.01:raise ValueError('invalid synthetic stream configuration')
        self.engine,self.interval,self.volatility=engine,interval,volatility
        self.clients=0;self.lock=asyncio.Lock();self.last_batch=0.;self.current={}
        with engine.connection(True) as db:db.execute('CREATE TABLE IF NOT EXISTS b2_stream_anchor(symbol TEXT PRIMARY KEY,anchor_paise INTEGER NOT NULL CHECK(anchor_paise>0))')

    def tick(self,symbol):
        i=self.engine.instrument(symbol);stamp=iso(self.engine.clock())
        with self.engine.connection(True) as db:
            sequence=db.execute('SELECT coalesce(max(sequence),0)+1 FROM quotes WHERE symbol=?',(symbol,)).fetchone()[0]
            previous=db.execute('SELECT * FROM quotes WHERE symbol=? AND source_name=? ORDER BY sequence DESC LIMIT 1',(symbol,STREAM_NAME)).fetchone()
            anchor=db.execute('SELECT anchor_paise FROM b2_stream_anchor WHERE symbol=?',(symbol,)).fetchone()
            if anchor:base=anchor[0]
            else:
                legacy=db.execute("SELECT price_paise FROM quotes WHERE symbol=? AND source_type='DEMO_SYNTHETIC' ORDER BY sequence DESC LIMIT 1",(symbol,)).fetchone()
                base=legacy[0] if legacy else 10_000+int(hashlib.sha256(('B2:'+symbol).encode()).hexdigest()[:8],16)%490_000
                db.execute('INSERT INTO b2_stream_anchor VALUES(?,?)',(symbol,base))
            raw=hashlib.sha256(f'b2-seed-3526:{symbol}:{sequence}'.encode()).digest()
            u=(int.from_bytes(raw[:8],'big')+1)/(2**64+1);v=(int.from_bytes(raw[8:16],'big')+1)/(2**64+1)
            z=math.sqrt(-2*math.log(u))*math.cos(2*math.pi*v)
            old=previous['price_paise'] if previous else base
            price=max(int(base*.7),min(int(base*1.3),round(old*(1+max(-.004,min(.004,z*self.volatility))))))
            q=dict(id=str(uuid.uuid4()),symbol=symbol,isin=i['isin'],series='EQ',source_type='DEMO_SYNTHETIC',source_name=STREAM_NAME,
                   market_timestamp=stamp,receive_timestamp=stamp,price_paise=price,sequence=sequence,quality='SYNTHETIC_TEST_ONLY')
            db.execute('INSERT INTO quotes VALUES (:id,:symbol,:isin,:series,:source_type,:source_name,:market_timestamp,:receive_timestamp,:price_paise,:sequence,:quality)',q)
            # Keep all fill-referenced quotes forever, only 256 unreferenced
            # stream points per symbol. Never prune original B0/manual quotes.
            db.execute('DELETE FROM quotes WHERE symbol=? AND source_name=? AND id NOT IN (SELECT quote_id FROM orders) AND id NOT IN (SELECT id FROM quotes WHERE symbol=? AND source_name=? ORDER BY sequence DESC LIMIT 256)',(symbol,STREAM_NAME,symbol,STREAM_NAME))
        d=self.engine.quote_view(q)
        d.update(previous_close_paise=None,reference_paise=base,change_paise=price-base,
                 change_pct=(price/base-1)*100,change_basis='vs synthetic seed anchor, NOT actual day change',
                 market_state='SYNTHETIC',last_actual_trade_timestamp=None,quote_lifetime_seconds=30)
        self.current[symbol]=d
        return d

    async def snapshot(self,symbols):
        async with self.lock:
            stamp=asyncio.get_running_loop().time()
            if stamp-self.last_batch>=self.interval:
                for symbol in sorted(self.engine.instruments):self.tick(symbol)
                self.last_batch=stamp
            for symbol in symbols:
                if symbol not in self.current:self.tick(symbol)
            return {s:self.engine.quote_view(self.current[s])|{k:v for k,v in self.current[s].items() if k not in self.engine.quote_view(self.current[s])} for s in symbols}

    def history(self,symbol):
        self.engine.instrument(symbol)
        with self.engine.connection() as db:
            rows=db.execute('SELECT market_timestamp,price_paise,sequence FROM quotes WHERE symbol=? AND source_name=? ORDER BY sequence DESC LIMIT 256',(symbol,STREAM_NAME)).fetchall()
        return [dict(timestamp=r[0],price_paise=r[1],sequence=r[2]) for r in reversed(rows)]
