"""B47_EVENT_LOCAL_V1: raw-price mathematics is not total-return accounting.

This read-only qualifier does not register capabilities, alter the frozen
protocol, commit predictions or authorize the older prospective service.
"""
from datetime import date
from decimal import Decimal, InvalidOperation

RAW='VERIFIED_RAW_PRICE_RETURN'
ADJUSTED='VERIFIED_ADJUSTED_PRICE_RETURN'
TOTAL='VERIFIED_TOTAL_RETURN'
UNKNOWN='PRICE_BASIS_UNKNOWN'
RECONCILE='CORPORATE_ACTION_REQUIRES_RECONCILIATION'
INCOMPATIBLE='FEATURE_BASIS_INCOMPATIBLE'
VERSION='B47_EVENT_LOCAL_V1'

def ordinary(event):
    return event.get('event_type')=='Dividend' and event.get('ordinary') is True and event.get('verified_ex_date') is True

def scoped_reasons(chain,key,start,end,as_of):
    """Retain independent identity/basis/coverage gates; remove blanket dividend ban.

    Event-local masking remains mandatory before applying frozen inputs().
    Missing dates cannot be silently dropped by an interval comparison.
    """
    identity=chain.latest('IDENTITY',key,as_of);action=chain.latest('ACTIONS',key,as_of);reasons=[]
    i=identity['payload'] if identity else {};a=action['payload'] if action else {}
    if not i.get('compatible_history') or i.get('reorganization') or not i.get('active') or i.get('effective_from','9999')>start or i.get('effective_to','')<end:
        reasons.append('IDENTITY_CHAIN_UNSUPPORTED')
    if not a.get('coverage_complete') or not a.get('coverage_evidence') or a.get('coverage_start','9999')>start or a.get('coverage_end','')<end or a.get('price_basis')!='UNADJUSTED_CONSISTENT_PRICE_RETURN':
        reasons.append('ACTION_OR_UNIT_COVERAGE_UNSUPPORTED')
    for e in a.get('events',[]):
        if not e.get('ex_date'):
            reasons.append('UNRESOLVED_ACTION_DATE')
        elif start<=e['ex_date']<=end and not ordinary(e):
            reasons.append(RECONCILE)
    return sorted(set(reasons))

def interval_return(previous,current,*,previous_date,current_date,basis,identity_verified,
                    endpoints_verified,coverage_verified,events=(),total=False):
    """Independent Decimal reference, not a historical-series certification.

    For total=True, each cash entitlement must be independently verified for
    this ex-date, in INR per same unadjusted share. Payment date is not ex-date.
    Already-adjusted prices cannot receive another cash adjustment.
    """
    if not identity_verified or not endpoints_verified or not coverage_verified:
        raise ValueError('identity, endpoints and complete interval evidence required')
    if date.fromisoformat(previous_date)>=date.fromisoformat(current_date):raise ValueError('chronology')
    if basis!=RAW:raise ValueError('unknown/already-adjusted basis: do not double adjust or change frozen semantics')
    try:p,c=Decimal(str(previous)),Decimal(str(current))
    except InvalidOperation:raise ValueError('invalid price') from None
    if not p.is_finite() or not c.is_finite() or min(p,c)<=0:raise ValueError('invalid price')
    cash=Decimal(0)
    for e in events:
        ex=e.get('ex_date')
        if not ex or not e.get('verified_ex_date'):raise ValueError('unresolved action ex-date')
        date.fromisoformat(ex)
        if not previous_date<ex<=current_date:raise ValueError('event does not belong to interval')
        if not ordinary(e):raise ValueError('complex/special/unknown entitlement requires reconciliation')
        if total:
            if ex!=current_date or not e.get('amount_verified') or not e.get('entitlement_verified') or not e.get('source_ref') or e.get('currency')!='INR' or e.get('units')!='INR_PER_UNADJUSTED_SHARE':
                raise ValueError('unverified cash entitlement/date/currency/units')
            try:d=Decimal(str(e.get('amount')))
            except InvalidOperation:raise ValueError('missing dividend amount') from None
            if not d.is_finite() or d<0:raise ValueError('invalid dividend amount')
            cash+=d
    return dict(value=(c+cash)/p-1,classification=TOTAL if total else RAW,cash_added=cash)

def feature_basis_classification(basis,*,event_screened):
    if basis not in (RAW,ADJUSTED,TOTAL):return UNKNOWN
    if basis!=RAW or not event_screened:return INCOMPATIBLE
    return RAW
