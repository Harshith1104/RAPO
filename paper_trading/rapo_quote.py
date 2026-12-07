"""Shared qualification for authorized paper fill quotes."""
from datetime import datetime


def instant(value):
    result = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if result.tzinfo is None:
        raise ValueError('TIMEZONE_REQUIRED')
    return result


def quote_reasons(q, identity, status, at):
    reasons=[]
    if not q:return ['MISSING_AUTHORIZED_QUOTE']
    if not q.eligible:reasons+=q.reasons or ['PROVIDER_PREFLIGHT_REFUSED']
    if not status.get('authentication_verified') or not status.get('live_connection_verified'):reasons+=['PROVIDER_NOT_AUTHENTICATED_CONNECTED']
    if status.get('market_state')!='MARKET_OPEN':reasons+=['MARKET_CLOSED_OR_SESSION_UNQUALIFIED']
    if not identity or q.isin!=identity.get('isin') or q.instrument_key!=identity.get('instrument_key'):reasons+=['ACCOUNT_SECURITY_IDENTITY_UNVERIFIED']
    if q.provider!='Upstox' or q.source_type!='LIVE_OR_DELAYED_AUTHORIZED':reasons+=['QUOTE_SOURCE_PROVENANCE']
    if type(q.price_paise)!=int or q.price_paise<=0 or not q.quote_id:reasons+=['INVALID_PRICE_OR_QUOTE_ID']
    try:
        if any(not 0<=(at-instant(getattr(q,k))).total_seconds()<=30 for k in ['market_timestamp','provider_timestamp','receive_timestamp']):reasons+=['STALE_OR_FUTURE_QUOTE']
    except (ValueError,TypeError,AttributeError):reasons+=['INVALID_QUOTE_TIMESTAMP']
    return sorted(set(reasons))
