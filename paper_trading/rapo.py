"""Read-only observatory over independent, unactivated paper study ledgers."""
import argparse
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import tomllib

from .rapo_db import Postgres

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
    path = Path(os.environ.get('RAPO_RUNTIME_DIR') or ROOT / 'rapo_runtime').expanduser().resolve()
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
    default = capital_amount(os.environ.get('RAPO_INITIAL_CAPITAL_INR') or None)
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


@contextmanager
def open_ledger(base, key, *, write=False):
    if isinstance(base, Postgres):
        with base.ledger(key, write=write) as db:
            yield db
        return
    mode = 'rw' if write else 'ro'
    with closing(sqlite3.connect(ledger(base, key).as_uri() + '?mode=' + mode, uri=True)) as db, db:
        if write:
            db.execute('BEGIN IMMEDIATE')
        yield db


def initialize(base):
    if isinstance(base, Postgres):
        base.migrate(STRATEGIES)
        return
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
        with open_ledger(base, key) as db:
            if not isinstance(base, Postgres) and db.execute('PRAGMA quick_check').fetchone() != ('ok',):
                raise ValueError('Ledger integrity failure')
            if db.execute('SELECT id FROM identity').fetchall() != [(key,)]:
                raise ValueError('Ledger integrity failure')
            if db.execute('SELECT 1 FROM events LIMIT 1').fetchone():
                raise ValueError('Unexpected events in standby ledger; operator review required')
        portfolios.append(dict(id='RAPO-PAPER-'+key,name=name,status='BLOCKED_PENDING_QUALIFICATION' if key=='S3' else 'BLOCKED_PENDING_EVIDENCE',
                               reason=reason,configured_capital_inr=capital[key],initial_capital_inr=None,cash=None,holdings=[],nav=None,activation=None,trade_count=0))
    return dict(study_months=months,interim_review_month=5,cost_policy_status=cost_status,portfolios=portfolios,recorder='OFF',disk_free_bytes=None if isinstance(base, Postgres) else shutil.disk_usage(base).free)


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
    from .rapo_app import create_app as standalone

    return standalone(frontend)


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
