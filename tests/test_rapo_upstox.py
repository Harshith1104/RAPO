from datetime import datetime, timedelta

import httpx
import pytest

from paper_trading.rapo_quote import quote_reasons
from paper_trading.rapo_schedule import ZONE
from paper_trading.rapo_upstox import preview_quote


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
