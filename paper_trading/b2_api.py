"""B2 endpoints extend the existing local account/API, not a second app."""
import asyncio,json,os
from contextlib import asynccontextmanager
from datetime import datetime,timezone
from pathlib import Path
from typing import Annotated,Literal
from fastapi import WebSocket,WebSocketDisconnect,Query
from pydantic import Field
from .schemas import Request,CreateAccount,SubmitOrder,AccountView
from .engine import Engine,DomainError
from .b2_market import SyntheticStream,SYNTHETIC_LABEL,STREAM_NAME
from .b2_provider import UpstoxV3
from .b2_research import hmm_archive,allocation,forward_signal_status

class Watch(Request):
    symbol:Annotated[str,Field(pattern=r'^[A-Z0-9-]{1,20}$')]
    enabled:bool

class ReviewedOrder(SubmitOrder):
    accepted_price_paise:Annotated[int,Field(ge=1,le=1_000_000_000)]

class AuthorizedOrder(ReviewedOrder):
    acknowledge_synthetic:Literal[False]=False
    acknowledge_authorized:Literal[True]

class AuthorizedEngine(Engine):
    fill_assumption='Authorized Upstox LTPC approximate paper fill; no bid/ask, spread, queue, liquidity or actual exchange execution claim'
    pnl_label='AUTHORIZED_QUOTE_FORWARD_PAPER_PNL_NOT_EXCHANGE_EXECUTION'
    def quote_view(self,q):
        # Reuse original timing/identity checks without ever changing its source.
        original=dict(q);synthetic=original|dict(source_type='DEMO_SYNTHETIC',quality='SYNTHETIC_TEST_ONLY')
        valid=super().quote_view(synthetic)['eligible_for_demo']
        return original|dict(freshness_seconds=super().quote_view(synthetic)['freshness_seconds'],
            eligible_for_demo=valid and original['source_type']=='LIVE_OR_DELAYED_AUTHORIZED' and original['quality']=='AUTHORIZED_PRIVATE_LTPC')
    def issue_quote(self,symbol):raise DomainError('NO_SYNTHETIC_FALLBACK','Authorized accounts cannot generate synthetic quotes',503)

def register(app,engine,research,origins,settings=None):
    stream=SyntheticStream(engine)
    from .b3_config import Settings
    from .b3_universe import active
    from .b3_provider import PilotProvider
    from .b3_account import ProviderAccount
    settings=settings or Settings()
    mapping,mapping_report=active(research.instruments) if settings.enabled else ({},{})
    provider=PilotProvider(research.instruments,settings,mapping,clock=engine.clock)
    provider.mapping_report=mapping_report
    app.state.stream=stream;app.state.provider=provider
    # Distinct files, balances and ledgers. Merely selecting a display mode
    # never transforms an existing synthetic account into an authorized one.
    live=ProviderAccount(engine.path.with_name(engine.path.stem+'-authorized.sqlite3'),research.instruments,provider,clock=engine.clock)
    app.state.authorized_engine=live
    ui_path=engine.path.with_name(engine.path.stem+'-ui.sqlite3')
    import sqlite3
    with sqlite3.connect(ui_path) as db:db.execute('CREATE TABLE IF NOT EXISTS watchlist(symbol TEXT PRIMARY KEY)')

    @asynccontextmanager
    async def lifespan(_):
        stop=asyncio.Event();task=None
        if provider.public_status()['configured']:task=asyncio.create_task(provider.run(stop=stop))
        try:yield
        finally:
            stop.set()
            if task:task.cancel();await asyncio.gather(task,return_exceptions=True)
    app.router.lifespan_context=lifespan

    def account_engine(mode):
        if mode=='SYNTHETIC_STREAM':return engine
        if mode!='AUTHORIZED_LIVE':raise DomainError('READ_ONLY_MODE','Historical/unavailable mode cannot trade',409)
        return live

    @app.get('/api/v2/status')
    def status():return dict(name='NSE QuantLab',provider=provider.public_status(),synthetic_label=SYNTHETIC_LABEL,
        quote_lifetime_seconds=30,stream_interval_seconds=stream.interval,authorized_stream_interval_seconds=.25,timezone='Asia/Kolkata',
        exchange_session='UNVERIFIED_WITHOUT_PROVIDER_STATUS',calendar='Current holiday/special-session/CAS eligibility not activated; no weekday-only live execution assumption',
        indices=[dict(symbol='NIFTY 50',status='UNAVAILABLE_WITHOUT_AUTHORIZED_INDEX_DATA')],top_movers=None,
        account_modes=['SYNTHETIC_STREAM','AUTHORIZED_LIVE'],authorized_paper_enabled=provider.public_status()['configured'],broker=False)

    @app.get('/api/v2/instrument-status')
    def instrument_status():
        with provider.lock:
            return dict(schema_version='B3_1_INSTRUMENT_STATUS_V1',instruments=provider.symbol_statuses(research.instruments),
                        provider=provider.public_status(),subscription_acknowledgment='No separate success acknowledgment inferred; first actual observation confirms delivery')

    @app.get('/api/v2/watchlist')
    def watchlist():
        with sqlite3.connect(ui_path) as db:return [r[0] for r in db.execute('SELECT symbol FROM watchlist ORDER BY symbol')]

    @app.post('/api/v2/watchlist')
    def toggle(request:Watch):
        engine.instrument(request.symbol)
        with sqlite3.connect(ui_path) as db:
            if request.enabled:db.execute('INSERT OR IGNORE INTO watchlist VALUES(?)',(request.symbol,))
            else:db.execute('DELETE FROM watchlist WHERE symbol=?',(request.symbol,))
        return watchlist()

    @app.get('/api/v2/stream-history/{symbol}')
    def history(symbol:str):return dict(label=SYNTHETIC_LABEL,records=stream.history(symbol),source_type='DEMO_SYNTHETIC')

    @app.get('/api/v2/account')
    def account(mode:str='SYNTHETIC_STREAM'):
        if mode=='AUTHORIZED_LIVE':
            a=live.account()
            return AccountView.model_validate(a).model_dump()|dict(revision=a.get('revision',0),label=live.pnl_label,available=provider.public_status()['configured'])
        a=account_engine(mode).account()
        return AccountView.model_validate(a).model_dump()|dict(revision=a.get('revision',0))

    @app.post('/api/v2/account')
    def create(request:CreateAccount,mode:str='SYNTHETIC_STREAM'):
        if mode=='AUTHORIZED_LIVE' and not provider.public_status()['configured']:raise DomainError('LIVE_NOT_AVAILABLE','Prepare current official instrument mapping and authorized data; no synthetic fallback',503)
        return account_engine(mode).create(request)

    @app.post('/api/v2/orders')
    def order(request:ReviewedOrder|AuthorizedOrder,mode:str='SYNTHETIC_STREAM'):
        if mode=='AUTHORIZED_LIVE' and not provider.public_status()['configured']:raise DomainError('LIVE_NOT_AVAILABLE','Authorized provider unavailable; no synthetic fallback',503)
        if mode=='SYNTHETIC_STREAM' and (isinstance(request,AuthorizedOrder) or request.acknowledge_synthetic is not True):raise DomainError('MODE_MISMATCH','Synthetic orders require the synthetic contract')
        return account_engine(mode).submit(request)

    @app.get('/api/v2/activity')
    def activity(mode:str='SYNTHETIC_STREAM'):
        if mode=='AUTHORIZED_LIVE':return live.activity()|dict(label=live.pnl_label)
        return account_engine(mode).activity()

    @app.get('/api/v2/research/hmm')
    def hmm():return hmm_archive(research)

    @app.get('/api/v2/strategy/preview')
    def strategy(method:str='minimum_variance'):
        return allocation(research,method)

    @app.get('/api/v2/strategy/status')
    def strategy_status():return forward_signal_status()

    @app.websocket('/api/v2/stream')
    async def feed(ws:WebSocket):
        if ws.headers.get('origin') not in origins or ws.client.host not in ('127.0.0.1','::1','testclient'):
            await ws.close(code=1008);return
        if stream.clients>=8:await ws.close(code=1013);return
        await ws.accept();stream.clients+=1
        try:
            request=await asyncio.wait_for(ws.receive_json(),timeout=5)
            if not isinstance(request,dict):await ws.close(code=1008);return
            symbols=request.get('symbols',[]);mode=request.get('mode')
            if not isinstance(symbols,list) or not 1<=len(symbols)<=40 or any(not isinstance(s,str) for s in symbols) or len(set(symbols))!=len(symbols) or any(s not in research.instruments for s in symbols) or mode not in ('SYNTHETIC_STREAM','AUTHORIZED_LIVE'):
                await ws.close(code=1008);return
            while True:
                if mode=='SYNTHETIC_STREAM':
                    quotes=await stream.snapshot(symbols);a=engine.account();label=SYNTHETIC_LABEL
                else:
                    a=live.account()
                    with provider.lock:
                        quotes=provider.snapshot(symbols);label='UPSTOX — AUTHORIZED MARKET DATA' if quotes and provider.auth_verified else 'AUTHORIZED PROVIDER — '+provider.state
                        provider_status=provider.public_status();instrument_statuses=provider.symbol_statuses(symbols)
                await ws.send_json(dict(type='snapshot',mode=mode,label=label,quotes=quotes,account=a,
                    provider=provider_status if mode=='AUTHORIZED_LIVE' else provider.public_status(),
                    instrument_statuses=instrument_statuses if mode=='AUTHORIZED_LIVE' else {},server_timestamp=engine.clock().isoformat()))
                try:
                    await asyncio.wait_for(ws.receive_text(),timeout=.25 if mode=='AUTHORIZED_LIVE' else stream.interval)
                except asyncio.TimeoutError:pass
        except (WebSocketDisconnect,asyncio.TimeoutError):pass
        finally:stream.clients-=1
