"""Private Upstox quote snapshots for read-only RAPO paper previews."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from types import SimpleNamespace

import httpx

from .rapo_quote import instant, quote_reasons
from .rapo_schedule import ZONE, session_phase

INDEX_KEY = 'NSE_INDEX|Nifty 50'


class UpstoxUnavailable(ValueError):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def milliseconds(value):
    if isinstance(value, bool):
        raise ValueError('Invalid timestamp')
    return datetime.fromtimestamp(int(value) / 1000, timezone.utc)


def provider_time(value):
    return milliseconds(value) if str(value).isdecimal() else instant(value)


def preview_quote(client, symbol, isin, clock=lambda: datetime.now(timezone.utc)):
    key = 'NSE_EQ|' + isin
    market = response_data(client.get('/v2/market/status/NSE'))
    quote_data = response_data(client.get('/v2/market-quote/quotes', params={'instrument_key': key}))
    received = clock()
    quote = quote_data['NSE_EQ:' + symbol]
    if quote['symbol'] != symbol or quote['instrument_token'] != key:
        raise ValueError('Unexpected quoted instrument')
    market_time = milliseconds(quote['last_trade_time'])
    quoted_at = provider_time(quote['timestamp'])
    price = Decimal(str(quote['last_price'])) * 100
    if not price.is_finite() or not 0 < price < 1_000_000_000:
        raise ValueError('Invalid quote price')
    paise = int(price.to_integral_value(rounding=ROUND_HALF_UP))
    if paise <= 0:
        raise ValueError('Invalid quote price')
    status_time = milliseconds(market['last_updated'])
    open_session = (
        market['exchange'] == 'NSE'
        and market['status'] == 'NORMAL_OPEN'
        and market.get('cas_eligible_status', {}).get('status') == 'CTS_CLOSE'
        and status_time <= received
        and status_time.astimezone(ZONE).date() == received.astimezone(ZONE).date()
        and session_phase(received) == 'SCHEDULED_SESSION'
    )
    provider = dict(authentication_verified=True, live_connection_verified=True,
                    market_state='MARKET_OPEN' if open_session else 'UNQUALIFIED_SESSION')
    identity = dict(isin=isin, instrument_key=key)
    observation = SimpleNamespace(
        **identity, eligible=True, provider='Upstox', source_type='LIVE_OR_DELAYED_AUTHORIZED',
        quote_id=f'{key}:{quote["last_trade_time"]}', price_paise=paise,
        market_timestamp=market_time.isoformat(), provider_timestamp=quoted_at.isoformat(),
        receive_timestamp=received.isoformat(),
    )
    return observation, identity, provider, received


def response_data(response):
    if response.status_code >= 400:
        status = response.status_code
        if status == 401:
            raise UpstoxUnavailable('TOKEN_EXPIRED_OR_INVALID', 'Upstox rejected the access token.')
        if status == 403:
            raise UpstoxUnavailable('ACCESS_DENIED', 'Upstox denied access to this market-data API.')
        if status == 429:
            raise UpstoxUnavailable('RATE_LIMITED', 'Upstox rate limit reached; retry later.')
        if status >= 500:
            raise UpstoxUnavailable('API_UNAVAILABLE', 'Upstox market-data service is unavailable.')
        raise UpstoxUnavailable('UPSTREAM_REQUEST_REJECTED', f'Upstox rejected the request (HTTP {status}).')
    body = response.json()
    if body.get('status') != 'success' or not isinstance(body.get('data'), dict):
        raise UpstoxUnavailable('INVALID_PROVIDER_RESPONSE', 'Upstox returned an unexpected response.')
    return body['data']


def market_snapshot(token, instruments, symbols=(), clock=lambda: datetime.now(timezone.utc), client=None):
    """Fetch a bounded, identity-checked Upstox snapshot for NIFTY and every requested equity."""
    if not token:
        return dict(status='AUTHENTICATION_REQUIRED', connection='DISCONNECTED',
                    message='Configure a current Upstox access token in the private backend environment.',
                    checked_at=clock().isoformat(), exchange_status=None, market_state='UNKNOWN', quotes={})
    requested = list(dict.fromkeys(symbol for symbol in symbols if symbol in instruments))
    omitted = requested[500:]
    requested = requested[:500]
    keys = [INDEX_KEY, *('NSE_EQ|' + instruments[symbol]['isin'] for symbol in requested)]
    owned_client = client is None
    if owned_client:
        client = httpx.Client(base_url='https://api.upstox.com', timeout=8, trust_env=False,
                              headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/json'})
    try:
        market = response_data(client.get('/v2/market/status/NSE'))
        data = {}
        # The quote endpoint has a bounded request size. Batch conservatively and
        # preserve the full portfolio symbol set across requests.
        for offset in range(0, len(keys), 20):
            part = keys[offset:offset + 20]
            data.update(response_data(client.get('/v3/market-quote/quotes',
                                                  params={'instrument_key': ','.join(part)})))
    except UpstoxUnavailable as exc:
        return dict(status=exc.status, connection='DISCONNECTED', message=str(exc),
                    checked_at=clock().isoformat(), exchange_status=None, market_state='UNKNOWN', quotes={})
    except (httpx.HTTPError, OSError):
        return dict(status='API_UNAVAILABLE', connection='DISCONNECTED',
                    message='Could not reach the Upstox market-data service.',
                    checked_at=clock().isoformat(), exchange_status=None, market_state='UNKNOWN', quotes={})
    except (ValueError, KeyError, TypeError, OverflowError, InvalidOperation):
        return dict(status='INVALID_PROVIDER_RESPONSE', connection='DISCONNECTED',
                    message='Upstox returned incomplete or invalid market data.',
                    checked_at=clock().isoformat(), exchange_status=None, market_state='UNKNOWN', quotes={})
    finally:
        if owned_client:
            client.close()

    now = clock()
    state = market.get('status')
    quotes = {}
    missing_quotes = []
    identities = [('NIFTY 50', INDEX_KEY, 'NSE_INDEX:Nifty 50')]
    identities.extend((symbol, 'NSE_EQ|' + instruments[symbol]['isin'], 'NSE_EQ:' + symbol)
                      for symbol in requested)
    try:
        status_time = milliseconds(market['last_updated'])
        status_fresh = (market.get('exchange') == 'NSE' and status_time <= now
                        and status_time.astimezone(ZONE).date() == now.astimezone(ZONE).date())
        market_state = ('OPEN' if state == 'NORMAL_OPEN' and status_fresh else
                        'CLOSED' if state in ('NORMAL_CLOSE', 'CLOSING_END') and status_fresh else 'UNKNOWN')
        for symbol, key, response_key in identities:
            row = data.get(response_key)
            if row is None:
                if symbol != 'NIFTY 50':
                    missing_quotes.append(symbol)
                continue
            if row.get('instrument_token') != key or (symbol != 'NIFTY 50' and row.get('symbol') != symbol):
                raise ValueError('Upstox instrument identity mismatch')
            price = Decimal(str(row['last_price']))
            if not price.is_finite() or not 0 < price < 10_000_000:
                raise ValueError('Invalid quote price')
            traded_at = milliseconds(row['last_trade_time'])
            provider_at = provider_time(row['timestamp'])
            age = (now - traded_at).total_seconds()
            live = (state == 'NORMAL_OPEN' and status_fresh and session_phase(now) == 'SCHEDULED_SESSION'
                    and 0 <= age <= 180)
            previous_raw = row.get('prev_close_price') or row.get('ohlc', {}).get('close') or '0'
            previous_close = Decimal(str(previous_raw))
            change_percent = float((price / previous_close - 1) * 100) if previous_close > 0 else None
            paise = int((price * 100).to_integral_value(rounding=ROUND_HALF_UP))
            quotes[symbol] = dict(price=float(price), price_paise=paise, change_percent=change_percent,
                                  last_trade_at=traded_at.isoformat(),
                                  provider_timestamp=provider_at.isoformat(),
                                  instrument_key=key, freshness='LIVE' if live else 'LAST_TRADE',
                                  age_seconds=max(0, int(age)))
    except (ValueError, KeyError, TypeError, OverflowError, InvalidOperation):
        return dict(status='INVALID_PROVIDER_RESPONSE', connection='DISCONNECTED',
                    message='Upstox quote data did not match the requested instrument identities.',
                checked_at=now.isoformat(), exchange_status=state, market_state='UNKNOWN', quotes={},
                omitted_symbols=omitted, missing_quotes=missing_quotes)
    return dict(status='CONNECTED', connection='CONNECTED', message='Authenticated Upstox market snapshot received.',
                checked_at=now.isoformat(), exchange_status=state,
                market_state=market_state,
                quotes=quotes, omitted_symbols=omitted, missing_quotes=missing_quotes,
                regime_status='HISTORICAL_ONLY',
                regime_message='The saved HMM research is historical; no live regime is inferred from quote snapshots.')


def paper_preview(token, instrument, side, quantity, costs=None):
    """Use the existing fill arithmetic without opening or writing a ledger."""
    try:
        with httpx.Client(base_url='https://api.upstox.com', timeout=5, trust_env=False,
                          headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/json'}) as client:
            quote, identity, provider, now = preview_quote(client, instrument['symbol'], instrument['isin'])
    except UpstoxUnavailable as exc:
        return {'connection': exc.status, 'quote': None, 'estimate': None, 'reasons': [str(exc)]}
    except (httpx.HTTPError, ValueError, AttributeError, TypeError, KeyError, OverflowError,
            OSError, InvalidOperation):
        return {'connection': 'API_UNAVAILABLE', 'quote': None, 'estimate': None,
                'reasons': ['Could not retrieve or validate the Upstox quote and market status.']}
    blockers = quote_reasons(quote, identity, provider, now)
    reasons = [reason.replace('_', ' ').capitalize() for reason in blockers]
    estimate = None
    if costs is not None and not blockers:
        from .rapo_fill import modeled_fill

        try:
            estimate = modeled_fill(quote, identity, provider, now, side, quantity, costs)
        except ValueError as exc:
            reasons.append(str(exc))
    if costs is None:
        reasons.append('Dated paper cost policy required')
    return {'connection': 'Authenticated snapshot received',
            'quote': {'price_paise': quote.price_paise, 'market_timestamp': quote.market_timestamp,
                      'eligible_at_request': not blockers, 'market_state': provider['market_state']},
            'estimate': estimate, 'reasons': reasons}
