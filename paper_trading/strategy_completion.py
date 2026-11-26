"""Pure admission/review projections. No account, model, order or network writes."""
from datetime import timedelta
from copy import deepcopy
from .live_strategies import instant
from .paper_strategy_bridge import calculate, strategy_window

LEGACY_IDENTITY = {'APOLLOHOSP': {'isin': 'INE437A01024', 'instrument_key': 'NSE_EQ|INE437A01024'}}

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

def value_account(account, quotes, status, identities, at):
    positions=[];total=0;valid=bool(account.get('initialized'));expiry=[]
    for p in account.get('positions',[]):
        s=p['symbol'];q=quotes.get(s);identity=identities.get(s)
        reasons=quote_reasons(q,identity,status,at)
        qty=p['quantity']
        if type(qty)!=int or qty<0:reasons+=['INVALID_POSITION_QUANTITY']
        mark=q.price_paise if not reasons else None
        value=qty*mark if mark is not None else None
        if value is None:valid=False
        else:
            total+=value
            expiry.append(min(instant(getattr(q,k)) for k in ['market_timestamp','provider_timestamp','receive_timestamp'])+timedelta(seconds=30))
        positions.append(dict(p,mark_paise=mark,market_value_paise=value,
            unrealized_paise=value-p['cost_paise'] if value is not None else None,
            current_weight=None,quote_reasons=reasons,quote_eligible=not reasons))
    cash=account.get('cash_paise')
    valid=valid and type(cash)==int and cash>=0
    nav=cash+total if valid else None
    for p in positions:p['current_weight']=p['market_value_paise']/nav if nav and p['market_value_paise'] is not None else None
    return dict(positions=positions,valuation_qualified=valid,equity_paise=total if valid else None,
        valuation_paise=nav,valuation_valid_until=min(expiry).isoformat() if valid and expiry else None)

def legacy_review(account, valuation, target):
    outside=[p for p in account.get('positions',[]) if p['symbol'] not in target['weights']]
    nav=valuation.get('valuation_paise');legacy=sum(p['market_value_paise'] or 0 for p in valuation['positions'] if p['symbol'] not in target['weights']) if nav else None
    current={p['symbol']:p['market_value_paise']/nav for p in valuation['positions']} if nav else {}
    distance=.5*(sum(abs(target['weights'].get(s,0)-current.get(s,0)) for s in set(target['weights'])|set(current))+abs(target['cash']-account['cash_paise']/nav)) if nav else None
    return dict(status='BLOCKED_PENDING_HUMAN_AUTHORIZATION' if outside else 'RESOLVED_BY_ADMISSIBLE_EVIDENCE',
        selected_policy=None,positions=outside,total_nav_paise=nav,legacy_value_paise=legacy,
        account_target_distance=distance,maximum_account_distance=.2,
        legacy_weight=legacy/nav if nav else None,cash_paise=account.get('cash_paise'),
        options=[
            dict(id='HOLD_EXCLUDED',title='Hold legacy position separately',
                status='BLOCKED_PENDING_HUMAN_AUTHORIZATION',
                implications='Retain shares and include their value in total NAV, exposure, concentration and account-distance checks. Define a separately approved strategy sleeve and cash budget; full-account targets cannot silently exclude this holding.',
                full_account_cash_reserve_paise=round(target['cash']*nav) if nav else None,
                maximum_cash_after_full_account_reserve_paise=max(0,account['cash_paise']-round(target['cash']*nav)) if nav else None),
            dict(id='MANUAL_LIQUIDATION',title='Separately reviewed manual virtual liquidation',
                status='BLOCKED_PENDING_HUMAN_AUTHORIZATION',
                implications='Requires a separate manual decision, eligible quote, fees and execution approval. No liquidation is proposed or performed here; re-read account epoch/revision afterwards.'),
            dict(id='SEPARATE_ACCOUNT',title='Explicitly initialize a separate strategy account',
                status='BLOCKED_PENDING_HUMAN_AUTHORIZATION',
                implications='Requires a distinct user action and reviewed account provisioning/funding. Existing account and shares stay intact; no reset or transfer is implied. Initial all-cash deployment still faces the 20% distance guard.')],
        mutation=False)

def safe_preview(target, quotes, account, status, at):
    """Reuse integer-share/fee/turnover arithmetic, withhold instructions on failure."""
    reasons=strategy_window(target,at)
    if status.get('market_state')!='MARKET_OPEN':reasons+=['MARKET_CLOSED_OR_SESSION_UNQUALIFIED']
    if not status.get('authentication_verified') or not status.get('live_connection_verified'):reasons+=['PROVIDER_NOT_AUTHENTICATED_CONNECTED']
    result=calculate(target,quotes,account,at,session_reasons=reasons)
    failures=[r for r in result['reasons'] if r!='EXECUTION_AUTHORITY_DISABLED']
    result=deepcopy(result)
    if failures:
        result.update(status='ADMISSION_REFUSED',orders=[],after=None)
        if result['diagnostics']:
            result['account_distance_review']={k:result['diagnostics'][k] for k in ['nav_paise','target_distance','one_way_reallocation','maximum_target_distance']}
        result['diagnostics']=None
    result['classification']=('BLOCKED_PENDING_SESSION' if strategy_window(target,at) or status.get('market_state')!='MARKET_OPEN' else
        'BLOCKED_PENDING_HUMAN_AUTHORIZATION' if 'HOLDINGS_IDENTITY_OR_LONG_ONLY' in failures else
        'BLOCKED_PENDING_EXTERNAL_SOURCE' if failures else 'RESOLVED_BY_IMPLEMENTATION')
    result['executable']=False
    return result
