from datetime import datetime, timedelta

import httpx
import pytest

from paper_trading.rapo_quote import quote_reasons
from paper_trading.rapo_schedule import ZONE
from paper_trading.rapo_upstox import market_snapshot, preview_quote


@pytest.mark.parametrize(('lag', 'status', 'quote_symbol', 'expected'), [
    (1, 'NORMAL_OPEN', 'INFY', []),
    (31, 'NORMAL_OPEN', 'INFY', ['STALE_OR_FUTURE_QUOTE']),
    (1, 'NORMAL_CLOSE', 'INFY', ['MARKET_CLOSED_OR_SESSION_UNQUALIFIED']),
    (1, 'NORMAL_OPEN', 'OTHER', None),
])
def test_live_quote_gate(lag, status, quote_symbol, expected):
    now = datetime(2026, 12, 7, 10, tzinfo=ZONE)
    key = 'NSE_EQ|INE009A01021'
    paths = []

    def feed(request):
        assert request.method == 'GET'
        paths.append(request.url.path)
        if request.url.path == '/v2/market/status/NSE':
            data = dict(exchange='NSE', status=status, last_updated=int(now.timestamp() * 1000),
                        cas_eligible_status={'status': 'CTS_CLOSE'})
        else:
            assert request.url.params['instrument_key'] == key
            trade_time = now - timedelta(seconds=lag)
            data = {'NSE_EQ:INFY': dict(symbol=quote_symbol, instrument_token=key, last_price=52.049999237,
                                        timestamp=now.isoformat(),
                                        last_trade_time=str(int(trade_time.timestamp() * 1000)))}
        return httpx.Response(200, json={'status': 'success', 'data': data})

    with httpx.Client(base_url='https://api.upstox.com', transport=httpx.MockTransport(feed)) as client:
        if expected is None:
            with pytest.raises(ValueError, match='Unexpected quoted instrument'):
                preview_quote(client, 'INFY', 'INE009A01021', lambda: now)
        else:
            quote, identity, provider, received = preview_quote(client, 'INFY', 'INE009A01021', lambda: now)
            assert quote.price_paise == 5205
            assert quote_reasons(quote, identity, provider, received) == expected
    assert paths == ['/v2/market/status/NSE', '/v2/market-quote/quotes']


def test_preview_requires_private_mode(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from paper_trading.rapo import runtime
    from paper_trading.rapo_app import create_app

    monkeypatch.setenv('RAPO_RUNTIME_DIR', str(tmp_path / 'runtime'))
    monkeypatch.setenv('RAPO_UPSTOX_ACCESS_TOKEN', 'test-fixture')
    monkeypatch.setenv('RAPO_ARCHIVED_ACCOUNT_ENABLED', '1')
    with TestClient(create_app(storage=runtime())) as client:
        response = client.post('/api/rapo/live-paper-preview', headers={'X-RAPO-Preview': '1'},
                               json={'strategy': 'S1', 'symbol': 'INFY', 'side': 'BUY', 'quantity': 1})
        assert response.status_code == 404
        assert all(row['trade_count'] == 0 for row in client.get('/api/rapo/portfolios').json()['portfolios'])


def test_market_snapshot_reports_missing_token_without_using_archive():
    result = market_snapshot('', {}, clock=lambda: datetime(2026, 12, 7, 10, tzinfo=ZONE))
    assert result['status'] == 'AUTHENTICATION_REQUIRED'
    assert result['quotes'] == {}
    assert 'token' in result['message'].lower()


@pytest.mark.parametrize(('http_status', 'expected'), [
    (401, 'TOKEN_EXPIRED_OR_INVALID'), (403, 'ACCESS_DENIED'), (429, 'RATE_LIMITED'),
    (503, 'API_UNAVAILABLE'), (400, 'UPSTREAM_REQUEST_REJECTED'),
])
def test_market_snapshot_classifies_upstream_failures(http_status, expected):
    client = httpx.Client(base_url='https://api.upstox.com', transport=httpx.MockTransport(
        lambda request: httpx.Response(http_status, json={'status': 'error', 'errors': []})))
    result = market_snapshot('fixture-token', {}, clock=lambda: datetime(2026, 12, 7, 10, tzinfo=ZONE), client=client)
    assert result['status'] == expected
    assert result['quotes'] == {}
    assert 'fixture-token' not in str(result)
    client.close()


def test_market_snapshot_returns_verified_nifty_and_stock_quotes():
    now = datetime(2026, 12, 7, 10, tzinfo=ZONE)
    instruments = {'INFY': {'isin': 'INE009A01021'}}
    keys = {'NSE_INDEX|Nifty 50': 'NSE_INDEX:Nifty 50',
            'NSE_EQ|INE009A01021': 'NSE_EQ:INFY'}

    def feed(request):
        assert request.headers['Authorization'] == 'Bearer fixture-token'
        if request.url.path == '/v2/market/status/NSE':
            data = {'exchange': 'NSE', 'status': 'NORMAL_OPEN', 'last_updated': int(now.timestamp() * 1000)}
        else:
            assert request.url.path == '/v3/market-quote/quotes'
            data = {}
            for key, response_key in keys.items():
                symbol = response_key.split(':', 1)[1]
                data[response_key] = {'symbol': symbol, 'instrument_token': key, 'last_price': 250.5,
                                      'last_trade_time': str(int(now.timestamp() * 1000)),
                                      'timestamp': now.isoformat(),
                                      'prev_close_price': None if symbol == 'Nifty 50' else 249.5,
                                      'ohlc': {'close': 249.5}}
        return httpx.Response(200, json={'status': 'success', 'data': data})

    client = httpx.Client(base_url='https://api.upstox.com', transport=httpx.MockTransport(feed),
                          headers={'Authorization': 'Bearer fixture-token'})
    result = market_snapshot('fixture-token', instruments, ['INFY', 'NOT_A_STUDY_INSTRUMENT'],
                             clock=lambda: now, client=client)
    assert result['status'] == 'CONNECTED'
    assert result['market_state'] == 'OPEN'
    assert set(result['quotes']) == {'NIFTY 50', 'INFY'}
    assert result['quotes']['INFY']['price'] == 250.5
    assert result['quotes']['INFY']['freshness'] == 'LIVE'
    assert result['quotes']['INFY']['change_percent'] == pytest.approx(100 * (250.5 / 249.5 - 1))
    assert result['regime_status'] == 'HISTORICAL_ONLY'
    assert 'fixture-token' not in str(result)
    client.close()


def test_dashboard_market_endpoint_keeps_private_quotes_disabled_without_postgres_archive(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient

    from paper_trading.rapo import runtime
    from paper_trading.rapo_app import create_app

    monkeypatch.setenv('RAPO_RUNTIME_DIR', str(tmp_path / 'runtime'))
    monkeypatch.delenv('RAPO_UPSTOX_ACCESS_TOKEN', raising=False)
    with TestClient(create_app(storage=runtime())) as client:
        response = client.get('/api/rapo/market-snapshot?symbols=INFY')
    assert response.status_code == 200
    assert response.headers['cache-control'] == 'no-store, private'
    assert response.json()['status'] == 'PRIVATE_MARKET_DATA_DISABLED'
    assert response.json()['quotes'] == {}
