"""Read-only observatory over independent, unactivated paper study ledgers."""
import argparse
import asyncio
from contextlib import asynccontextmanager, closing, suppress
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
from importlib import import_module
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import tomllib

from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'ops/rapo/study.toml'
WEB = ROOT / 'paper_trading/frontend/dist/rapo-unified'
STRATEGIES = {
    'S1': ('RAMA-Rank', 'A new frozen Ridge ranking and verified decision cutoff are required.'),
    'S2': ('Ridge + Markowitz', 'A new qualified mean vector, covariance and decision window are required.'),
    'S3': ('HMM + Markowitz', 'The original HMM cohort and causal covariance history require qualification.'),
}
FOLDERS = ('database', 'logs', 'health', 'backups', 'daily_reports', 'monthly_reports', 'portfolio_exports', 'manifests')


def runtime():
    path = Path(os.environ.get('RAPO_RUNTIME_DIR', ROOT / 'rapo_runtime')).expanduser().resolve()
    if path != ROOT / 'rapo_runtime' and (path.is_relative_to(ROOT) or ROOT.is_relative_to(path)):
        raise ValueError('Use rapo_runtime or a dedicated external study directory')
    marker = path / '.rapo-study-v1'
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if not marker.exists():
        if any(path.iterdir()):
            raise ValueError('Directory already contains unrelated data')
        marker.touch(exist_ok=False)
    for folder in FOLDERS:
        target = path / folder
        if target.is_symlink():
            raise ValueError('Unexpected storage link')
        target.mkdir(mode=0o700, exist_ok=True)
    return path


def capital_amount(raw):
    if raw is None:
        return None
    try:
        amount = Decimal(raw)
        if amount.is_finite() and amount > 0 and amount == amount.quantize(Decimal('.01')):
            return format(amount, '.2f')
    except (InvalidOperation, TypeError, ValueError):
        pass
    raise ValueError('Capital must be positive with whole paise')


def settings():
    config = tomllib.loads(CONFIG.read_text())
    months = config['study']['months']
    if months != 6 or config['execution'] != {'mode':'PAPER_ONLY','recorder_enabled':False}:
        raise ValueError('Invalid study configuration')
    default = capital_amount(os.environ.get('RAPO_INITIAL_CAPITAL_INR'))
    proposed = config.get('capital_inr', {})
    if proposed.keys() - STRATEGIES.keys():
        raise ValueError('Unknown portfolio capital key')
    return months, {key: capital_amount(proposed[key]) if key in proposed else default
                    for key in STRATEGIES}


def ledger(base, key):
    if key not in STRATEGIES:
        raise ValueError('Unknown strategy')
    path = base/'database'/f'RAPO-PAPER-{key}.sqlite3'
    if path.is_symlink():
        raise ValueError('Unexpected database link')
    return path


def initialize(base):
    for key in STRATEGIES:
        with closing(sqlite3.connect(ledger(base,key))) as db, db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('CREATE TABLE IF NOT EXISTS identity (id TEXT PRIMARY KEY)')
            prior = db.execute('SELECT id FROM identity').fetchall()
            if prior and prior != [(key,)]:
                raise ValueError('Ledger identity mismatch')
            db.execute('INSERT OR IGNORE INTO identity VALUES (?)',(key,))
            db.execute('CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY, event_id TEXT UNIQUE NOT NULL, utc TEXT NOT NULL, kind TEXT NOT NULL, body TEXT NOT NULL)')
            for op in ('UPDATE','DELETE'):
                db.execute(f"CREATE TRIGGER IF NOT EXISTS forbid_{op} BEFORE {op} ON events BEGIN SELECT RAISE(ABORT,'append only'); END")


def snapshot(base):
    from .rapo_fill import configured_costs
    from zoneinfo import ZoneInfo

    months, capital = settings()
    try:
        costs = configured_costs(CONFIG)
    except (KeyError, ValueError):
        cost_status = 'MISSING_OR_INVALID'
    else:
        today = datetime.now(ZoneInfo('Asia/Kolkata')).date()
        cost_status = 'CONFIGURED' if costs.effective_from <= today <= costs.effective_through else 'OUTSIDE_EFFECTIVE_DATES'
    portfolios = []
    for key,(name,reason) in STRATEGIES.items():
        with closing(sqlite3.connect(ledger(base,key).as_uri()+'?mode=ro',uri=True)) as db:
            if db.execute('PRAGMA quick_check').fetchone()!=('ok',) or db.execute('SELECT id FROM identity').fetchall()!=[(key,)]:
                raise ValueError('Ledger integrity failure')
            if db.execute('SELECT 1 FROM events LIMIT 1').fetchone():
                raise ValueError('Unexpected events in standby ledger; operator review required')
        portfolios.append(dict(id='RAPO-PAPER-'+key,name=name,status='BLOCKED_PENDING_QUALIFICATION' if key=='S3' else 'BLOCKED_PENDING_EVIDENCE',
                               reason=reason,configured_capital_inr=capital[key],initial_capital_inr=None,cash=None,holdings=[],nav=None,activation=None,trade_count=0))
    return dict(study_months=months,interim_review_month=5,cost_policy_status=cost_status,portfolios=portfolios,recorder='OFF',disk_free_bytes=shutil.disk_usage(base).free)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def backup(base):
    dest=Path(tempfile.mkdtemp(prefix=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ-'),dir=base/'backups'))
    for key in STRATEGIES:
        path=ledger(base,key)
        with closing(sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)) as src, closing(sqlite3.connect(dest/path.name)) as dst:
            src.backup(dst)
    shutil.copyfile(CONFIG,dest/'study.toml')
    for folder in ('manifests','daily_reports','monthly_reports'):
        shutil.copytree(base/folder,dest/folder)
    files={str(p.relative_to(dest)):digest(p) for p in dest.rglob('*') if p.is_file()}
    (dest/'checksums.json').write_text(json.dumps(files,indent=2))
    return dest


def restore_check(dest):
    with tempfile.TemporaryDirectory() as tmp:
        copy=Path(tmp)/'copy'
        shutil.copytree(dest,copy)
        pins=json.loads((copy/'checksums.json').read_text())
        if pins!={str(p.relative_to(copy)):digest(p) for p in copy.rglob('*') if p.is_file() and p!=copy/'checksums.json'}:
            raise ValueError('Backup checksum mismatch')
        for key in STRATEGIES:
            with closing(sqlite3.connect((copy/f'RAPO-PAPER-{key}.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
                if db.execute('PRAGMA integrity_check').fetchall()!=[('ok',)] or db.execute('SELECT id FROM identity').fetchall()!=[(key,)]:
                    raise ValueError('Restored portfolio failed validation')


def create_app(frontend=WEB, *, port=8074):
    base=runtime()
    settings()
    initialize(base)
    from .rapo_closes import ExchangeCloses
    from .rapo_portfolio_close import saved_account_at_close
    from .rapo_schedule import monitor, standby_history
    evaluation = import_module('deliverables.BTP_FINAL_EVALUATION_2026-11-26.demo_app')
    index = frontend / 'index.html'
    if not index.is_file():
        raise RuntimeError('Build the unified frontend with ops/rapo/build_frontend.sh')
    html = index.read_text().replace(
        '<head>', "<head><script>localStorage.setItem('qlab-mode','HISTORICAL_RESEARCH')</script>", 1
    )
    app = evaluation.create_app()
    app.title = 'RAPO — Regime-Adaptive Portfolio Optimization'
    for route in app.router.routes:
        if getattr(route, 'name', None) == 'native-strategy-terminal':
            route.app = StaticFiles(directory=frontend)
            break
    else:
        raise RuntimeError('Original terminal asset mount was not found')

    @app.middleware('http')
    async def unified_page(request, call_next):
        response = await call_next(request)
        path = request.url.path
        if request.method == 'GET' and response.status_code == 200 and (
            path in {'/', '/live-strategies', '/markets', '/watchlist', '/portfolio',
                     '/orders', '/quant', '/strategy', '/settings'} or path.startswith('/stocks/')
        ):
            return HTMLResponse(html, headers={'Cache-Control': 'no-store',
                                               'X-Content-Type-Options': 'nosniff'})
        return response

    evaluation_lifespan = app.router.lifespan_context

    @asynccontextmanager
    async def lifespan(app):
        async with evaluation_lifespan(app):
            task = asyncio.create_task(monitor(base))
            try:
                yield
            finally:
                task.cancel()
                with suppress(asyncio.CancelledError):
                    await task

    app.router.lifespan_context = lifespan

    @app.middleware('http')
    async def preview_origin(request, call_next):
        # The sealed preview guard knows the original evaluation port (8000).
        # Accept its exact same-origin equivalent on the combined local service.
        if request.method == 'POST' and request.url.path == evaluation.PREVIEW:
            origin = request.headers.get('origin')
            host = request.headers.get('host')
            if origin and host in {f'127.0.0.1:{port}', f'localhost:{port}'}:
                if origin != f'http://{host}':
                    return JSONResponse({'error': {'code': 'LOCAL_EXPLICIT_ACTION_REQUIRED'}}, 403)
                evaluation_origin = origin.removesuffix(f':{port}').encode('ascii') + b':8000'
                request.scope['headers'] = [
                    (key, evaluation_origin if key == b'origin' else value)
                    for key, value in request.scope['headers']
                ]
        return await call_next(request)

    original_route_count = len(app.router.routes)

    closes = ExchangeCloses(base / 'manifests' / 'exchange_closes.json',
                            app.state.research.instruments)

    @app.get('/api/rapo/exchange-closes')
    def exchange_closes():
        return closes.view(datetime.now(timezone.utc))

    @app.get('/api/rapo/saved-portfolio')
    def saved_portfolio():
        close = closes.view(datetime.now(timezone.utc))
        with app.state.authorized_engine.connection() as db:
            return saved_account_at_close(db, close, app.state.research.instruments)

    @app.get('/api/rapo/study-history')
    def study_history():
        return standby_history(base)

    @app.get('/rapo/portfolios', include_in_schema=False)
    def study_page():
        return HTMLResponse(html, headers={'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff'})

    @app.get('/api/rapo/portfolios')
    def portfolios():
        return snapshot(base)
    from .strategy_demo_api import create_app as archived_research
    app.mount('/archive',archived_research())
    @app.get('/rapo', include_in_schema=False)
    @app.get('/rapo/', include_in_schema=False)
    def rapo_index():
        return RedirectResponse('/portfolio', status_code=308)

    # Match the new module and its API before the legacy SPA fallback.
    routes = app.router.routes
    routes[:] = routes[original_route_count:] + routes[:original_route_count]
    return app


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('command',choices=['status','report','backup','restore-check'])
    parser.add_argument('backup_path',nargs='?',type=Path)
    args=parser.parse_args()
    base=runtime()
    if args.command=='restore-check':
        if not args.backup_path:parser.error('Supply a backup directory')
        restore_check(args.backup_path)
        print('Backup restored and checked in temporary storage')
    else:
        initialize(base)
        result=snapshot(base)
        if args.command=='backup': print(backup(base))
        elif args.command=='report':
            stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            with (base/'daily_reports'/f'{stamp}.json').open('x') as f:json.dump(result,f,indent=2)
            print(stamp)
        else: print(json.dumps(result,indent=2))
