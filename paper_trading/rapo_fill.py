"""Pure reference-price arithmetic. No broker client, account access or writes."""
from dataclasses import dataclass
from datetime import date
from .strategy_completion import quote_reasons

@dataclass(frozen=True)
class CostPolicy:
    effective_from: date
    effective_through: date
    fee_bps: int
    slippage_bps: int
    version: str

def modeled_fill(quote, identity, provider, at, side, quantity, policy):
    reasons = quote_reasons(quote, identity, provider, at)
    if reasons:
        raise ValueError(','.join(reasons))
    if side not in ('BUY','SELL') or type(quantity) is not int or quantity < 1:
        raise ValueError('Invalid modeled instruction')
    from zoneinfo import ZoneInfo
    session_date = at.astimezone(ZoneInfo('Asia/Kolkata')).date()
    if (not isinstance(policy, CostPolicy) or not policy.version
        or not policy.effective_from <= session_date <= policy.effective_through
        or type(policy.fee_bps) is not int or not 0 <= policy.fee_bps < 10000
        or type(policy.slippage_bps) is not int or not 0 < policy.slippage_bps < 10000):
        raise ValueError('Missing or invalid effective cost policy')
    slip = (quote.price_paise * policy.slippage_bps + 9999) // 10000
    price = quote.price_paise + slip if side == 'BUY' else quote.price_paise - slip
    if price <= 0:
        raise ValueError('Invalid modeled price')
    gross = price * quantity
    fees = (gross * policy.fee_bps + 9999) // 10000
    return dict(model='RAPO_LTP_V1', cost_version=policy.version, side=side, quantity=quantity,
                reference_paise=quote.price_paise, reference_id=quote.quote_id,
                market_timestamp=quote.market_timestamp,receive_timestamp=quote.receive_timestamp,
                provider_timestamp=quote.provider_timestamp,modeled_price_paise=price,fee_paise=fees,
                cash_delta_paise=(-gross if side=='BUY' else gross)-fees)


def configured_costs(path):
    """Load the local operator policy, rejecting absent or undated assumptions."""
    import tomllib
    costs = tomllib.loads(path.read_text())['costs']
    required = {'effective_from', 'effective_through', 'fee_bps', 'slippage_bps', 'version'}
    if set(costs) != required:
        raise ValueError('Dated RAPO cost policy required')
    if any(type(costs[k]) is not date for k in ('effective_from', 'effective_through')):
        raise ValueError('Policy dates must be TOML local dates')
    policy = CostPolicy(**costs)
    if (not isinstance(policy.version, str) or not policy.version.strip()
        or policy.effective_from > policy.effective_through
        or type(policy.fee_bps) is not int or not 0 <= policy.fee_bps < 10000
        or type(policy.slippage_bps) is not int or not 0 < policy.slippage_bps < 10000):
        raise ValueError('Invalid cost policy')
    return policy
