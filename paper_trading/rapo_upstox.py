"""Private Upstox quote snapshots for read-only RAPO paper previews."""
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from types import SimpleNamespace

import httpx

from .rapo_quote import instant, quote_reasons
from .rapo_schedule import ZONE, session_phase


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
    response.raise_for_status()
    body = response.json()
    if body['status'] != 'success' or not isinstance(body['data'], dict):
        raise ValueError('Invalid Upstox response')
    return body['data']


def paper_preview(token, instrument, side, quantity, costs=None):
    """Use the existing fill arithmetic without opening or writing a ledger."""
    try:
        with httpx.Client(base_url='https://api.upstox.com', timeout=5, trust_env=False,
                          headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/json'}) as client:
            quote, identity, provider, now = preview_quote(client, instrument['symbol'], instrument['isin'])
    except (httpx.HTTPError, ValueError, AttributeError, TypeError, KeyError, OverflowError,
            OSError, InvalidOperation):
        return {'connection': 'Unavailable', 'quote': None, 'estimate': None,
                'reasons': ['Upstox quote or market status unavailable']}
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
