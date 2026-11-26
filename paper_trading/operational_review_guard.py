"""Dry review of the supervised contract. Deliberately has no settlement port."""
from .live_strategies import instant,fingerprint
from .engine import fee
def review_safety(batch,confirmation,current,now):
    reasons=['EXECUTION_AUTHORITY_DISABLED'];orders=batch.get('orders',[])
    if confirmation.get('batch_hash')!=fingerprint(batch):reasons.append('BATCH_CONFIRMATION_MISMATCH')
    if current.get('epoch')!=batch.get('epoch') or current.get('revision')!=batch.get('revision'):reasons.append('ACCOUNT_CHANGED')
    if current.get('market_state')!='MARKET_OPEN' or not current.get('continuous_verified'):reasons.append('SESSION_UNQUALIFIED')
    if current.get('uncertain_previous_response'):reasons.append('UNCERTAIN_SETTLEMENT_RECONCILE_FIRST')
    if not current.get('portfolio_guards_pass'):reasons.append('PORTFOLIO_PREFLIGHT_REFUSED')
    if not orders:reasons.append('EMPTY_BATCH')
    confirmed=confirmation.get('orders',[])
    if len(confirmed)!=len(orders):reasons.append('PER_ORDER_CONFIRMATION_REQUIRED')
    cash=current.get('available_paise',0);holdings=dict(current.get('holdings',{}));keys=[]
    for i,o in enumerate(orders):
        q=current.get('quotes',{}).get(o.get('symbol'),{});c=confirmed[i] if i<len(confirmed) else {}
        fields=['symbol','side','quantity','quote_id','accepted_price_paise','isin','instrument_key','idempotency_key']
        if any(c.get(k)!=o.get(k) for k in fields):reasons.append('PER_ORDER_CONFIRMATION_MISMATCH')
        if not o.get('idempotency_key') or o.get('idempotency_key') in keys:reasons.append('IDEMPOTENCY_KEY_INVALID')
        keys.append(o.get('idempotency_key'))
        if not q.get('eligible') or q.get('provider')!='Upstox' or q.get('source_type')!='LIVE_OR_DELAYED_AUTHORIZED':reasons.append('QUOTE_NOT_ELIGIBLE')
        if any(q.get(k)!=o.get(k) for k in ['isin','instrument_key']) or q.get('id')!=o.get('quote_id'):reasons.append('QUOTE_IDENTITY_OR_REFERENCE_CHANGED')
        if q.get('price_paise')!=o.get('accepted_price_paise'):reasons.append('REQUOTE_REQUIRED')
        if q.get('generation')!=batch.get('provider_generation') or q.get('generation')!=current.get('provider_generation'):reasons.append('RECONNECT_REVIEW_REQUIRED')
        try:
            if any(not 0<=(now-instant(q[t])).total_seconds()<=30 for t in ['market_timestamp','provider_timestamp','receive_timestamp']):reasons.append('QUOTE_EXPIRED_OR_FUTURE')
        except (TypeError,ValueError,KeyError):reasons.append('QUOTE_TIMESTAMP_INVALID')
        quantity=o.get('quantity');price=o.get('accepted_price_paise');cost=o.get('fee_paise')
        if type(quantity)!=int or not 1<=quantity<=100000 or type(price)!=int or price<=0 or type(cost)!=int or cost<0:
            reasons.append('ORDER_UNITS_INVALID');continue
        if quantity*price>10000000:reasons.append('ORDER_SIZE_LIMIT')
        if type(current.get('fee_bps'))!=int or not 0<=current['fee_bps']<=100 or cost!=fee(quantity*price,current['fee_bps']):reasons.append('FEE_REVALIDATION_REQUIRED')
        if o.get('side')=='BUY':cash-=quantity*price+cost;holdings[o['symbol']]=holdings.get(o['symbol'],0)+quantity
        elif o.get('side')=='SELL':
            if holdings.get(o['symbol'],0)<quantity:reasons.append('INSUFFICIENT_HOLDINGS')
            holdings[o['symbol']]=holdings.get(o['symbol'],0)-quantity;cash+=quantity*price-cost
        else:reasons.append('INVALID_SIDE')
        if cash<0:reasons.append('INSUFFICIENT_FUNDS')
    return dict(execution_enabled=False,eligible_for_commit=False,reasons=sorted(set(reasons)),orders_executed=0)
