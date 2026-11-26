"""Bounded research-universe LTPC adapter; legacy class name retained for B3 callers."""
import asyncio
import json
import threading
import uuid
from collections import defaultdict, deque
from datetime import datetime, timezone
import httpx
from websockets.asyncio.client import connect
from .b2_provider import UpstoxV3, FeedResponse, paise
from .b3_connectivity import AUTH_URL, trusted_socket, http_failure, SafeConnect
from .b3_config import silence_upstream_logs

class PilotProvider(UpstoxV3):
    def __init__(self, instruments, settings, mapping, clock=None):
        # Explicit nonempty placeholder prevents inheriting ambient credentials
        # in isolated tests; replaced immediately by the typed settings value.
        super().__init__(instruments,token=settings.token or 'DISABLED',mapping=mapping,permission=True,clock=clock)
        self._token=settings.token
        self.enabled=settings.enabled
        self.audit_enabled=settings.audit
        self.error=settings.error
        self.state='CONFIGURED_NOT_CONNECTED' if settings.enabled and mapping else 'NOT_CONFIGURED'
        if settings.enabled and not mapping:self.error='INSTRUMENT_MAPPING_MISSING_OR_EXPIRED'
        self.lock=threading.RLock()
        self.on_quote=None
        self.history=defaultdict(lambda:deque(maxlen=256))
        self.status_time=None
        self.cas_status=None
        self.preopen_status=None
        self.auth_verified=False
        self.socket_verified=False
        self.messages=0
        self.observations=0
        self.price_changes=0
        self.connection_generation=uuid.uuid4().hex
        self.instruments=instruments
        self.mapping_report={}
        self.requested_keys=set()
        self.subscriptions_sent=0
        self.symbol_metrics=defaultdict(lambda:dict(received_frames=0,accepted_observations=0,price_changes=0,initial_snapshot_seen=False,first_observation_received=False,last_provider_timestamp=None))

    def symbol_statuses(self,symbols):
        """Connection, subscription intent and observed data are separate evidence."""
        with self.lock:
            by_symbol={v['symbol']:(k,v) for k,v in self.mapping.items()};result={}
            for symbol in symbols:
                key,identity=by_symbol.get(symbol,(None,None));q=self.latest.get(symbol);m=dict(self.symbol_metrics.get(symbol,{}))
                state='MAPPING_VERIFIED';reason='Official identity resolved; subscription has not been requested.'
                expired=self.mapping_expired(symbol)
                if expired:state='INSTRUMENT_UNAVAILABLE';reason='Official mapping expired. Refresh the universe master and restart; no paper fills are permitted.'
                elif identity is None:
                    state='INSTRUMENT_UNAVAILABLE';reason=self.mapping_report.get(symbol,{}).get('mapping_status','MAPPING_NOT_PREPARED')
                elif not self.enabled or self.error in ('AUTHENTICATION_REJECTED','ACCESS_DENIED','TOKEN_MISSING') or self.state in ('AUTH_EXPIRED','RETRY_LIMIT_REACHED','NOT_CONFIGURED'):
                    state='FEED_ERROR';reason=self.error or 'Provider not configured or authorized.'
                elif self.state=='CONNECTING':state='RECONNECTING' if self.reconnects else 'CONNECTING';reason='Waiting for an authenticated socket; no quote is implied.'
                elif self.state=='DISCONNECTED':state='DISCONNECTED';reason='Local/upstream feed disconnected; retained prices are not eligible.'
                elif q:
                    if self.public_status()['market_state']=='MARKET_CLOSED':state='MARKET_CLOSED';reason='Last actual trade shown; current market is closed.'
                    elif self.clock().timestamp()*1000-q['provider_ltt_ms']>30000 or self.clock().timestamp()*1000-q['provider_timestamp_ms']>30000:
                        state='STALE_QUOTE';reason='Actual trade or feed reference exceeds the 30-second lifetime.'
                    elif self.eligible(q):state='FRESH_QUOTE';reason='Fresh mapped authenticated continuous-session quote.'
                    else:state='QUOTE_RECEIVED';reason='Quote received; session, indicative-price or freshness checks do not permit paper execution.'
                elif key in self.requested_keys:state='WAITING_FIRST_SNAPSHOT';reason='Binary subscription sent; waiting for first valid provider observation.'
                result[symbol]=dict(symbol=symbol,state=state,reason=reason,mapping_status='MAPPING_EXPIRED' if expired else 'MAPPING_VERIFIED' if identity else self.mapping_report.get(symbol,{}).get('mapping_status','MAPPING_NOT_PREPARED'),
                    current_identity=identity,identity_relationship=self.mapping_report.get(symbol,{}).get('identity_relationship'),subscription_requested=key in self.requested_keys,
                    provider_snapshot_received=bool(m.get('first_observation_received')),initial_feed_tag_received=bool(m.get('initial_snapshot_seen')),
                    eligible_for_paper=bool(q and self.eligible(q)),market_state=self.public_status()['market_state'],
                    market_timestamp=q['market_timestamp'] if q else None,provider_timestamp=q['provider_timestamp'] if q else m.get('last_provider_timestamp'),
                    receive_timestamp=q['receive_timestamp'] if q else None,metrics=m)
            return result

    def set_state(self,state,error=None):
        with self.lock:
            self.state=state
            self.error=error
            if state!='CONNECTED':self.status_time=None

    def public_status(self):
        with self.lock:
            d=super().public_status()
            # A quiet/closed instrument or data heartbeat is not a socket loss.
            # Individual reference age is reported separately and still gates fills.
            d.update(status=self.state,live_connection_verified=self.socket_verified and self.state=='CONNECTED',
                     feed_message_stale=bool(self.last_message and self.clock().timestamp()*1000-self.last_message>30000))
            if self.market_state=='MARKET_OPEN':
                if self.cas_status:d['market_state']='CLOSING_AUCTION'
                elif self.preopen_status:d['market_state']='PRE_OPEN'
            d.update(configured=bool(self.enabled and self._token and self.mapping),error=self.error,
                     authentication_verified=self.auth_verified,socket_verified=self.socket_verified,
                     decoded_messages=self.messages,observations=self.observations,price_changes=self.price_changes,
                     optional_audit_enabled=self.audit_enabled,audit_max_rows=2000,audit_retention_hours=24,
                     pilot_symbols=sorted(r['symbol'] for r in self.mapping.values()),
                     universe_symbols=sorted(r['symbol'] for r in self.mapping.values()),subscription_keys_requested=len(self.requested_keys),
                     subscriptions_sent=self.subscriptions_sent,connection_generation=self.connection_generation,
                     cas_status=self.cas_status,preopen_status=self.preopen_status,
                     permissions='Private localhost display and virtual ledger only; no public redistribution; optional bounded audit recording off by default')
            return d

    def continuous(self):
        now=self.clock().timestamp()*1000
        return (self.state=='CONNECTED' and self.market_state=='MARKET_OPEN' and self.status_time is not None
                and 0<=now-self.status_time<=30000 and not self.cas_status and not self.preopen_status)

    def mapping_expired(self,symbol):
        expires=self.mapping_report.get(symbol,{}).get('mapping_expires_at')
        return expires is not None and self.clock()>=datetime.fromisoformat(expires)

    def eligible(self,q):
        age=self.clock().timestamp()*1000-q['provider_ltt_ms']
        feed_age=self.clock().timestamp()*1000-q['provider_timestamp_ms']
        key=q['instrument_key'];identity=self.mapping.get(key,{})
        return (not self.mapping_expired(q['symbol']) and self.continuous() and identity.get('symbol')==q['symbol'] and identity.get('isin')==q['isin']
                and q.get('generation')==self.connection_generation and 0<=age<=30_000 and 0<=feed_age<=30_000
                and not q.get('indicative') and q.get('source_type')=='LIVE_OR_DELAYED_AUTHORIZED')

    def decode(self,payload):
        with self.lock:
            p=FeedResponse()
            if not isinstance(payload,bytes) or len(payload)>2_000_000:raise ValueError('invalid Protobuf frame')
            p.ParseFromString(payload)
            if p.currentTs<=0 or p.currentTs>self.clock().timestamp()*1000+2000:raise ValueError('invalid provider timestamp')
            if self.last_message and p.currentTs<self.last_message:self.dropped+=1;return []
            if 'NSE_EQ' in p.marketInfo.segmentStatus:
                self.status_time=p.currentTs
                self.cas_status=p.marketInfo.casMarketStatus['NSE_EQ'].status if 'NSE_EQ' in p.marketInfo.casMarketStatus else None
                self.preopen_status=p.marketInfo.preOpenSessionStatus['NSE_EQ'].status if 'NSE_EQ' in p.marketInfo.preOpenSessionStatus else None
            previous=dict(self.latest)
            for key,feed in p.feeds.items():
                if key in self.mapping and feed.HasField('ltpc'):
                    m=self.symbol_metrics[self.mapping[key]['symbol']];m['received_frames']+=1
                    m['last_provider_timestamp']=datetime.fromtimestamp(p.currentTs/1000,timezone.utc).isoformat()
            updates=super().decode(payload)
            self.messages+=1
            for q in updates:
                key=q['instrument_key'];ltpc=p.feeds[key].ltpc
                old=previous.get(q['symbol'])
                if old and old['price_paise']!=q['price_paise']:self.price_changes+=1
                cp=q['previous_close_paise'];change=q['price_paise']-cp if cp else None
                q.update(provider='Upstox',feed_version='V3',exchange='NSE',segment='NSE_EQ',
                         provider_timestamp_ms=p.currentTs,provider_timestamp=datetime.fromtimestamp(p.currentTs/1000,timezone.utc).isoformat(),
                         generation=self.connection_generation,change_paise=change,change_pct=100*change/cp if cp else None,
                         change_basis='provider previous close',bid_paise=None,ask_paise=None,
                         indicative=ltpc.HasField('iep'),indicative_price_paise=paise(ltpc.iep.value) if ltpc.HasField('iep') and ltpc.iep.value>0 else None,
                         quality='AUTHORIZED_PRIVATE_LTPC',eligible_for_paper=False,eligible_for_demo=False,
                         id=str(uuid.uuid4()),sequence=self.observations+1)
                self.observations+=1
                metric=self.symbol_metrics[q['symbol']];metric['accepted_observations']+=1;metric['first_observation_received']=True
                metric['initial_snapshot_seen']|=p.type==0
                if old and old['price_paise']!=q['price_paise']:metric['price_changes']+=1
                # The first verified status applies to the connection. Require
                # a fresh independent status poll before it expires (see run).
                if self.on_quote:self.on_quote(q)
                self.latest[q['symbol']]=q
                self.history[q['symbol']].append(dict(timestamp=q['market_timestamp'],price_paise=q['price_paise'],sequence=q['sequence']))
            return updates

    def snapshot(self,symbols):
        with self.lock:
            return {s:dict(self.latest[s],eligible_for_paper=self.eligible(self.latest[s]),market_state=self.public_status()['market_state'],
                           connection_status=self.public_status()['status']) for s in symbols if s in self.latest}

    async def refresh_status(self,client):
        from .b3_connectivity import STATUS_URL
        from .b2_provider import STATUS
        r=await client.get(STATUS_URL,headers={'Authorization':'Bearer '+self._token,'Accept':'application/json'})
        if r.status_code!=200:
            with self.lock:
                self.status_time=None
                if r.status_code in (401,403):self.error=http_failure(r.status_code);self.state='AUTH_EXPIRED'
            return
        data=r.json()['data']
        names={'PRE_OPEN_START':0,'PRE_OPEN_END':1,'NORMAL_OPEN':2,'NORMAL_CLOSE':3,'CLOSING_START':4,'CLOSING_END':5}
        with self.lock:
            # The authenticated status endpoint is queried every 15 seconds;
            # status freshness refers to observation, NOT last trade freshness.
            self.market_state=STATUS.get(names.get(data.get('status')),'UNKNOWN')
            self.status_time=int(self.clock().timestamp()*1000)
            cas=data.get('cas_eligible_status',{}).get('status')
            self.cas_status=cas or None
            pre=data.get('pre_open_session_status',{}).get('status')
            self.preopen_status=pre if pre not in (None,'PRE_OPEN_END') else None

    async def run(self,*,stop,client_factory=httpx.AsyncClient,connector=SafeConnect):
        silence_upstream_logs()
        if not self.public_status()['configured']:return
        if self.running:raise RuntimeError('one upstream connection per adapter')
        self.running=True;failures=0
        try:
            while not stop.is_set() and failures<8:
                try:
                    self.set_state('CONNECTING')
                    async with client_factory(timeout=15,follow_redirects=False) as c:
                        r=await c.get(AUTH_URL,headers={'Authorization':'Bearer '+self._token,'Accept':'application/json'})
                        if r.status_code in (401,403):self.set_state('AUTH_EXPIRED',http_failure(r.status_code));return
                        if r.status_code==429:self.error='RATE_LIMITED';raise ValueError('rate limit')
                        r.raise_for_status();url=r.json()['data']['authorized_redirect_uri']
                        if not trusted_socket(url):self.error='UNTRUSTED_ENDPOINT';raise ValueError('untrusted endpoint')
                        self.auth_verified=True
                        # Each iteration authorizes afresh. A URL is used once.
                        async with connector(url,open_timeout=15,close_timeout=5,ping_interval=20,ping_timeout=20,max_size=2_000_000,max_queue=8) as ws:
                            keys=sorted(self.mapping)
                            if not 1<=len(keys)<=40:raise ValueError('bounded research-universe subscription limit')
                            if any(v['symbol'] not in self.instruments for v in self.mapping.values()):raise ValueError('instrument outside research universe')
                            await ws.send(json.dumps(dict(guid=str(uuid.uuid4()),method='sub',data=dict(mode='ltpc',instrumentKeys=keys))).encode())
                            with self.lock:
                                self.socket_verified=True;self.connection_generation=uuid.uuid4().hex;self.state='CONNECTED'
                                self.last_message=None;self.status_time=None;self.market_state='UNKNOWN';self.latest.clear()
                                self.history.clear();self.symbol_metrics.clear();self.requested_keys=set(keys)
                                self.subscriptions_sent+=1
                            next_status=0
                            try:
                                while not stop.is_set():
                                    if asyncio.get_running_loop().time()>=next_status:
                                        await self.refresh_status(c);next_status=asyncio.get_running_loop().time()+15
                                        if self.state=='AUTH_EXPIRED':return
                                    try:payload=await asyncio.wait_for(ws.recv(),timeout=2)
                                    except asyncio.TimeoutError:continue
                                    if isinstance(payload,bytes):
                                        self.decode(payload)
                                        failures=0
                                    else:self.dropped+=1
                            finally:
                                try:await ws.send(json.dumps(dict(guid=str(uuid.uuid4()),method='unsub',data=dict(instrumentKeys=keys))).encode())
                                except Exception:pass
                except asyncio.CancelledError:raise
                except Exception as exc:
                    status=getattr(getattr(exc,'response',None),'status_code',None)
                    if status in (401,403):self.set_state('AUTH_EXPIRED',http_failure(status));return
                    if status==429:self.error='RATE_LIMITED'
                    with self.lock:
                        failures+=1;self.reconnects+=1;self.state='DISCONNECTED';self.market_state='UNKNOWN';self.status_time=None
                        self.requested_keys.clear()
                        self.error=self.error or 'NETWORK_OR_PROTOCOL_FAILURE'
                    # Retain labeled last prices for viewing only, never fills.
                    try:await asyncio.wait_for(stop.wait(),timeout=30 if self.error=='RATE_LIMITED' else min(2**(failures-1),30))
                    except asyncio.TimeoutError:pass
            if failures>=8:self.set_state('RETRY_LIMIT_REACHED',self.error)
        finally:
            with self.lock:
                self.running=False;self.status_time=None;self.requested_keys.clear()
                if self.state in ('CONNECTED','STALE','CONNECTING'):self.state='DISCONNECTED'
