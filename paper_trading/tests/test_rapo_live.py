"""Read-only Upstox V3 live-feed, candle, and saved-account valuation tests."""
import asyncio
from datetime import datetime, timedelta, timezone
import json

import pytest

from paper_trading.rapo_live import (
    AUTH_URL, CandleBook, LiveFeedManager, derive_valuation, fetch_intraday_seed,
    parse_seed_candles, trusted_socket,
)
from paper_trading.rapo_upstox import market_snapshot
from paper_trading.upstox_v3.MarketDataFeed_pb2 import FeedResponse


IST = timezone(timedelta(hours=5, minutes=30))
NOW = datetime(2026, 12, 14, 5, 0, tzinfo=timezone.utc)
INSTRUMENTS = {
    'RELIANCE': {'symbol': 'RELIANCE', 'isin': 'INE002A01018', 'series': 'EQ'},
    'APOLLOHOSP': {'symbol': 'APOLLOHOSP', 'isin': 'INE437A01024', 'series': 'EQ'},
    'INFY': {'symbol': 'INFY', 'isin': 'INE009A01021', 'series': 'EQ'},
}


def ms(value):
    return int(value.timestamp() * 1000)


def frame(now=NOW, *, symbol='RELIANCE', price=100.25, volume=120, ltt=None, status=2):
    message = FeedResponse(currentTs=ms(now), type=1)
    message.marketInfo.segmentStatus['NSE_EQ'] = status
    key = 'NSE_EQ|' + INSTRUMENTS[symbol]['isin']
    full = message.feeds[key].fullFeed.marketFF
    full.ltpc.ltp = price
    full.ltpc.cp = 99.0
    full.ltpc.ltt = ltt or ms(now)
    full.ltpc.ltq = 5
    full.vtt = volume
    return message.SerializeToString()


def test_current_official_proto_decodes_full_equity_feed_and_index():
    manager = LiveFeedManager(INSTRUMENTS, 'private-test-token', enabled=True, clock=lambda: NOW)
    assert manager.process(frame()) == 1
    quote = manager.quotes['RELIANCE']
    assert quote['price_paise'] == 10025
    assert quote['instrument_key'] == 'NSE_EQ|INE002A01018'
    assert quote['freshness'] == 'LIVE'
    assert manager.market_state == 'OPEN'

    index = FeedResponse(currentTs=ms(NOW), type=1)
    index.marketInfo.segmentStatus['NSE_INDEX'] = 2
    feed = index.feeds['NSE_INDEX|Nifty 50'].fullFeed.indexFF
    feed.ltpc.ltp = 25100.5
    feed.ltpc.cp = 25000.0
    feed.ltpc.ltt = ms(NOW)
    assert manager.process(index.SerializeToString()) == 1
    assert manager.quotes['NIFTY 50']['price_paise'] == 2510050


def test_market_snapshot_batches_more_than_twenty_and_quotes_apollo_holding():
    instruments = {'APOLLOHOSP': INSTRUMENTS['APOLLOHOSP']}
    instruments.update({f'EQ{number:02}': dict(symbol=f'EQ{number:02}',
                                                isin=f'INE000000{number:03}', series='EQ')
                        for number in range(20)})
    calls = []

    class Response:
        status_code = 200

        def __init__(self, data):
            self.data = data

        def json(self):
            return {'status': 'success', 'data': self.data}

    class Client:
        def get(self, path, params=None):
            calls.append((path, params))
            if path == '/v2/market/status/NSE':
                return Response(dict(exchange='NSE', status='NORMAL_OPEN', last_updated=ms(NOW)))
            keys = params['instrument_key'].split(',')
            data = {}
            for key in keys:
                if key == 'NSE_INDEX|Nifty 50':
                    response_key, symbol = 'NSE_INDEX:Nifty 50', 'NIFTY 50'
                else:
                    symbol = next(name for name, row in instruments.items() if 'NSE_EQ|' + row['isin'] == key)
                    response_key = 'NSE_EQ:' + symbol
                data[response_key] = dict(instrument_token=key, symbol=symbol, last_price='100.25',
                    last_trade_time=ms(NOW), timestamp=ms(NOW), prev_close_price='99.00')
            return Response(data)

    result = market_snapshot('private-test-token', instruments, ['APOLLOHOSP', *instruments.keys()],
                             clock=lambda: NOW, client=Client())
    quote_calls = [params for path, params in calls if path == '/v3/market-quote/quotes']
    assert len(quote_calls) == 2
    assert all(len(params['instrument_key'].split(',')) <= 20 for params in quote_calls)
    assert result['quotes']['APOLLOHOSP']['instrument_key'] == 'NSE_EQ|INE437A01024'
    assert result['quotes']['APOLLOHOSP']['price_paise'] == 10025
    assert result['status'] == 'CONNECTED'


def test_market_snapshot_requires_fresh_provider_status_before_calling_market_closed():
    class Response:
        status_code = 200

        def __init__(self, data):
            self.data = data

        def json(self):
            return {'status': 'success', 'data': self.data}

    class Client:
        def __init__(self, updated):
            self.updated = updated

        def get(self, path, params=None):
            if path == '/v2/market/status/NSE':
                return Response(dict(exchange='NSE', status='NORMAL_CLOSE', last_updated=self.updated))
            return Response({})

    closed = market_snapshot('private-test-token', {}, [], clock=lambda: NOW,
                             client=Client(ms(NOW)))
    stale_status = market_snapshot('private-test-token', {}, [], clock=lambda: NOW,
                                   client=Client(ms(NOW - timedelta(days=1))))
    assert closed['market_state'] == 'CLOSED'
    assert stale_status['market_state'] == 'UNKNOWN'


def test_seed_candles_sort_timezone_and_aggregate_session_aligned_bars():
    rows = [
        ['2026-12-14T09:20:00+05:30', 104, 106, 103, 105, 40, 0],
        ['2026-12-14T09:16:00+05:30', 101, 104, 100, 103, 20, 0],
        ['2026-12-14T09:15:00+05:30', 100, 102, 99, 101, 10, 0],
    ]
    bars = parse_seed_candles(rows)
    assert [row['timestamp'] for row in bars] == [
        '2026-12-14T09:15:00+05:30', '2026-12-14T09:16:00+05:30',
        '2026-12-14T09:20:00+05:30',
    ]
    book = CandleBook()
    book.seed('RELIANCE', rows)
    five = book.snapshot('RELIANCE', 5)
    assert [(row['timestamp'], row['open'], row['high'], row['low'], row['close'], row['volume'])
            for row in five] == [
                ('2026-12-14T09:15:00+05:30', 100, 104, 99, 103, 30),
                ('2026-12-14T09:20:00+05:30', 104, 106, 103, 105, 40),
            ]
    assert book.snapshot('RELIANCE', 15)[0]['timestamp'] == '2026-12-14T09:15:00+05:30'
    assert book.snapshot('RELIANCE', 30)[0]['timestamp'] == '2026-12-14T09:15:00+05:30'


def test_trade_events_update_latest_candle_without_double_count_or_rollback():
    book = CandleBook()
    book.seed('RELIANCE', [['2026-12-14T09:16:00+05:30', 100, 102, 99, 101, 150, 0]])
    first = datetime(2026, 12, 14, 9, 16, 20, tzinfo=IST)
    assert book.add_trade('RELIANCE', ms(first), 103, 170)
    assert not book.add_trade('RELIANCE', ms(first), 103, 170)
    second = first + timedelta(minutes=1)
    assert book.add_trade('RELIANCE', ms(second), 104, 200)
    assert not book.add_trade('RELIANCE', ms(first), 99, 201)
    third = second + timedelta(minutes=1)
    assert book.add_trade('RELIANCE', ms(third), 105, 230)
    bars = book.snapshot('RELIANCE', 1)
    assert bars[0]['volume'] == 170
    assert bars[1]['volume'] == 30
    assert bars[2]['volume'] == 30
    assert bars[1]['open'] == bars[1]['close'] == 104
    assert bars[0]['close'] == 103


def test_feed_updates_holdings_and_closure_without_fake_candles():
    manager = LiveFeedManager(INSTRUMENTS, 'private-test-token', enabled=True, clock=lambda: NOW)
    client_queue = manager.register('browser')
    manager._client_requests['browser'] = dict(symbols={'RELIANCE', 'APOLLOHOSP', 'NIFTY 50'},
                                               chart_symbol='RELIANCE', interval=1)
    assert manager.process(frame(symbol='APOLLOHOSP', price=150.5, volume=500)) == 1
    assert manager.quotes['APOLLOHOSP']['price_paise'] == 15050
    assert manager.candles.snapshot('APOLLOHOSP', 1)[0]['close'] == 150.5
    assert client_queue.get_nowait()['type'] == 'status'
    assert client_queue.get_nowait()['type'] == 'tick'
    closed = FeedResponse(currentTs=ms(NOW), type=2)
    closed.marketInfo.segmentStatus['NSE_EQ'] = 3
    assert manager.process(closed.SerializeToString()) == 0
    assert manager.market_state == 'CLOSED'
    assert manager.candles.snapshot('APOLLOHOSP', 1)[0]['close'] == 150.5
    assert client_queue.get_nowait()['type'] == 'status'
    transition = FeedResponse(currentTs=ms(NOW), type=2)
    transition.marketInfo.segmentStatus['NSE_EQ'] = 4
    assert manager.process(transition.SerializeToString()) == 0
    assert manager.market_state == 'TRANSITION'


def test_dynamic_subscription_and_all_saved_holdings_are_mapped_and_seeded():
    calls = []

    async def seed(token, key, **kwargs):
        calls.append((token, key))
        return [], 'UPSTOX_INTRADAY_V3'

    async def run():
        manager = LiveFeedManager(INSTRUMENTS, 'never-return-this-token', enabled=True,
                                  clock=lambda: NOW, seed_fetcher=seed)
        manager.register('browser')
        await manager.configure('browser', dict(type='subscribe', chart_symbol='RELIANCE', interval=5,
                                                symbols=['APOLLOHOSP', 'RELIANCE', 'NIFTY 50']))
        assert manager.subscriptions() == {'NIFTY 50', 'RELIANCE', 'APOLLOHOSP'}
        await manager.configure('browser', dict(type='subscribe', chart_symbol='INFY', interval=15,
                                                symbols=['APOLLOHOSP', 'INFY', 'NIFTY 50']))
        assert manager.subscriptions() == {'NIFTY 50', 'APOLLOHOSP', 'INFY'}
        with pytest.raises(ValueError):
            await manager.configure('browser', dict(type='subscribe', chart_symbol='UNKNOWN', interval=1,
                                                    symbols=[]))
        assert calls == [('never-return-this-token', 'NSE_EQ|INE002A01018'),
                         ('never-return-this-token', 'NSE_EQ|INE009A01021')]
        assert 'never-return-this-token' not in json.dumps(manager.public_status())
    asyncio.run(run())


def test_authenticated_seed_uses_intraday_then_real_history_after_close():
    calls = []

    class Response:
        status_code = 200

        def __init__(self, rows):
            self.rows = rows

        def json(self):
            return {'status': 'success', 'data': {'candles': self.rows}}

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url, headers):
            assert headers['Authorization'].startswith('Bearer ')
            calls.append(url)
            rows = [] if '/intraday/' in url else [['2026-12-11T09:15:00+05:30', 100, 102, 99, 101, 30, 0]]
            return Response(rows)

    rows, source = asyncio.run(fetch_intraday_seed('secret-token', 'NSE_EQ|INE002A01018',
                                                   now=datetime(2026, 12, 14, 8, 0, tzinfo=IST),
                                                   client_factory=lambda **kwargs: Client()))
    assert source == 'UPSTOX_HISTORICAL_V3'
    assert rows[0]['close'] == 101
    assert '%7C' in calls[0] and '/minutes/1/2026-12-14/2026-12-07' in calls[1]
    assert all('secret-token' not in url for url in calls)


def test_upstream_reconnect_reauthorizes_and_restores_binary_subscription():
    manager = LiveFeedManager(INSTRUMENTS, 'private-test-token', enabled=True, clock=lambda: NOW)
    manager._client_requests['browser'] = dict(symbols={'RELIANCE', 'NIFTY 50'},
                                               chart_symbol='RELIANCE', interval=1)
    stop = asyncio.Event()
    auth_calls = []
    urls = []
    subscriptions = []

    class Response:
        status_code = 200

        def __init__(self, url):
            self.url = url

        def raise_for_status(self):
            return None

        def json(self):
            return {'status': 'success', 'data': {'authorized_redirect_uri': self.url}}

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url, headers):
            assert url == AUTH_URL
            assert headers['Authorization'].startswith('Bearer ')
            auth_calls.append(url)
            authorized = f'wss://feed.upstox.com/market?code=single-use-{len(auth_calls)}'
            return Response(authorized)

    class Socket:
        def __init__(self, ordinal):
            self.ordinal = ordinal

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def send(self, payload):
            assert isinstance(payload, bytes)
            subscriptions.append(json.loads(payload))

        async def recv(self):
            if self.ordinal == 1:
                raise OSError('private-test-token and one-use-code must not leak')
            stop.set()
            status = FeedResponse(currentTs=ms(NOW), type=2)
            status.marketInfo.segmentStatus['NSE_EQ'] = 2
            return status.SerializeToString()

    def connector(url, **kwargs):
        urls.append(url)
        return Socket(len(urls))

    manager._stop = stop
    manager.client_factory = lambda **kwargs: Client()
    manager.connector = connector
    asyncio.run(manager.run())
    assert len(auth_calls) == 2
    assert len(set(urls)) == 2
    assert len(subscriptions) == 2
    assert all(row['method'] == 'sub' and row['data']['mode'] == 'full' for row in subscriptions)
    assert all(row['data']['instrumentKeys'] == ['NSE_EQ|INE002A01018', 'NSE_INDEX|Nifty 50']
               for row in subscriptions)
    assert manager.reconnects == 1
    assert manager.market_state == 'OPEN'
    assert 'private-test-token' not in json.dumps(manager.public_status())


def test_valuation_uses_saved_integer_paise_and_marks_every_position():
    account = dict(initialized=True, initial_paise=1_000_000, cash_paise=120_000,
                   reserved_paise=20_000, available_paise=100_000,
                   positions=[dict(symbol='APOLLOHOSP', quantity=50, cost_paise=700_000),
                              dict(symbol='INFY', quantity=2, cost_paise=30_000)])
    quotes = {
        'APOLLOHOSP': dict(price_paise=15_000, instrument_key='NSE_EQ|INE437A01024',
                           last_trade_at=NOW.isoformat()),
        'INFY': dict(price_paise=20_000, instrument_key='NSE_EQ|INE009A01021',
                     last_trade_at=NOW.isoformat()),
    }
    result = derive_valuation(account, quotes, 'OPEN', now=NOW)
    assert result['current_market_value_paise'] == 790_000
    assert result['valuation_paise'] == 910_000  # exact ledger cash + current market value
    assert result['unrealized_paise'] == 60_000
    assert result['total_pnl_paise'] == -90_000
    assert result['valuation_status'] == 'COMPLETE_LIVE'
    assert account['positions'][0].get('mark_paise') is None  # input saved account was not mutated


def test_missing_stale_future_and_closed_quotes_are_explicit():
    account = dict(initialized=True, initial_paise=1_000, cash_paise=300, available_paise=300,
                   positions=[dict(symbol='APOLLOHOSP', quantity=1, cost_paise=500),
                              dict(symbol='INFY', quantity=1, cost_paise=400)])
    valid = dict(price_paise=700, instrument_key='NSE_EQ|INE437A01024', last_trade_at=NOW.isoformat())
    incomplete = derive_valuation(account, {'APOLLOHOSP': valid}, 'OPEN', now=NOW)
    assert incomplete['valuation_paise'] is None
    assert incomplete['missing_marks'] == ['INFY']
    stale = {**valid, 'last_trade_at': (NOW - timedelta(seconds=181)).isoformat()}
    assert derive_valuation(account, {'APOLLOHOSP': stale, 'INFY': stale}, 'OPEN', now=NOW)['valuation_paise'] is None
    closed = {**valid, 'last_trade_at': (NOW - timedelta(days=3)).isoformat()}
    marked = derive_valuation({**account, 'positions': account['positions'][:1]},
                              {'APOLLOHOSP': closed}, 'CLOSED', now=NOW)
    assert marked['valuation_paise'] == 1_000
    assert marked['positions'][0]['mark_status'] == 'LAST_UPSTOX_TRADE'
    uncertain = derive_valuation({**account, 'positions': account['positions'][:1]},
                                 {'APOLLOHOSP': closed}, 'UNKNOWN', now=NOW)
    assert uncertain['valuation_paise'] is None
    future = {**valid, 'last_trade_at': (NOW + timedelta(minutes=5)).isoformat()}
    assert derive_valuation({**account, 'positions': account['positions'][:1]},
                            {'APOLLOHOSP': future}, 'OPEN', now=NOW)['valuation_paise'] is None


def test_uninitialized_account_never_receives_invented_cash_or_history():
    result = derive_valuation(dict(initialized=False, initial_paise=0, positions=[],
                                   valuation_paise=None), {}, 'OPEN', now=NOW)
    assert result['valuation_status'] == 'UNINITIALIZED'
    assert result['valuation_paise'] is None
    assert result['current_market_value_paise'] is None


@pytest.mark.parametrize('uri', [None, 'http://feed.upstox.com/x', 'wss://evil.invalid/x',
                                  'wss://upstox.com.evil/x', 'wss://user:pw@feed.upstox.com/x',
                                  'wss://feed.upstox.com:8443/x', 'wss://feed.upstox.com/x#frag'])
def test_feed_authorization_socket_url_is_restricted(uri):
    assert not trusted_socket(uri)


def test_feed_authorization_socket_url_allows_one_use_upstox_uri():
    assert trusted_socket('wss://feed.upstox.com/market-data?code=single-use')
