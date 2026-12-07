"""Integration coverage against a dedicated, disposable PostgreSQL database."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
import os
from types import SimpleNamespace

import pytest

from paper_trading.rapo import ROOT, initialize, open_ledger, snapshot
from paper_trading.rapo_accounting import PaperInstruction, balances, settle, settle_basket
from paper_trading.rapo_app import catalog, create_app
from paper_trading.rapo_closes import ExchangeCloses, closing_prices
from paper_trading.rapo_db import Postgres, production_store
from paper_trading.rapo_fill import CostPolicy
from paper_trading.rapo_schedule import ZONE, standby_history, tick


@pytest.fixture
def postgres():
    url = os.environ.get('RAPO_TEST_DATABASE_URL')
    if not url:
        pytest.skip('Set RAPO_TEST_DATABASE_URL for an empty, disposable PostgreSQL database')
    pytest.importorskip('psycopg')
    return Postgres(url, os.environ.get('RAPO_TEST_DATABASE_CA_PEM'))


def test_render_requires_database_and_ca(monkeypatch):
    monkeypatch.setenv('RAPO_REQUIRE_POSTGRES', '1')
    monkeypatch.delenv('RAPO_DATABASE_URL', raising=False)
    monkeypatch.delenv('RAPO_DATABASE_CA_PEM', raising=False)
    with pytest.raises(RuntimeError, match='RAPO_DATABASE_CA_PEM'):
        production_store()


def test_real_exchange_report_matches_identity_and_session():
    raw = (ROOT / 'BhavCopy_NSE_CM_0_0_0_20261023_F_0000.csv.zip').read_bytes()
    instruments = catalog()
    prices = closing_prices(raw, '2026-10-23', instruments)
    assert prices['INFY']['isin'] == instruments['INFY']['isin']
    assert prices['INFY']['bar']['volume'] > 0
    with pytest.raises(ValueError, match='session mismatch'):
        closing_prices(raw, '2026-10-22', instruments)


def test_postgres_startup_durability_and_accounting(postgres, monkeypatch):
    from psycopg import IntegrityError
    from fastapi.testclient import TestClient

    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(initialize, [postgres, postgres]))
    with postgres.connect() as db:
        if postgres.ca:
            assert db.execute('SELECT ssl FROM pg_stat_ssl WHERE pid=pg_backend_pid()').fetchone() == (True,)
        assert db.execute('SELECT count(*) FROM rapo_s1.migrations').fetchone() == (1,)
    portfolios = snapshot(postgres)['portfolios']
    assert all(p['cash'] is None and p['initial_capital_inr'] is None and p['activation'] is None
               and p['configured_capital_inr'] and p['trade_count'] == 0 for p in portfolios)
    after_close = datetime(2026, 10, 23, 18, tzinfo=ZONE)
    first = tick(postgres, after_close)
    tick(postgres, after_close.replace(hour=19))
    assert standby_history(postgres)['sessions'][0]['observed_at'] == first['at']

    raw = (ROOT / 'BhavCopy_NSE_CM_0_0_0_20261023_F_0000.csv.zip').read_bytes()
    retrieved = ExchangeCloses(postgres, catalog(), fetch=lambda _: raw).view(after_close)
    assert retrieved['session'] == '2026-10-23'
    assert ExchangeCloses(postgres, catalog()).view(after_close, refresh=False) == retrieved
    monkeypatch.setenv('RAPO_PUBLISH_NSE_CLOSES', '1')
    with TestClient(create_app(storage=postgres)) as client:
        assert client.get('/healthz').is_success
        assert client.get('/api/rapo/portfolios').json()['portfolios'] == portfolios
        assert client.get('/api/rapo/study-history').json()['sessions'][0]['session'] == '2026-10-23'
        assert client.get('/api/rapo/history/INFY').json()['records'][0]['date'] == '2026-10-23'

    monkeypatch.delenv('RAPO_PUBLISH_NSE_CLOSES')
    with TestClient(create_app(storage=postgres)) as client:
        assert client.get('/api/rapo/history/INFY').json()['records'] == []
        assert client.get('/api/rapo/exchange-closes').json()['prices'] == {}

    at = datetime.now(timezone.utc)
    quote = SimpleNamespace(eligible=True, isin='pg-fixture', instrument_key='key', provider='Upstox',
                            source_type='LIVE_OR_DELAYED_AUTHORIZED', quote_id='test', price_paise=10000,
                            **{field: at.isoformat() for field in
                               ('market_timestamp', 'provider_timestamp', 'receive_timestamp')})
    identity = {'isin': quote.isin, 'instrument_key': quote.instrument_key}
    provider = dict(authentication_verified=True, live_connection_verified=True, market_state='MARKET_OPEN')
    costs = CostPolicy(date.min, date.max, 5, 10, 'test')

    def buy(decision):
        return settle(postgres, 'S1', decision, quote, identity, provider, at, 'BUY', 1, costs, 1000)

    with pytest.raises(ValueError, match='Unfunded'):
        buy('first')

    # Test fixture funding is created only inside the disposable database.
    with open_ledger(postgres, 'S1', write=True) as db:
        db.execute("""INSERT INTO events(event_id,utc,kind,body) VALUES
                   ('pg-test-fund','test','FUND','{"capital_paise":32000}')""")
    with ThreadPoolExecutor(max_workers=2) as pool:
        receipts = list(pool.map(buy, ['first', 'first']))
    assert receipts[0] == receipts[1]

    sale = PaperInstruction(quote, identity, 'SELL', 1)
    basket = settle_basket(postgres, 'S1', 'second', [sale], provider, at, costs, 1000)
    assert settle_basket(postgres, 'S1', 'second', [sale], provider, at, costs, 1000) == basket
    with open_ledger(postgres, 'S1') as db:
        assert balances(db) == (31969, {'pg-fixture': 0})
        assert db.execute('SELECT count(*) FROM events').fetchone() == (3,)
    for operation in ('UPDATE events SET body=body', 'DELETE FROM events', 'TRUNCATE events'):
        with pytest.raises(IntegrityError, match='append only'):
            with open_ledger(postgres, 'S1', write=True) as db:
                db.execute(operation)
    for strategy in ('S2', 'S3'):
        with open_ledger(postgres, strategy) as db:
            assert db.execute('SELECT id FROM identity').fetchall() == [(strategy,)]
            assert balances(db) == (None, {})
    with pytest.raises(ValueError, match='Unexpected events'):
        snapshot(postgres)
