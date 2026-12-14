"""Standalone RAPO observatory and production scheduled job."""
import argparse
from contextlib import asynccontextmanager, closing, suppress
import asyncio
import csv
from datetime import datetime, timezone
import hmac
import json
import os
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Query, Request, Response, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from .rapo import ROOT, WEB, initialize, runtime, settings, snapshot
from .rapo_closes import ExchangeCloses
from .rapo_db import Postgres, production_store
from .rapo_portfolio_close import saved_account_at_close
from .rapo_schedule import exchange_calendar, monitor, session_phase, standby_history, tick
from .rapo_live import LiveFeedManager, derive_valuation

PAGES = ('/', '/markets', '/watchlist', '/portfolio', '/orders', '/quant', '/strategy',
         '/live-strategies', '/settings', '/rapo/portfolios', '/stocks/{symbol}')


class PreviewInstruction(BaseModel):
    strategy: Literal['S1', 'S2', 'S3']
    symbol: str
    side: Literal['BUY', 'SELL']
    quantity: int = Field(strict=True, ge=1, le=100000)


def catalog():
    # Use the existing study universe and checked-in NSE EQ identity reference.
    # The research manifest's workstation paths and data are not read.
    manifest = ROOT / 'outputs/nse_a3_5_direct/v2/free_source_manifest.json'
    symbols = {row['symbol'] for row in json.loads(manifest.read_bytes())['datasets']
               if row['status'] == 'QUALIFIED'}
    with (ROOT / 'EQUITY_L.csv').open(newline='', encoding='utf-8-sig') as source:
        result = {row['SYMBOL']: dict(symbol=row['SYMBOL'], series='EQ', isin=row['ISIN NUMBER'],
                                      identity_as_of=None, source_name='NSE equity listing reference',
                                      quality='IDENTITY_REFERENCE')
                  for row in csv.DictReader(source, skipinitialspace=True)
                  if row['SYMBOL'] in symbols and row['SERIES'] == 'EQ'}
    return dict(sorted(result.items()))


def equity_catalog():
    """Resolve any open NSE EQ holding from the checked-in identity reference."""
    with (ROOT / 'EQUITY_L.csv').open(newline='', encoding='utf-8-sig') as source:
        rows = [row for row in csv.DictReader(source, skipinitialspace=True)
                if row.get('SERIES') == 'EQ' and row.get('SYMBOL') and row.get('ISIN NUMBER')]
    grouped = {}
    for row in rows:
        grouped.setdefault(row['SYMBOL'], set()).add(row['ISIN NUMBER'])
    result = {}
    for symbol, isins in grouped.items():
        if len(isins) == 1:
            isin = next(iter(isins))
            result[symbol] = dict(symbol=symbol, series='EQ', isin=isin,
                                  instrument_key='NSE_EQ|' + isin,
                                  identity_as_of=None, source_name='NSE equity listing reference',
                                  quality='IDENTITY_REFERENCE')
    return dict(sorted(result.items()))


def valid_archive_authorization(header, credentials):
    import base64

    scheme, _, token = (header or '').partition(' ')
    try:
        supplied = base64.b64decode(token, validate=True) if scheme.lower() == 'basic' else b''
    except (ValueError, TypeError):
        supplied = b''
    return hmac.compare_digest(supplied, credentials)


def archive_websocket_session(credentials, *, at=None):
    bucket = int((time.time() if at is None else at) // 600)
    message = f'rapo-private-websocket-v1:{bucket}'.encode()
    signature = hmac.new(credentials, message, 'sha256').hexdigest()
    return f'{bucket}.{signature}'


def valid_archive_websocket_session(cookie, credentials, *, at=None):
    try:
        raw_bucket, supplied = cookie.split('.', 1)
        bucket = int(raw_bucket)
        current = int((time.time() if at is None else at) // 600)
    except (AttributeError, ValueError, TypeError):
        return False
    if bucket not in (current, current - 1):
        return False
    expected = archive_websocket_session(credentials, at=bucket * 600).split('.', 1)[1]
    return hmac.compare_digest(supplied, expected)


def prices_enabled(base):
    return not isinstance(base, Postgres) or os.environ.get('RAPO_PUBLISH_NSE_CLOSES') == '1'


def prepare(base):
    settings()
    exchange_calendar()
    initialize(base)
    snapshot(base)


def create_app(frontend=WEB, *, storage=None):
    frontend = Path(frontend)
    index = frontend / 'index.html'
    if not index.is_file():
        raise RuntimeError('Build the RAPO frontend with ops/rapo/build_frontend.sh')
    base = storage if storage is not None else production_store() or runtime()
    instruments = catalog()
    all_equities = equity_catalog()
    show_prices = prices_enabled(base)
    storage_errors = (RuntimeError, ValueError, OSError, sqlite3.Error)
    if isinstance(base, Postgres):
        from psycopg import Error
        storage_errors += (Error,)
    saved_file = os.environ.get('RAPO_SAVED_ACCOUNT_PATH') if not isinstance(base, Postgres) else None
    archive_enabled = (isinstance(base, Postgres) and
                       os.environ.get('RAPO_ARCHIVED_ACCOUNT_ENABLED') == '1')
    archive_credentials = b''
    if archive_enabled:
        archive_user = os.environ.get('RAPO_ARCHIVE_USERNAME', '')
        archive_password = os.environ.get('RAPO_ARCHIVE_PASSWORD', '')
        if not archive_user or ':' in archive_user or len(archive_password) < 16:
            raise RuntimeError('Configure archive access credentials before enabling the account archive')
        archive_credentials = (archive_user + ':' + archive_password).encode('utf-8')
    live_mode = os.environ.get('UPSTOX_DATA_MODE', '').strip().lower() == 'live'
    upstox_token = os.environ.get('RAPO_UPSTOX_ACCESS_TOKEN', '').strip()
    live_feed = LiveFeedManager(all_equities, upstox_token, enabled=archive_enabled and live_mode)
    if archive_enabled:
        async def archive_auth(request, call_next):
            # Render health probes must continue to work without credentials.
            if request.url.path == '/healthz':
                return await call_next(request)
            if not valid_archive_authorization(request.headers.get('authorization'), archive_credentials):
                return JSONResponse({'detail': 'Authentication required'}, status_code=401,
                                    headers={'WWW-Authenticate': 'Basic realm="RAPO private archive"',
                                             'Cache-Control': 'no-store'})
            response = await call_next(request)
            response.headers['Cache-Control'] = 'no-store'
            forwarded_proto = request.headers.get('x-forwarded-proto', '').split(',')[0].strip().lower()
            response.set_cookie('_rapo_ws', archive_websocket_session(archive_credentials), max_age=600, httponly=True,
                                secure=request.url.scheme == 'https' or forwarded_proto == 'https',
                                samesite='strict', path='/api/rapo/live-feed')
            return response

    @asynccontextmanager
    async def lifespan(app):
        await asyncio.to_thread(prepare, base)
        app.state.closes = await asyncio.to_thread(
            ExchangeCloses, base if isinstance(base, Postgres) else base / 'manifests/exchange_closes.json',
            instruments,
        )
        await live_feed.start()
        if isinstance(base, Postgres):
            try:
                yield
            finally:
                await live_feed.stop()
        else:
            task = asyncio.create_task(monitor(base))
            try:
                yield
            finally:
                await live_feed.stop()
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task

    app = FastAPI(title='RAPO — Regime-Adaptive Portfolio Optimization', lifespan=lifespan)
    app.state.live_feed = live_feed
    if archive_enabled:
        app.middleware('http')(archive_auth)

    @app.get('/healthz')
    def health():
        try:
            snapshot(base)
        except storage_errors:
            return JSONResponse({'status': 'REVIEW_REQUIRED'}, status_code=503)
        return {'status': 'ok', 'execution': 'PAPER_ONLY', 'recorder': 'OFF'}

    @app.get('/api/rapo/instruments')
    def instrument_list():
        return list(instruments.values())

    @app.get('/api/rapo/strategy-archive')
    def strategy_archive():
        # Never publish research through an unauthenticated deployment.
        if not archive_enabled or os.environ.get('RAPO_RESEARCH_ARCHIVE_ENABLED') != '1':
            raise HTTPException(404, 'Private research archive disabled')
        import hashlib
        path = ROOT / 'outputs/btp_strategy_demo/v1/strategy_bundle.json'
        try:
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != '58586b2633a317b3d07bc27753f52ff5f97e05641dd897f728664c9e83dad55a':
                raise ValueError('Strategy archive integrity mismatch')
            archive = json.loads(raw)
            if archive['schema'] != 'BTP_READ_ONLY_STRATEGY_DEMO_V1':
                raise ValueError('Unknown archive schema')
            snapshots = {}
            for date in archive['dates']:
                rows = {}
                for s in archive['snapshots'][date]['strategies']:
                    if s['id'] not in ('S1', 'S2', 'S3'):
                        continue
                    if s['executed'] or s['genuine']:
                        raise ValueError('Unexpected execution status')
                    rows[s['id']] = {k: s[k] for k in ('id', 'name', 'weights', 'cash_weight', 'risk_daily', 'equity_weight', 'information_through')}
                snapshots[date] = rows
            evidence = archive['evidence']
            rank = [
                {'model': row['model'], 'mean_ic': row['mean_ic'], 'dates': row['dates'],
                 'interval': {bound: row['interval'][bound] for bound in ('low', 'high')}}
                for row in evidence['rank']['summary']
            ]
            risk = [
                {'model': row['model'], 'gaussian_loss': row['gaussian_loss']}
                for row in evidence['rank']['risk']
            ]
            return {'dates': archive['dates'], 'default_date': archive['default_date'],
                    'source_label': archive['source_label'], 'snapshots': snapshots,
                    'research': {'rank': rank, 'risk': risk,
                                 'rama_x_verdict': evidence['rama_x']['historical_HMM_verdict']}}
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise HTTPException(503, 'Strategy archive review required') from exc

    @app.post('/api/rapo/live-paper-preview')
    def live_paper_preview(instruction: PreviewInstruction, request: Request):
        # The existing private archive middleware authenticates this route.
        token = os.environ.get('RAPO_UPSTOX_ACCESS_TOKEN')
        if not archive_enabled or not token:
            raise HTTPException(404, 'Private Upstox preview is disabled')
        if request.headers.get('X-RAPO-Preview') != '1':
            raise HTTPException(403, 'Explicit preview request required')
        instrument = instruments.get(instruction.symbol)
        if instrument is None:
            raise HTTPException(404, 'Unknown study instrument')

        from .rapo import CONFIG
        from .rapo_fill import configured_costs
        from .rapo_upstox import paper_preview

        try:
            study = snapshot(base)
        except storage_errors as exc:
            raise HTTPException(503, 'Study ledger review required') from exc
        portfolio = next(row for row in study['portfolios']
                         if row['id'] == 'RAPO-PAPER-' + instruction.strategy)
        try:
            costs = configured_costs(CONFIG)
        except (KeyError, ValueError):
            costs = None
        result = paper_preview(token, instrument, instruction.side, instruction.quantity, costs)
        return {**result, 'execution_enabled': False, 'strategy': instruction.strategy,
                'gate': portfolio['status'], 'strategy_reason': portfolio['reason'],
                'funded_capital_inr': portfolio['initial_capital_inr']}

    @app.get('/api/rapo/portfolios')
    def portfolios():
        try:
            return snapshot(base)
        except storage_errors as exc:
            raise HTTPException(503, 'Study ledger review required') from exc

    @app.get('/api/rapo/study-history')
    def study_history():
        return standby_history(base)

    @app.get('/api/rapo/exchange-closes')
    def exchange_closes():
        now = datetime.now(timezone.utc)
        if not show_prices:
            return {'session': None, 'latest_completed_session': None,
                    'market_phase': session_phase(now), 'prices': {}}
        return app.state.closes.view(now, refresh=not isinstance(base, Postgres))

    @app.get('/api/rapo/market-snapshot')
    def market_snapshot_endpoint(response: Response, symbols: list[str] = Query(default=[])):
        # Market data is fetched server-side; never send the Upstox token to the browser.
        response.headers['Cache-Control'] = 'no-store, private'
        from .rapo_upstox import market_snapshot
        if not archive_enabled or not live_mode:
            return {'status': 'PRIVATE_MARKET_DATA_DISABLED', 'connection': 'DISCONNECTED',
                    'message': 'Private market-data access is disabled on this installation.',
                    'exchange_status': None, 'market_state': 'UNKNOWN', 'quotes': {}}
        return market_snapshot(upstox_token, all_equities, symbols)

    @app.websocket('/api/rapo/live-feed')
    async def live_market_feed(websocket: WebSocket):
        cookie = websocket.cookies.get('_rapo_ws', '')
        cookie_valid = valid_archive_websocket_session(cookie, archive_credentials) if archive_enabled else False
        if not archive_enabled or not (valid_archive_authorization(
                websocket.headers.get('authorization'), archive_credentials) or cookie_valid):
            await websocket.close(code=4401)
            return
        await websocket.accept()
        if not live_feed.enabled:
            await websocket.send_json(dict(type='status', status=live_feed.public_status()))
            await websocket.close(code=1008)
            return
        client_id = uuid.uuid4().hex
        queue = live_feed.register(client_id)
        await websocket.send_json(dict(type='status', status=live_feed.public_status()))
        receive_task = asyncio.create_task(websocket.receive_json())
        queue_task = asyncio.create_task(queue.get())
        try:
            while True:
                done, _ = await asyncio.wait((receive_task, queue_task),
                                             return_when=asyncio.FIRST_COMPLETED)
                if receive_task in done:
                    try:
                        request = receive_task.result()
                    except WebSocketDisconnect:
                        break
                    if not isinstance(request, dict) or request.get('type') != 'subscribe':
                        await websocket.close(code=1008)
                        break
                    try:
                        await live_feed.configure(client_id, request)
                    except ValueError:
                        await websocket.close(code=1008)
                        break
                    receive_task = asyncio.create_task(websocket.receive_json())
                if queue_task in done:
                    await websocket.send_json(queue_task.result())
                    queue_task = asyncio.create_task(queue.get())
        except (WebSocketDisconnect, RuntimeError):
            pass
        finally:
            receive_task.cancel()
            queue_task.cancel()
            await asyncio.gather(receive_task, queue_task, return_exceptions=True)
            await live_feed.unregister(client_id)

    @app.get('/api/rapo/history/{symbol}')
    def history(symbol: str, limit: Annotated[int, Query(ge=1, le=1733)] = 252):
        if symbol not in instruments:
            raise HTTPException(404, 'Unknown study instrument')
        if not show_prices:
            reports = []
        elif isinstance(base, Postgres):
            reports = base.close_reports(limit)
        else:
            paths = sorted((base / 'manifests').glob('exchange-close-????-??-??.json'))[-limit:]
            reports = [json.loads(path.read_bytes()) for path in paths]
        records = []
        for report in reports:
            row = report['prices'].get(symbol, {})
            if row.get('isin') == instruments[symbol]['isin'] and row.get('bar'):
                records.append(dict(date=report['session'], **row['bar']))
        return {'records': records, 'source_name': 'Official NSE daily report observations'}

    @app.get('/api/rapo/saved-portfolio')
    def saved_portfolio():
        if archive_enabled:
            try:
                with base.connect() as db:
                    db.execute('SET TRANSACTION READ ONLY')
                    row = db.execute('SELECT payload FROM rapo_study.saved_account_archive '
                                     'WHERE source_sha256=%s',
                                     ('8b6453eb8032975e41c13ef302b793e0ff25e6f65129c85ee82e1186510587e5',)).fetchone()
            except storage_errors as exc:
                raise HTTPException(503, 'Saved archive review required') from exc
            if row:
                payload = row[0]
                if live_feed.enabled:
                    from .rapo_upstox import market_snapshot
                    account = payload.get('account') if isinstance(payload, dict) else None
                    symbols = [position.get('symbol') for position in account.get('positions', [])
                               if isinstance(position, dict)] if isinstance(account, dict) else []
                    snapshot_now = market_snapshot(upstox_token, all_equities, symbols)
                    if isinstance(account, dict):
                        valued = derive_valuation(account, snapshot_now.get('quotes', {}),
                                                  snapshot_now.get('market_state'),
                                                  now=datetime.now(timezone.utc))
                        payload = {**payload, 'account': valued,
                                   'valuation_source': 'UPSTOX_V3_LAST_TRADE' if valued and
                                   valued.get('valuation_status') == 'COMPLETE_LAST_TRADE' else
                                   'UPSTOX_V3_MARKET_DATA'}
                return payload
        if not saved_file:
            return dict(account=None, fees_paise=None, orders=[], valuation_session=None)
        path = Path(saved_file).expanduser().resolve()
        if not path.is_file() or any(path.with_name(path.name + suffix).exists()
                                     for suffix in ('-wal', '-shm', '-journal')):
            raise HTTPException(503, 'A closed paper account snapshot is required')
        close = app.state.closes.view(datetime.now(timezone.utc))
        try:
            with closing(sqlite3.connect(path.as_uri() + '?mode=ro&immutable=1', uri=True)) as db:
                db.row_factory = sqlite3.Row
                payload = saved_account_at_close(db, close, instruments)
                if live_feed.enabled and payload.get('account'):
                    from .rapo_upstox import market_snapshot
                    symbols = [position['symbol'] for position in payload['account']['positions']]
                    snapshot_now = market_snapshot(upstox_token, all_equities, symbols)
                    payload['account'] = derive_valuation(payload['account'], snapshot_now.get('quotes', {}),
                                                          snapshot_now.get('market_state'),
                                                          now=datetime.now(timezone.utc))
                    payload['valuation_source'] = 'UPSTOX_V3_MARKET_DATA'
                return payload
        except sqlite3.Error as exc:
            raise HTTPException(503, 'The paper account snapshot could not be read') from exc

    @app.get('/rapo', include_in_schema=False)
    @app.get('/rapo/', include_in_schema=False)
    def rapo_index():
        return RedirectResponse('/portfolio', status_code=308)

    def page():
        return FileResponse(index, headers={'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'})

    for path in PAGES:
        app.add_api_route(path, page, methods=['GET'], include_in_schema=False)
    app.mount('/terminal-assets', StaticFiles(directory=frontend), name='rapo-assets')
    return app


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=('migrate', 'observe'))
    args = parser.parse_args()
    base = production_store() or runtime()
    prepare(base)
    if args.command == 'observe':
        now = datetime.now(timezone.utc)
        report = tick(base, now)
        close = {'session': None, 'latest_completed_session': None}
        if prices_enabled(base):
            close = ExchangeCloses(
                base if isinstance(base, Postgres) else base / 'manifests/exchange_closes.json', catalog(),
            ).view(now)
        print(json.dumps({'session_phase': report['session_phase'], 'collector': report['collector'],
                          'close_session': close['session'],
                          'latest_completed_session': close['latest_completed_session']}))


if __name__ == '__main__':
    main()
