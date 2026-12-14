"""Private, read-only Upstox V3 market feed and intraday candle handling."""
import asyncio
from collections import deque
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
import json
import uuid
from urllib.parse import quote, urlsplit
from zoneinfo import ZoneInfo

import httpx
from websockets.asyncio.client import connect

from .upstox_v3.MarketDataFeed_pb2 import FeedResponse

ZONE = ZoneInfo('Asia/Kolkata')
AUTH_URL = 'https://api.upstox.com/v3/feed/market-data-feed/authorize'
INDEX_KEY = 'NSE_INDEX|Nifty 50'
TIMEFRAMES = {1, 5, 15, 30}
SESSION_OPEN = time(9, 15)
SESSION_CLOSE = time(15, 30)
MAX_SUBSCRIPTIONS = 500
MAX_FRAME = 2_000_000
MARKET_STATUS = {0: 'PRE_OPEN_START', 1: 'PRE_OPEN_END', 2: 'NORMAL_OPEN',
                 3: 'NORMAL_CLOSE', 4: 'CLOSING_START', 5: 'CLOSING_END'}


def trusted_socket(url):
    try:
        parsed = urlsplit(url)
        return (parsed.scheme == 'wss' and (parsed.hostname or '').endswith('.upstox.com')
                and not parsed.username and not parsed.password and parsed.port in (None, 443)
                and not parsed.fragment)
    except (TypeError, ValueError):
        return False


def price_paise(value):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError('Invalid market price') from None
    if not amount.is_finite() or amount <= 0 or amount >= Decimal('10000000'):
        raise ValueError('Invalid market price')
    return int((amount * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def candle_start(timestamp, minutes):
    local = timestamp.astimezone(ZONE)
    if local.tzinfo is None or not SESSION_OPEN <= local.time().replace(tzinfo=None) < SESSION_CLOSE:
        return None
    session_start = datetime.combine(local.date(), SESSION_OPEN, ZONE)
    elapsed = int((local - session_start).total_seconds() // 60)
    return session_start + timedelta(minutes=(elapsed // minutes) * minutes)


def parse_seed_candles(rows):
    """Validate official V3 candle tuples and return chronological one-minute bars."""
    parsed = {}
    for row in rows:
        if not isinstance(row, (list, tuple)) or len(row) < 6:
            continue
        try:
            stamp = datetime.fromisoformat(str(row[0]))
            if stamp.tzinfo is None:
                continue
            stamp = stamp.astimezone(ZONE)
            if candle_start(stamp, 1) is None:
                continue
            values = [float(row[index]) for index in range(1, 5)]
            volume = int(row[5])
            if (not all(Decimal(str(v)).is_finite() and v > 0 for v in values)
                    or values[2] > min(values[0], values[3])
                    or values[1] < max(values[0], values[3]) or volume < 0):
                continue
            start = stamp.replace(second=0, microsecond=0)
            parsed[start] = dict(timestamp=start.isoformat(), open=values[0], high=values[1],
                                 low=values[2], close=values[3], volume=volume,
                                 last_trade_ms=int(stamp.timestamp() * 1000))
        except (TypeError, ValueError, OverflowError):
            continue
    return [parsed[key] for key in sorted(parsed)]


class CandleBook:
    """Bounded actual V3 candles; daily cumulative volume is converted to deltas once."""

    def __init__(self, max_bars=2500):
        self.max_bars = max_bars
        self._bars = {}
        self._volume_total = {}
        self._last_event = {}

    def seed(self, symbol, rows):
        bars = parse_seed_candles(rows)
        self._bars[symbol] = deque(bars[-self.max_bars:], maxlen=self.max_bars)
        self._volume_total[symbol] = {}
        for row in bars:
            day = datetime.fromisoformat(row['timestamp']).date().isoformat()
            self._volume_total[symbol][day] = self._volume_total[symbol].get(day, 0) + row['volume']
        self._last_event.pop(symbol, None)
        return self.snapshot(symbol, 1)

    def add_trade(self, symbol, timestamp_ms, price, cumulative_volume=None):
        """Apply an actual trade observation; exact duplicate and older ticks are ignored."""
        try:
            timestamp = datetime.fromtimestamp(int(timestamp_ms) / 1000, timezone.utc).astimezone(ZONE)
            value = float(price)
            volume = None if cumulative_volume is None else int(cumulative_volume)
        except (TypeError, ValueError, OverflowError):
            return False
        if candle_start(timestamp, 1) is None or not Decimal(str(value)).is_finite() or value <= 0:
            return False
        if volume is not None and volume < 0:
            return False
        last = self._last_event.get(symbol)
        signature = (int(timestamp_ms), value, volume)
        if last and (signature == last or int(timestamp_ms) < last[0]):
            return False
        start = timestamp.replace(second=0, microsecond=0)
        bars = self._bars.setdefault(symbol, deque(maxlen=self.max_bars))
        key = start.isoformat()
        day = start.date().isoformat()
        existing = next((bar for bar in reversed(bars) if bar['timestamp'] == key), None)
        if bars and existing is None and start < datetime.fromisoformat(bars[-1]['timestamp']):
            return False
        if existing is not None and int(timestamp_ms) < existing['last_trade_ms']:
            return False
        self._last_event[symbol] = signature
        delta_volume = 0
        if volume is not None:
            totals = self._volume_total.setdefault(symbol, {})
            old_total = totals.get(day)
            if old_total is not None and volume >= old_total:
                delta_volume = volume - old_total
            totals[day] = volume
        if existing is None:
            bars.append(dict(timestamp=key, open=value, high=value, low=value, close=value,
                             volume=delta_volume if volume is not None else None,
                             last_trade_ms=int(timestamp_ms)))
        else:
            existing['high'] = max(existing['high'], value)
            existing['low'] = min(existing['low'], value)
            existing['close'] = value
            existing['last_trade_ms'] = int(timestamp_ms)
            if volume is not None:
                existing['volume'] = (existing['volume'] or 0) + delta_volume
        return True

    def snapshot(self, symbol, minutes=1):
        if minutes not in TIMEFRAMES:
            raise ValueError('Unsupported intraday interval')
        source = list(self._bars.get(symbol, ()))
        if minutes == 1:
            return [{key: row[key] for key in ('timestamp', 'open', 'high', 'low', 'close', 'volume')}
                    for row in source]
        grouped = {}
        for row in source:
            stamp = datetime.fromisoformat(row['timestamp']).astimezone(ZONE)
            start = candle_start(stamp, minutes)
            if start is None:
                continue
            key = start.isoformat()
            current = grouped.get(key)
            if current is None:
                grouped[key] = dict(timestamp=key, open=row['open'], high=row['high'], low=row['low'],
                                    close=row['close'], volume=row['volume'])
            else:
                current['high'] = max(current['high'], row['high'])
                current['low'] = min(current['low'], row['low'])
                current['close'] = row['close']
                current['volume'] = (None if current['volume'] is None or row['volume'] is None
                                     else current['volume'] + row['volume'])
        return [grouped[key] for key in sorted(grouped)]


async def fetch_intraday_seed(token, instrument_key, *, now=None, client_factory=httpx.AsyncClient):
    """Fetch current-day V3 intraday candles, then actual recent history after close/restart."""
    if not token:
        return [], 'AUTHENTICATION_REQUIRED'
    now = (now or datetime.now(timezone.utc)).astimezone(ZONE)
    encoded = quote(instrument_key, safe='')
    headers = {'Authorization': 'Bearer ' + token, 'Accept': 'application/json'}
    async with client_factory(timeout=10, trust_env=False, follow_redirects=False) as client:
        url = f'https://api.upstox.com/v3/historical-candle/intraday/{encoded}/minutes/1'
        response = await client.get(url, headers=headers)
        if response.status_code in (401, 403):
            return [], 'AUTHENTICATION_REJECTED' if response.status_code == 401 else 'ACCESS_DENIED'
        if response.status_code == 429:
            return [], 'RATE_LIMITED'
        if response.status_code >= 500:
            return [], 'API_UNAVAILABLE'
        rows = _candle_rows(response)
        if rows:
            return parse_seed_candles(rows), 'UPSTOX_INTRADAY_V3'
        to_date = now.date()
        from_date = to_date - timedelta(days=7)
        history_url = (f'https://api.upstox.com/v3/historical-candle/{encoded}/minutes/1/'
                       f'{to_date.isoformat()}/{from_date.isoformat()}')
        history = await client.get(history_url, headers=headers)
        if history.status_code in (401, 403):
            return [], 'AUTHENTICATION_REJECTED' if history.status_code == 401 else 'ACCESS_DENIED'
        if history.status_code == 429:
            return [], 'RATE_LIMITED'
        if history.status_code >= 500:
            return [], 'API_UNAVAILABLE'
        return parse_seed_candles(_candle_rows(history)), 'UPSTOX_HISTORICAL_V3'


def _candle_rows(response):
    if response.status_code >= 400:
        return []
    try:
        body = response.json()
        if body.get('status') != 'success' or not isinstance(body.get('data'), dict):
            return []
        return body['data'].get('candles', [])
    except (ValueError, TypeError, AttributeError):
        return []


def derive_valuation(account, quotes, market_state, *, now=None, open_max_age=180):
    """Read-only integer-paise mark-to-market over persisted cash, positions, and cost basis."""
    if account is None:
        return None
    result = {**account, 'positions': [dict(row) for row in account.get('positions', [])]}
    result.update(valuation_status='UNINITIALIZED' if not account.get('initialized') else 'INCOMPLETE_MARKS',
                  valuation_as_of=None, current_market_value_paise=None, missing_marks=[])
    if not account.get('initialized'):
        result.update(valuation_paise=None, unrealized_paise=None, total_pnl_paise=None)
        return result
    now = now or datetime.now(timezone.utc)
    is_open = market_state == 'OPEN'
    is_closed = market_state == 'CLOSED'
    missing = []
    market_value = 0
    unrealized = 0
    mark_times = []
    for position in result['positions']:
        symbol = position.get('symbol')
        quote_row = quotes.get(symbol)
        marked = None
        stamp = None
        if isinstance(quote_row, dict):
            key = quote_row.get('instrument_key', '')
            raw_price = quote_row.get('price_paise')
            if raw_price is None and quote_row.get('price') is not None:
                try:
                    raw_price = price_paise(quote_row['price'])
                except ValueError:
                    raw_price = None
            try:
                stamp = datetime.fromisoformat(quote_row['last_trade_at'].replace('Z', '+00:00'))
                if stamp.tzinfo is None:
                    stamp = stamp.replace(tzinfo=timezone.utc)
                age = (now - stamp.astimezone(timezone.utc)).total_seconds()
                identity_ok = key.startswith('NSE_EQ|') and len(key) > 7
                fresh = age >= 0 and (True if is_closed else age <= open_max_age)
                if identity_ok and fresh and isinstance(raw_price, int) and raw_price > 0:
                    marked = raw_price
            except (KeyError, TypeError, ValueError, OverflowError):
                pass
        if marked is None:
            position.update(mark_paise=None, market_value_paise=None, unrealized_paise=None,
                            mark_status='MISSING_OR_STALE_QUOTE')
            missing.append(symbol)
            continue
        value = int(position['quantity']) * marked
        pnl = value - int(position['cost_paise'])
        position.update(mark_paise=marked, market_value_paise=value, unrealized_paise=pnl,
                        mark_status='LIVE_UPSTOX' if is_open else
                        'LAST_UPSTOX_TRADE' if is_closed else 'RECENT_UPSTOX_TRADE_SESSION_UNCONFIRMED')
        market_value += value
        unrealized += pnl
        mark_times.append(stamp.astimezone(timezone.utc))
    result['missing_marks'] = missing
    result['current_market_value_paise'] = None if missing else market_value
    result['valuation_paise'] = (int(account['cash_paise']) + market_value) if not missing else None
    result['unrealized_paise'] = unrealized if not missing else None
    result['total_pnl_paise'] = (result['valuation_paise'] - int(account['initial_paise'])
                                 if result['valuation_paise'] is not None else None)
    result['valuation_status'] = ('COMPLETE_LIVE' if is_open else 'COMPLETE_LAST_TRADE' if is_closed
                                  else 'COMPLETE_RECENT_UNCONFIRMED') if not missing else 'INCOMPLETE_MARKS'
    result['valuation_as_of'] = min(mark_times).isoformat() if mark_times and not missing else None
    return result


class LiveFeedManager:
    """One authenticated upstream feed per Render process; browsers receive private filtered frames."""

    def __init__(self, instruments, token, *, enabled=False, clock=None, client_factory=httpx.AsyncClient,
                 connector=connect, seed_fetcher=fetch_intraday_seed):
        self.instruments = dict(instruments)
        self.instruments['NIFTY 50'] = dict(symbol='NIFTY 50', isin=None, instrument_key=INDEX_KEY)
        self._symbol_by_key = {('NSE_EQ|' + row['isin']): symbol for symbol, row in self.instruments.items()
                               if symbol != 'NIFTY 50' and row.get('isin')}
        self.token = token or ''
        self.enabled = bool(enabled and self.token)
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.client_factory = client_factory
        self.connector = connector
        self.seed_fetcher = seed_fetcher
        self.candles = CandleBook()
        self.quotes = {}
        self.market_state = 'UNKNOWN'
        self.exchange_status = None
        self.status = 'DISABLED' if not self.enabled else 'DISCONNECTED'
        self.reconnects = 0
        self.last_message_at = None
        self._last_events = {}
        self._client_requests = {}
        self._queues = {}
        self._socket = None
        self._task = None
        self._stop = asyncio.Event()
        self._lock = asyncio.Lock()
        self._seeded = {}
        self._seed_sources = {}

    async def start(self):
        if self.enabled and (self._task is None or self._task.done()):
            self._stop.clear()
            self._task = asyncio.create_task(self.run(), name='rapo-upstox-live-feed')

    async def stop(self):
        self._stop.set()
        task, self._task = self._task, None
        if task:
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        self.status = 'DISCONNECTED' if self.enabled else 'DISABLED'

    def register(self, client_id):
        queue = asyncio.Queue(maxsize=64)
        self._queues[client_id] = queue
        return queue

    async def unregister(self, client_id):
        self._queues.pop(client_id, None)
        self._client_requests.pop(client_id, None)
        await self._announce_status()

    async def configure(self, client_id, request):
        symbol = request.get('chart_symbol')
        if not isinstance(symbol, str) or symbol not in self.instruments:
            raise ValueError('Unknown chart instrument')
        interval = request.get('interval', 1)
        if isinstance(interval, bool) or interval not in TIMEFRAMES:
            raise ValueError('Unsupported intraday interval')
        raw = request.get('symbols', [])
        if not isinstance(raw, list) or any(not isinstance(row, str) for row in raw):
            raise ValueError('Invalid subscriptions')
        symbols = set(raw) | {symbol, 'NIFTY 50'}
        if len(symbols) > MAX_SUBSCRIPTIONS or symbols - self.instruments.keys():
            raise ValueError('Unknown or excessive subscriptions')
        await self._ensure_seed(symbol)
        self._client_requests[client_id] = dict(symbols=symbols, chart_symbol=symbol, interval=interval)
        self._enqueue(client_id, self.snapshot(client_id))
        await self._announce_status()

    async def _ensure_seed(self, symbol):
        if symbol == 'NIFTY 50':
            key = INDEX_KEY
        else:
            key = 'NSE_EQ|' + self.instruments[symbol]['isin']
        today = self.clock().astimezone(ZONE).date().isoformat()
        if self._seeded.get(symbol) == today:
            return
        try:
            rows, source = await self.seed_fetcher(self.token, key, now=self.clock(),
                                                   client_factory=self.client_factory)
            self.candles.seed(symbol, [[bar['timestamp'], bar['open'], bar['high'], bar['low'],
                                        bar['close'], bar['volume'] or 0] for bar in rows])
            self._seeded[symbol] = today
            self._seed_sources[symbol] = source
            for client_id, request in tuple(self._client_requests.items()):
                if request['chart_symbol'] == symbol:
                    self._enqueue(client_id, dict(type='seed', symbol=symbol, source=source,
                                                  candles=self.candles.snapshot(symbol, request['interval'])))
        except (httpx.HTTPError, OSError, ValueError, TypeError, KeyError):
            self._seed_sources[symbol] = 'UNAVAILABLE'
            self._enqueue_all(dict(type='seed', symbol=symbol, source='UNAVAILABLE', candles=[]))

    def snapshot(self, client_id):
        request = self._client_requests.get(client_id, {})
        symbols = request.get('symbols', {'NIFTY 50'})
        chart_symbol = request.get('chart_symbol')
        interval = request.get('interval', 1)
        return dict(type='snapshot', status=self.public_status(),
                    quotes={symbol: self.quotes[symbol] for symbol in symbols if symbol in self.quotes},
                    chart_symbol=chart_symbol, interval=interval,
                    seed_source=self._seed_sources.get(chart_symbol, ''),
                    candles=self.candles.snapshot(chart_symbol, interval) if chart_symbol else [])

    def public_status(self):
        age = None
        if self.last_message_at:
            age = max(0, int((self.clock() - self.last_message_at).total_seconds()))
        status = self.status
        if status == 'CONNECTED' and age is not None and age > 30:
            status = 'STALE'
        return dict(connection=status, exchange_status=self.exchange_status,
                    market_state=self.market_state, feed_age_seconds=age, reconnects=self.reconnects,
                    mode='live' if self.enabled else 'disabled', real_orders_enabled=False)

    def subscriptions(self):
        values = {'NIFTY 50'}
        for request in self._client_requests.values():
            values.update(request['symbols'])
        return values

    async def _announce_status(self):
        status = self.public_status()
        for client_id in tuple(self._queues):
            self._enqueue(client_id, dict(type='status', status=status))

    def _enqueue(self, client_id, item):
        queue = self._queues.get(client_id)
        if not queue:
            return
        if queue.full():
            try:
                queue.get_nowait()
            except asyncio.QueueEmpty:
                pass
        try:
            queue.put_nowait(item)
        except asyncio.QueueFull:
            pass

    def _enqueue_all(self, item):
        for client_id in tuple(self._queues):
            self._enqueue(client_id, item)

    async def _authorize(self, client):
        response = await client.get(AUTH_URL, headers={
            'Authorization': 'Bearer ' + self.token, 'Accept': 'application/json',
        })
        if response.status_code in (401, 403):
            self.status = 'TOKEN_EXPIRED' if response.status_code == 401 else 'ACCESS_DENIED'
            return None
        if response.status_code == 429:
            self.status = 'RATE_LIMITED'
            return None
        response.raise_for_status()
        body = response.json()
        uri = body.get('data', {}).get('authorized_redirect_uri')
        if body.get('status') != 'success' or not trusted_socket(uri):
            self.status = 'INVALID_PROVIDER_RESPONSE'
            return None
        return uri

    async def run(self):
        delay = 1
        while not self._stop.is_set():
            try:
                self.status = 'CONNECTING'
                await self._announce_status()
                async with self.client_factory(timeout=15, trust_env=False, follow_redirects=False) as client:
                    uri = await self._authorize(client)
                    if not uri:
                        if self.status in ('TOKEN_EXPIRED', 'ACCESS_DENIED'):
                            await self._announce_status()
                            return
                        raise RuntimeError('Upstox authorization unavailable')
                    async with self.connector(uri, open_timeout=15, close_timeout=5,
                                              ping_interval=20, ping_timeout=20,
                                              max_size=MAX_FRAME, max_queue=8) as socket:
                        self._socket = socket
                        self.status = 'CONNECTED'
                        self.last_message_at = None
                        self._last_events.clear()
                        subscribed = set()
                        delay = 1
                        await self._announce_status()
                        while not self._stop.is_set():
                            desired = self.subscriptions()
                            add = desired - subscribed
                            remove = subscribed - desired
                            if add:
                                await socket.send(json.dumps(dict(guid=str(uuid.uuid4()), method='sub',
                                    data=dict(mode='full', instrumentKeys=self._keys(add)))).encode())
                                subscribed |= add
                            if remove:
                                await socket.send(json.dumps(dict(guid=str(uuid.uuid4()), method='unsub',
                                    data=dict(instrumentKeys=self._keys(remove)))).encode())
                                subscribed -= remove
                            try:
                                payload = await asyncio.wait_for(socket.recv(), timeout=1)
                            except asyncio.TimeoutError:
                                await self._announce_status()
                                continue
                            if isinstance(payload, bytes):
                                self.process(payload)
                            else:
                                self.status = 'INVALID_PROVIDER_RESPONSE'
                                raise RuntimeError('unexpected Upstox text frame')
            except asyncio.CancelledError:
                raise
            except Exception:
                # Upstream exception text and one-use authorization URLs are intentionally discarded.
                self._socket = None
                self.status = 'DISCONNECTED'
                self.market_state = 'UNKNOWN'
                self.exchange_status = None
                self.reconnects += 1
                await self._announce_status()
                try:
                    await asyncio.wait_for(self._stop.wait(), timeout=delay)
                except asyncio.TimeoutError:
                    pass
                delay = min(delay * 2, 30)
        self._socket = None

    def _keys(self, symbols):
        return sorted(INDEX_KEY if symbol == 'NIFTY 50'
                      else 'NSE_EQ|' + self.instruments[symbol]['isin'] for symbol in symbols)

    def process(self, payload):
        if not isinstance(payload, bytes) or len(payload) > MAX_FRAME:
            return 0
        frame = FeedResponse()
        try:
            frame.ParseFromString(payload)
        except Exception:
            return 0
        now = self.clock()
        now_ms = int(now.timestamp() * 1000)
        if frame.currentTs <= 0 or frame.currentTs > now_ms + 2000:
            return 0
        old_market_state, old_exchange_status = self.market_state, self.exchange_status
        has_market_status = False
        if 'NSE_EQ' in frame.marketInfo.segmentStatus:
            self.exchange_status = MARKET_STATUS.get(frame.marketInfo.segmentStatus['NSE_EQ'], 'UNKNOWN')
            has_market_status = True
            if self.exchange_status == 'NORMAL_OPEN':
                self.market_state = 'OPEN'
            elif self.exchange_status in ('NORMAL_CLOSE', 'CLOSING_END'):
                self.market_state = 'CLOSED'
            else:
                self.market_state = 'TRANSITION'
        elif 'NSE_INDEX' in frame.marketInfo.segmentStatus:
            self.exchange_status = MARKET_STATUS.get(frame.marketInfo.segmentStatus['NSE_INDEX'], 'UNKNOWN')
            has_market_status = True
            if self.exchange_status == 'NORMAL_OPEN':
                self.market_state = 'OPEN'
            elif self.exchange_status in ('NORMAL_CLOSE', 'CLOSING_END'):
                self.market_state = 'CLOSED'
            else:
                self.market_state = 'TRANSITION'
        if not has_market_status and self.market_state == 'UNKNOWN':
            self.exchange_status = None
        self.last_message_at = now
        if (self.market_state, self.exchange_status) != (old_market_state, old_exchange_status):
            self._enqueue_all(dict(type='status', status=self.public_status()))
        accepted = 0
        for key, feed in frame.feeds.items():
            symbol = 'NIFTY 50' if key == INDEX_KEY else self._symbol_by_key.get(key)
            if not symbol:
                continue
            try:
                if feed.WhichOneof('FeedUnion') == 'ltpc':
                    ltpc = feed.ltpc
                    cumulative_volume = None
                    prev_close = ltpc.cp
                elif feed.WhichOneof('FeedUnion') == 'fullFeed':
                    full = feed.fullFeed
                    kind = full.WhichOneof('FullFeedUnion')
                    if kind == 'marketFF':
                        ltpc = full.marketFF.ltpc
                        cumulative_volume = int(full.marketFF.vtt)
                    elif kind == 'indexFF':
                        ltpc = full.indexFF.ltpc
                        cumulative_volume = None
                    else:
                        continue
                    prev_close = ltpc.cp
                elif feed.WhichOneof('FeedUnion') == 'firstLevelWithGreeks':
                    ltpc = feed.firstLevelWithGreeks.ltpc
                    cumulative_volume = int(feed.firstLevelWithGreeks.vtt) if symbol != 'NIFTY 50' else None
                    prev_close = ltpc.cp
                else:
                    continue
                traded_ms = int(ltpc.ltt)
                if traded_ms <= 0 or traded_ms > min(frame.currentTs, now_ms) + 2000:
                    continue
                price = price_paise(ltpc.ltp)
                signature = (traded_ms, price, cumulative_volume)
                previous_event = self._last_events.get(symbol)
                if previous_event and (signature == previous_event or traded_ms < previous_event[0]):
                    continue
                self._last_events[symbol] = signature
                traded_at = datetime.fromtimestamp(traded_ms / 1000, timezone.utc)
                provider_at = datetime.fromtimestamp(frame.currentTs / 1000, timezone.utc)
                age = max(0, int((now - traded_at).total_seconds()))
                close_paise = price_paise(prev_close) if prev_close > 0 else None
                quote_row = dict(symbol=symbol, instrument_key=key, price_paise=price,
                                 price=float(Decimal(price) / 100),
                                 last_trade_at=traded_at.isoformat(), provider_timestamp=provider_at.isoformat(),
                                 age_seconds=age, freshness='LIVE' if self.market_state == 'OPEN' and age <= 180
                                 else 'LAST_TRADE', change_percent=(float(Decimal(price - close_paise) / close_paise * 100)
                                                                    if close_paise else None),
                                 exchange_status=self.exchange_status, market_state=self.market_state,
                                 source='UPSTOX_V3_WEBSOCKET')
                self.quotes[symbol] = quote_row
                if symbol != 'NIFTY 50':
                    self.candles.add_trade(symbol, traded_ms, float(Decimal(price) / 100), cumulative_volume)
                accepted += 1
                for client_id, request in tuple(self._client_requests.items()):
                    if symbol in request['symbols']:
                        payload = dict(type='tick', quote=quote_row)
                        if symbol == request['chart_symbol']:
                            payload['candles'] = self.candles.snapshot(symbol, request['interval'])
                        self._enqueue(client_id, payload)
            except (ValueError, InvalidOperation, OverflowError, TypeError):
                continue
        return accepted
