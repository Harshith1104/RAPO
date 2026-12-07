from contextlib import closing
import sqlite3
from datetime import datetime,timezone,timedelta,date
from types import SimpleNamespace
import pytest
from paper_trading import rapo
from paper_trading.rapo_fill import CostPolicy,modeled_fill

@pytest.fixture
def study(tmp_path,monkeypatch):
    monkeypatch.setenv('RAPO_RUNTIME_DIR',str(tmp_path/'study'))
    monkeypatch.delenv('RAPO_INITIAL_CAPITAL_INR',raising=False)
    base=rapo.runtime()
    rapo.initialize(base)
    return base

def test_restart_and_unfunded(study):
    before=rapo.snapshot(study)
    rapo.initialize(study)
    assert before['portfolios']==rapo.snapshot(study)['portfolios']
    assert len(list((study/'database').glob('*.sqlite3')))==3
    assert all(p['cash'] is None and p['activation'] is None for p in before['portfolios'])

def test_isolation_and_tamper(study):
    with closing(sqlite3.connect(rapo.ledger(study,'S1'))) as db,db:
        db.execute("INSERT INTO events VALUES(1,'fixture','test','test','{}')")
        with pytest.raises(sqlite3.IntegrityError):db.execute('DELETE FROM events')
    for key in ('S2','S3'):
        with closing(sqlite3.connect(rapo.ledger(study,key))) as db:
            assert db.execute('SELECT count(*) FROM events').fetchone()==(0,)
    with pytest.raises(ValueError,match='Unexpected events'):rapo.snapshot(study)

def test_restore_and_tampered_backup(study):
    dest=rapo.backup(study)
    rapo.restore_check(dest)
    (dest/'study.toml').write_text('tampered')
    with pytest.raises(ValueError):rapo.restore_check(dest)

@pytest.mark.parametrize('raw',['0','NaN','-1','5.001'])
def test_bad_capital(monkeypatch,raw):
    monkeypatch.setenv('RAPO_INITIAL_CAPITAL_INR',raw)
    with pytest.raises(ValueError):rapo.settings()

def test_fill():
    at=datetime.now(timezone.utc)
    q=SimpleNamespace(eligible=True,isin='fixture',instrument_key='fixture',provider='Upstox',source_type='LIVE_OR_DELAYED_AUTHORIZED',quote_id='fixture',price_paise=10000,
                      **{k:at.isoformat() for k in ['market_timestamp','provider_timestamp','receive_timestamp']})
    identity={'isin':'fixture','instrument_key':'fixture'}
    status=dict(authentication_verified=True,live_connection_verified=True,market_state='MARKET_OPEN')
    costs=CostPolicy(date.min,date.max,5,10,'fixture')
    assert modeled_fill(q,identity,status,at,'BUY',2,costs)['cash_delta_paise']==-20031
    with pytest.raises(ValueError):modeled_fill(q,identity,status,at+timedelta(seconds=31),'SELL',2,costs)


def test_atomic_settlement_and_restart(study):
    from paper_trading.rapo_accounting import settle, balances, anniversary
    assert anniversary(date(2023, 8, 31), 6) == date(2024, 2, 29)
    at = datetime.now(timezone.utc)
    q = SimpleNamespace(eligible=True, isin='test', instrument_key='key', provider='Upstox',
                        source_type='LIVE_OR_DELAYED_AUTHORIZED', quote_id='t', price_paise=10000,
                        **{k: at.isoformat() for k in ['market_timestamp','provider_timestamp','receive_timestamp']})
    args = (q, {'isin':'test', 'instrument_key':'key'},
            dict(authentication_verified=True,live_connection_verified=True,market_state='MARKET_OPEN'), at)
    costs = CostPolicy(date.min,date.max,5,10,'fixture')
    def order(key, side, size):
        return settle(study, 'S1', key, *args, side, size, costs, 1000)
    with pytest.raises(ValueError, match='Unfunded'):
        order('1','BUY',2)
    with closing(sqlite3.connect(rapo.ledger(study,'S1'))) as db, db:
        db.execute("""INSERT INTO events VALUES (1,'fund','fixture','FUND','{"capital_paise":50000}')""")
    assert order('1','BUY',2) == order('1','BUY',2)
    with pytest.raises(ValueError, match='Conflicting replay'):
        order('1','BUY',1)
    with pytest.raises(ValueError, match='Insufficient cash'):
        order('2','BUY',3)
    with pytest.raises(ValueError, match='Short sale'):
        order('3','SELL',3)
    order('4','SELL',2)
    with closing(sqlite3.connect(rapo.ledger(study,'S1'))) as db:
        assert balances(db) == (49939, {'test':0})
        assert db.execute('SELECT COUNT(*) FROM events').fetchone() == (3,)


def test_calendar_and_idempotent_daily_report(study):
    from paper_trading.rapo_schedule import session_phase, tick, ZONE
    after_close = datetime(2026,12,4,18,tzinfo=ZONE)
    assert session_phase(datetime(2027,1,1,12,tzinfo=ZONE)) == 'CALENDAR_UNAVAILABLE'
    assert session_phase(datetime(2026,12,6,12,tzinfo=ZONE)) == 'NON_SESSION'
    tick(study, after_close)
    report, = (study/'daily_reports').glob('*')
    original = report.read_bytes()
    tick(study, after_close+timedelta(hours=1))
    assert report.read_bytes() == original


def test_standalone_app_preserves_rapo_routes_and_standby(study, monkeypatch):
    import re
    from fastapi.testclient import TestClient

    from paper_trading.rapo_closes import ExchangeCloses

    # Route checks are deterministic and do not contact the exchange.
    monkeypatch.setattr(ExchangeCloses, 'view', lambda *args, **kwargs: {'session': None, 'prices': {}})
    with TestClient(rapo.create_app(), base_url='http://127.0.0.1:8074') as client:
        original = client.get('/')
        assert original.status_code == 200
        assert '<title>RAPO — ' in original.text
        for path in ('/markets', '/stocks/INFY', '/orders', '/strategy', '/live-strategies', '/rapo/portfolios'):
            assert client.get(path).text == original.text
        for path in ('/rapo', '/rapo/'):
            assert client.get(path, follow_redirects=False).headers['location'] == '/portfolio'
        assert client.get('/portfolio').text == original.text
        assets = re.findall(r'(?:src|href)="(/terminal-assets/[^"]+)"', original.text)
        assert assets
        assert all(client.get(asset).status_code == 200 for asset in assets)
        assert client.get('/terminal-assets/missing.js').status_code == 404
        assert client.get('/api/missing').status_code == 404
        assert client.get('/healthz').json()['execution'] == 'PAPER_ONLY'
        assert len(client.get('/api/rapo/instruments').json()) == 40
        assert client.get('/api/rapo/history/INFY').json()['records'] == []
        assert client.get('/api/rapo/history/UNKNOWN').status_code == 404
        assert client.get('/api/rapo/history/INFY?limit=1734').status_code == 422
        assert client.get('/api/rapo/exchange-closes').json()['prices'] == {}
        history = client.get('/api/rapo/study-history').json()['sessions']
        assert all(row['collector'] == 'OFF' and all(p['nav'] is None for p in row['portfolios'])
                   for row in history)
        saved = client.get('/api/rapo/saved-portfolio').json()
        assert saved == dict(account=None, fees_paise=None, orders=[], valuation_session=None)
        data = client.get('/api/rapo/portfolios').json()
        assert data['recorder'] == 'OFF'
        assert len(data['portfolios']) == 3
        assert all(row['status'].startswith('BLOCKED_') and row['activation'] is None
                   for row in data['portfolios'])
        for path in ('/api/demo/health', '/api/v1/instruments', '/api/v2/strategy-terminal',
                     '/archive/api/v1/research/strategies'):
            assert client.get(path).status_code == 404
        assert client.post('/api/rapo/portfolios', json={}).status_code == 405


def test_independent_capital_proposals_survive_restart(study, monkeypatch, tmp_path):
    config = tmp_path / 'study.toml'
    config.write_text('''[study]
months = 6
[execution]
mode = "PAPER_ONLY"
recorder_enabled = false
[costs]
[capital_inr]
S1 = "25000.50"
S3 = "50000"
''')
    monkeypatch.setattr(rapo, 'CONFIG', config)
    monkeypatch.setenv('RAPO_INITIAL_CAPITAL_INR', '30000')
    portfolio_rows = rapo.snapshot(study)['portfolios']
    assert [row['configured_capital_inr'] for row in portfolio_rows] == [
        '25000.50', '30000.00', '50000.00',
    ]
    assert all(row['cash'] is None and row['trade_count'] == 0 for row in portfolio_rows)
    rapo.initialize(study)
    assert rapo.snapshot(study)['portfolios'] == portfolio_rows


def test_basket_settlement_rejects_partial_or_conflicting_execution(study):
    from dataclasses import replace
    from paper_trading.rapo_accounting import PaperInstruction, balances, settle, settle_basket

    at = datetime.now(timezone.utc)
    status = dict(authentication_verified=True, live_connection_verified=True, market_state='MARKET_OPEN')
    costs = CostPolicy(date.min, date.max, 10, 10, 'basket-test')

    def instruction(isin, price, stamp=at):
        identity = {'isin': isin, 'instrument_key': f'NSE_EQ|{isin}'}
        quote = SimpleNamespace(**identity, eligible=True, quote_id=isin, price_paise=price,
                                provider='Upstox', source_type='LIVE_OR_DELAYED_AUTHORIZED',
                                market_timestamp=stamp.isoformat(), provider_timestamp=stamp.isoformat(),
                                receive_timestamp=at.isoformat())
        return PaperInstruction(quote, identity, 'BUY', 1)

    first = instruction('A', 20_000)
    second = instruction('B', 20_000)

    def place(orders, when=at):
        return settle_basket(study, 'S1', 'first-rebalance', orders, status, when, costs, 10_000)

    with closing(sqlite3.connect(rapo.ledger(study, 'S1'))) as db, db:
        db.execute("""INSERT INTO events VALUES (1,'fund','fixture','FUND','{"capital_paise":60000}')""")
    with pytest.raises(ValueError, match='STALE_OR_FUTURE_QUOTE'):
        place([first, instruction('B', 20_000, at-timedelta(seconds=31))])
    with pytest.raises(ValueError, match='Insufficient cash'):
        place([first, instruction('B', 35_000)])
    with closing(sqlite3.connect(rapo.ledger(study, 'S1'))) as db:
        assert balances(db) == (60_000, {})
    receipt = place([first, second])
    assert receipt == place([second, first], at + timedelta(seconds=31))
    with pytest.raises(ValueError, match='Conflicting replay'):
        place([first])
    with pytest.raises(ValueError, match='Conflicting replay'):
        place([first, replace(second, quantity=2)])
    extra = instruction('C', 1_000)
    with pytest.raises(ValueError, match='Decision requires basket replay'):
        settle(study, 'S1', 'first-rebalance', extra.quote, extra.identity, status, at,
               'BUY', 1, costs, 10_000)
    with closing(sqlite3.connect(rapo.ledger(study, 'S1'))) as db:
        assert balances(db) == (19_918, {'A': 1, 'B': 1})
    with closing(sqlite3.connect(rapo.ledger(study, 'S2'))) as db:
        assert balances(db) == (None, {})


def test_exchange_closes_cache_survives_restart_and_preserves_stale_date(tmp_path, monkeypatch):
    import httpx
    from paper_trading import rapo_closes
    from paper_trading.rapo_schedule import ZONE

    instruments = {'INFY': {'isin': 'INE009A01021'}, 'MISMATCH': {'isin': 'INE000A01000'}}
    cache = tmp_path / 'closing.json'
    archive_day = '2026-12-04'
    monkeypatch.setattr(rapo_closes, 'zip_rows', lambda *args: {
        'session': archive_day,
        'rows': [
            {'symbol': 'INFY', 'isin': 'INE009A01021', 'close': 1451.05},
            {'symbol': 'MISMATCH', 'isin': 'INE000A01001', 'close': 100},
        ],
    })
    calls = []

    def fetch(url):
        calls.append(url)
        if '20261207' in url:
            raise httpx.ReadTimeout('not yet available')
        return b'test archive'

    service = rapo_closes.ExchangeCloses(cache, instruments, fetch=fetch)
    friday = datetime(2026, 12, 4, 20, tzinfo=ZONE)
    assert service.view(friday)['prices'] == {'INFY': 145105}
    saturday = datetime(2026, 12, 5, 11, tzinfo=ZONE)
    restarted = rapo_closes.ExchangeCloses(cache, instruments, fetch=fetch)
    assert restarted.view(saturday)['session'] == '2026-12-04'
    assert len(calls) == 1
    monday = datetime(2026, 12, 7, 20, tzinfo=ZONE)
    stale = restarted.view(monday)
    assert stale['session'] == '2026-12-04'
    assert stale['latest_completed_session'] == '2026-12-07'
    assert restarted.view(monday) == stale
    assert len(calls) == 2
    assert restarted.view(datetime(2026, 12, 4, 9, tzinfo=ZONE))['prices'] == {}


def test_saved_portfolio_closing_equity_requires_matching_close_and_fill_identity():
    from paper_trading.rapo_portfolio_close import saved_account_at_close

    schema = rapo.ROOT / 'paper_trading/migrations/001_initial.sql'
    with closing(sqlite3.connect(':memory:')) as db:
        db.row_factory = sqlite3.Row
        db.executescript(schema.read_text())
        created = '2026-12-03T12:00:00+05:30'
        db.execute('INSERT INTO account VALUES (1,1,100000,80000,0,10,?)', (created,))
        db.execute("INSERT INTO positions VALUES ('INFY',2,20000)")
        db.execute("""INSERT INTO quotes VALUES ('q','INFY','INE009A01021','EQ','LIVE_OR_DELAYED_AUTHORIZED',
                      'Upstox',?,?,10000,1,'AUTHORIZED_PRIVATE_LTPC')""", (created, created))
        db.execute("""INSERT INTO orders VALUES ('o',1,'once','f','INFY','BUY',2,'q','FILLED',
                      NULL,10000,10,0,?,?,'LIVE_OR_DELAYED_AUTHORIZED','modeled')""", (created, created))
        db.execute("INSERT INTO journal VALUES (1,1,'txn','o','CASH',-20000,?)", (created,))
        instruments = {'INFY': {'isin': 'INE009A01021'}}
        close = {'session': '2026-12-04', 'prices': {'INFY': 11000}}
        value = saved_account_at_close(db, close, instruments)
        assert value['valuation_session'] == '2026-12-04'
        assert value['fees_paise'] == 10
        assert value['account']['valuation_paise'] == 102000
        assert value['account']['unrealized_paise'] == 2000
        assert value['account']['positions'][0]['mark_status'] == 'NSE closing price'
        for incompatible in [
            ({'session': '2026-12-04', 'prices': {}}, instruments),
            (close, {'INFY': {'isin': 'UNMATCHED'}}),
            ({**close, 'session': '2026-12-02'}, instruments),
        ]:
            withheld = saved_account_at_close(db, *incompatible)
            assert withheld['account']['valuation_paise'] is None
            assert withheld['account']['available_paise'] == 80000
            assert withheld['account']['positions'][0]['mark_paise'] is None
        assert db.execute('SELECT COUNT(*) FROM orders').fetchone()[0] == 1


def test_study_history_reads_only_dated_standby_checkpoints(study):
    from paper_trading.rapo_schedule import standby_history, tick, ZONE

    tick(study, datetime(2026, 12, 4, 18, tzinfo=ZONE))
    (study / 'daily_reports' / '2026-12-05-standby.json').write_text('incomplete')
    entries = standby_history(study)['sessions']
    assert len(entries) == 1
    assert entries[0]['session'] == '2026-12-04'
    assert entries[0]['collector'] == 'OFF'
    assert [p['id'] for p in entries[0]['portfolios']] == ['RAPO-PAPER-S1', 'RAPO-PAPER-S2', 'RAPO-PAPER-S3']
    assert all(p['nav'] is None and p['trade_count'] == 0 for p in entries[0]['portfolios'])
    import json
    path = study / 'daily_reports/2026-12-04-standby.json'
    original = json.loads(path.read_bytes())
    for row in original['study']['portfolios']:
        del row['trade_count']
    path.write_text(json.dumps(original))
    assert all(p['trade_count'] is None for p in standby_history(study)['sessions'][0]['portfolios'])
