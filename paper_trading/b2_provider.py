"""Upstox V3 LTPC-only read adapter. No broker/order APIs or SDK imports.

Official generated schema, downloaded and hash-pinned on 2026-10-23:
https://assets.upstox.com/feed/market-data-feed/v3/MarketDataFeed.proto
Full-feed/derivative fields are decoded by the official schema but not subscribed.
"""
import asyncio,gzip,hashlib,json,os,uuid
from datetime import datetime,timezone
from decimal import Decimal,ROUND_HALF_UP
from pathlib import Path
from urllib.parse import urlsplit
import httpx
from .upstox_v3.MarketDataFeed_pb2 import FeedResponse
from websockets.asyncio.client import connect

STATUS={0:'PRE_OPEN',1:'PRE_OPEN_ENDED',2:'MARKET_OPEN',3:'MARKET_CLOSED',4:'CLOSING_AUCTION',5:'MARKET_CLOSED'}

def paise(value):
    d=Decimal(str(value))
    if not d.is_finite() or d<=0 or d>Decimal('10000000'):raise ValueError('invalid provider price')
    return int((d*100).quantize(Decimal('1'),rounding=ROUND_HALF_UP))

def load_mapping(path,expected,allowed):
    raw=Path(path).read_bytes()
    if not expected or hashlib.sha256(raw).hexdigest()!=expected:raise ValueError('instrument master hash missing/mismatched')
    rows=json.loads(gzip.decompress(raw) if raw[:2]==b'\x1f\x8b' else raw)
    result={}
    for r in rows:
        symbol=r.get('trading_symbol')
        if r.get('segment')!='NSE_EQ' or r.get('instrument_type')!='EQ' or symbol not in allowed:continue
        isin=r.get('isin');key=r.get('instrument_key')
        if not isin or key!='NSE_EQ|'+isin or isin!=allowed[symbol]['isin']:continue
        if key in result or any(x['symbol']==symbol for x in result.values()):raise ValueError('ambiguous instrument master')
        result[key]=dict(symbol=symbol,isin=isin,instrument_key=key,name=r.get('name') or symbol)
    if not result:raise ValueError('no independently mapped eligible NSE_EQ instruments')
    return result

class UpstoxV3:
    def __init__(self,instruments,*,token=None,mapping=None,permission=False,clock=None):
        self._token=token or os.getenv('UPSTOX_ACCESS_TOKEN')
        self.permission=permission or os.getenv('UPSTOX_PRIVATE_USE_CONFIRMED')=='1'
        self.mapping=mapping or {};self.clock=clock or (lambda:datetime.now(timezone.utc))
        if not self.mapping and self._token and self.permission and os.getenv('UPSTOX_INSTRUMENT_FILE'):
            self.mapping=load_mapping(os.environ['UPSTOX_INSTRUMENT_FILE'],os.getenv('UPSTOX_INSTRUMENT_SHA256'),instruments)
        self.state='NOT_CONFIGURED';self.market_state='UNKNOWN';self.last_message=None;self.latest={};self.dropped=0;self.reconnects=0;self.gaps=0;self.running=False
        if self._token and self.permission and self.mapping:self.state='CONFIGURED_NOT_CONNECTED'

    def public_status(self):
        state=self.state
        if state=='CONNECTED' and self.last_message and self.clock().timestamp()*1000-self.last_message>30000:state='STALE'
        return dict(provider='Upstox V3 LTPC',status=state,configured=bool(self._token and self.permission and self.mapping),
                    market_state=self.market_state,last_message=self.last_message,instruments=len(self.mapping),dropped=self.dropped,reconnects=self.reconnects,gaps=self.gaps,
                    permissions='private local display only; caching/retention/redistribution require separate rights review',
                    real_order_endpoints=False,live_connection_verified=state=='CONNECTED')

    def decode(self,payload):
        if not isinstance(payload,bytes) or len(payload)>2_000_000:raise ValueError('invalid Protobuf frame')
        message=FeedResponse();message.ParseFromString(payload)
        stamp=self.clock();now_ms=int(stamp.timestamp()*1000)
        if not message.currentTs or message.currentTs>now_ms+2000:raise ValueError('invalid provider receive clock')
        if self.last_message and message.currentTs<self.last_message:self.dropped+=1;return []
        if self.last_message and message.currentTs-self.last_message>30000:self.gaps+=1;self.latest.clear()
        self.last_message=int(message.currentTs)
        if 'NSE_EQ' in message.marketInfo.segmentStatus:self.market_state=STATUS.get(message.marketInfo.segmentStatus['NSE_EQ'],'UNKNOWN')
        updates=[]
        for key,feed in message.feeds.items():
            if key not in self.mapping or not feed.HasField('ltpc'):self.dropped+=1;continue
            f=feed.ltpc;i=self.mapping[key]
            if f.ltt<=0 or f.ltt>message.currentTs+2000:self.dropped+=1;continue
            old=self.latest.get(i['symbol'])
            try:price=paise(f.ltp)
            except ValueError:self.dropped+=1;continue
            if old and (f.ltt<old['provider_ltt_ms'] or (f.ltt==old['provider_ltt_ms'] and price==old['price_paise'])):
                self.dropped+=1;continue
            q=dict(symbol=i['symbol'],isin=i['isin'],series='EQ',instrument_key=key,source_type='LIVE_OR_DELAYED_AUTHORIZED',
                   source_name='Upstox V3 authorized LTPC',price_paise=price,previous_close_paise=paise(f.cp) if f.cp>0 else None,
                   market_timestamp=datetime.fromtimestamp(f.ltt/1000,timezone.utc).isoformat(),receive_timestamp=stamp.isoformat(),
                   provider_ltt_ms=int(f.ltt),market_state=self.market_state,quality='PROVIDER_TIMESTAMPED_LTPC_NOT_EXCHANGE_FILL',
                   last_actual_trade_timestamp=datetime.fromtimestamp(f.ltt/1000,timezone.utc).isoformat(),eligible_for_demo=False)
            self.latest[i['symbol']]=q;updates.append(q)
        return updates

    async def run(self,*,stop,client_factory=httpx.AsyncClient,connector=connect):
        if not self.public_status()['configured']:return
        if self.running:raise RuntimeError('one upstream connection per adapter')
        self.running=True;delay=1
        try:
            while not stop.is_set():
                try:
                    self.state='CONNECTING'
                    async with client_factory(timeout=15,follow_redirects=False) as client:
                        response=await client.get('https://api.upstox.com/v3/feed/market-data-feed/authorize',headers={'Authorization':'Bearer '+self._token,'Accept':'application/json'})
                        if response.status_code in (401,403):self.state='AUTH_EXPIRED';return
                        response.raise_for_status();url=response.json()['data']['authorized_redirect_uri']
                    parsed=urlsplit(url)
                    if parsed.scheme!='wss' or not (parsed.hostname or '').endswith('.upstox.com'):raise ValueError('untrusted upstream URL')
                    # URLs/tokens/exceptions intentionally never enter public status/logs.
                    async with connector(url,ping_interval=20,ping_timeout=20,max_size=2_000_000,max_queue=8) as ws:
                        keys=sorted(self.mapping)
                        if len(keys)>40:raise ValueError('bounded EQ40 subscription limit')
                        await ws.send(json.dumps(dict(guid=str(uuid.uuid4()),method='sub',data=dict(mode='ltpc',instrumentKeys=keys))).encode())
                        self.state='CONNECTED';delay=1
                        try:
                            while not stop.is_set():
                                try:payload=await asyncio.wait_for(ws.recv(),timeout=5)
                                except asyncio.TimeoutError:
                                    if self.last_message and self.clock().timestamp()*1000-self.last_message>30000:self.state='STALE'
                                    continue
                                if isinstance(payload,bytes):self.decode(payload);self.state='CONNECTED'
                        finally:
                            await ws.send(json.dumps(dict(guid=str(uuid.uuid4()),method='unsub',data=dict(instrumentKeys=keys))).encode())
                except asyncio.CancelledError:raise
                except Exception:
                    self.state='DISCONNECTED';self.market_state='UNKNOWN';self.reconnects+=1
                    self.latest.clear() # Never fall back to synthetic or stale qualified marks.
                    try:await asyncio.wait_for(stop.wait(),timeout=delay)
                    except asyncio.TimeoutError:pass
                    delay=min(delay*2,30)
        finally:
            self.running=False;self.latest.clear()
            if self.state in ('CONNECTED','STALE','CONNECTING'):self.state='DISCONNECTED'
