"""Qualified target to read-only integer-share proposal. No settlement port."""
from collections import OrderedDict
from copy import deepcopy
from datetime import datetime
from decimal import Decimal,ROUND_FLOOR
from threading import RLock
from zoneinfo import ZoneInfo
from typing import Literal,Annotated
from pydantic import BaseModel,ConfigDict,Field
from .engine import fee
from .live_strategies import ROOT,catalog,fingerprint,instant,preview_orders
from research.rama_live_paper_strategy_bridge.v1.preserve import read,sha

OUT=ROOT/'outputs/rama_live_paper_strategy_bridge/v1'
BINDING_SHA='0e03c0bc48d249957397fb4080bfb96d4a96a4c23b59044ccaee5d193e7032e5'

class PreviewRequest(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True)
    request_id:Annotated[str,Field(pattern=r'^[A-Za-z0-9_-]{8,64}$')]
    strategy:Literal['S1','S2','S3','S4']
    account_id:Literal['AUTHORIZED_LIVE']='AUTHORIZED_LIVE'
    epoch:Annotated[int,Field(ge=1)]|None=None
    revision:Annotated[int,Field(ge=0)]|None=None

def bindings():
    catalog()
    if sha(OUT/'target_bindings.json')!=BINDING_SHA:raise ValueError('TARGET_BINDING_CHANGED')
    b=read(OUT/'target_bindings.json')
    for name,h in b['evidence_sha256'].items():
        path=(ROOT/name).resolve()
        if not path.is_relative_to(ROOT) or sha(path)!=h:raise ValueError('QUALIFIED_ARTIFACT_CHANGED')
    return b

def strategy_window(target,now):
    """Model decision freshness and virtual-execution session are distinct."""
    local=now.astimezone(ZoneInfo('Asia/Kolkata'));session=target['signal_session']
    deadline=datetime.fromisoformat(session+'T09:15:00+05:30')
    end=datetime.fromisoformat(session+'T15:30:00+05:30')
    if instant(target['computed_at'])>now or instant(target['source_available_at'])>now:
        return ['STRATEGY_NOT_YET_AVAILABLE']
    if local.date().isoformat()!=session:return ['BEFORE_INTENDED_SESSION' if now<deadline else 'DATED_STRATEGY_SESSION_EXPIRED']
    if now<deadline:return ['BEFORE_CONTINUOUS_SESSION']
    if now>=end:return ['DATED_STRATEGY_SESSION_EXPIRED']
    return []

def calculate(target,observations,account,now,*,session_reasons=None):
    """All monetary arithmetic in paise; proposed fills always hypothetical."""
    result=dict(status='BLOCKED',mode='PREVIEW_ONLY',executable=False,execution_authority='DISABLED',
        reasons=list(session_reasons or []),orders=[],before=deepcopy(account),after=None,
        diagnostics=None,target=target,virtual_orders_executed=0)
    if target['status']=='BLOCKED':result['reasons']+=target['reasons'];return result
    reasons=result['reasons'];weights=target['weights'];symbols=list(weights)
    if not symbols or any(not 0<=w<=.100000001 for w in weights.values()) or abs(sum(weights.values())-.9)>1e-8 or abs(target['cash']-.1)>1e-8:
        reasons.append('TARGET_BOUNDS_OR_CASH_RESERVE');return result
    reasons+=strategy_window(target,now)
    if not account.get('initialized'):reasons.append('VIRTUAL_ACCOUNT_NOT_INITIALIZED');return result
    holdings=account.get('holdings',{})
    if set(holdings)-set(symbols) or any(type(q)!=int or q<0 for q in holdings.values()):
        reasons.append('HOLDINGS_IDENTITY_OR_LONG_ONLY');return result
    if type(account.get('cash_paise'))!=int or account['cash_paise']<0 or type(account.get('reserved_paise'))!=int or account['reserved_paise']<0:
        reasons.append('INVALID_VIRTUAL_CASH');return result
    if account['reserved_paise']:reasons.append('VIRTUAL_ACCOUNT_UNAVAILABLE_OR_RESERVED')
    bps=account.get('fee_bps')
    if type(bps)!=int or not 0<=bps<=100:reasons.append('INVALID_COST_SCENARIO');return result
    quote_reasons=[]
    for s in symbols:
        q=observations.get(s);identity=target['identities'][s]
        if q is None:quote_reasons.append(s+':MISSING_AUTHORIZED_QUOTE');continue
        if not q.eligible:quote_reasons.extend(s+':'+r for r in q.reasons or ['INELIGIBLE_QUOTE'])
        if not q.quote_id:quote_reasons.append(s+':MISSING_PROVIDER_QUOTE_ID')
        if q.isin!=identity['isin'] or q.instrument_key!=identity['instrument_key']:quote_reasons.append(s+':FROZEN_CURRENT_IDENTITY_MISMATCH')
        if q.provider!='Upstox' or q.source_type!='LIVE_OR_DELAYED_AUTHORIZED':quote_reasons.append(s+':QUOTE_SOURCE_PROVENANCE')
        if type(q.price_paise)!=int or q.price_paise<=0:quote_reasons.append(s+':INVALID_PRICE')
        try:
            if any(not 0<=(now-instant(getattr(q,k))).total_seconds()<=30 for k in ['market_timestamp','provider_timestamp','receive_timestamp']):quote_reasons.append(s+':STALE_OR_FUTURE_QUOTE')
        except (TypeError,ValueError,AttributeError):quote_reasons.append(s+':INVALID_QUOTE_TIMESTAMP')
    if quote_reasons:reasons.extend(quote_reasons);return result
    prices={s:observations[s].price_paise for s in symbols}
    nav=account['cash_paise']+sum(holdings.get(s,0)*prices[s] for s in symbols)
    if nav<=0:reasons.append('INVALID_NAV');return result
    quantities={s:int((Decimal(str(weights[s]))*nav/Decimal(prices[s])).to_integral_value(rounding=ROUND_FLOOR)) for s in symbols}
    final_cash=account['cash_paise'];orders=[];gross=0;fees=0
    for s in symbols:
        delta=quantities[s]-holdings.get(s,0)
        if not delta:continue
        notional=abs(delta)*prices[s];cost=fee(notional,bps);limits=[]
        if notional/nav<.001:limits.append('REBALANCE_BELOW_THRESHOLD')
        if abs(delta)>100000 or notional>10000000 or notional/nav>.1+1e-9:limits.append('ORDER_SIZE_LIMIT')
        q=observations[s]
        orders.append(dict(symbol=s,isin=q.isin,instrument_key=q.instrument_key,quote_id=q.quote_id,
            side='BUY' if delta>0 else 'SELL',quantity=abs(delta),price_paise=prices[s],notional_paise=notional,
            estimated_fee_paise=cost,reasons=limits,executable=False,hypothetical=True,
            source=q.provider,source_type=q.source_type,market_timestamp=q.market_timestamp,
            provider_timestamp=q.provider_timestamp,receive_timestamp=q.receive_timestamp,
            quote_age_seconds=(now-instant(q.market_timestamp)).total_seconds()))
        gross+=notional;fees+=cost;final_cash+=(-notional if delta>0 else notional)-cost
        reasons+=limits
    orders.sort(key=lambda o:(o['side']!='SELL',o['symbol']))
    # Review cumulative cash in the same sell-first order as the proposal.
    available=account['cash_paise']-account['reserved_paise']
    for order in orders:
        available+=(order['notional_paise'] if order['side']=='SELL' else -order['notional_paise'])-order['estimated_fee_paise']
        if available<0:reasons.append('INSUFFICIENT_CASH_INCLUDING_FEES')
    final_nav=nav-fees;values={s:quantities[s]*prices[s] for s in symbols}
    if final_nav<=0:reasons.append('INVALID_POST_COST_NAV');return result
    after_weights={s:v/final_nav for s,v in values.items()}
    hhi=sum(w*w for w in after_weights.values())
    if final_cash<.1*final_nav or final_cash<0:reasons.append('INSUFFICIENT_CASH_OR_FEE_RESERVE')
    if max(after_weights.values())>.1+1e-9 or hhi>.09+1e-9:reasons.append('POST_COST_CONCENTRATION')
    before_stock=sum(holdings.get(s,0)*prices[s] for s in symbols)
    one_way=.5*(gross+abs(sum(values.values())-before_stock))/nav
    target_distance=.5*(sum(abs(weights[s]-holdings.get(s,0)*prices[s]/nav) for s in symbols)+abs(.1-account['cash_paise']/nav))
    if one_way>.2+1e-9 or target_distance>.2+1e-9:reasons.append('TURNOVER_LIMIT')
    # Cross-check the frozen operational preflight. Its fail-closed reason is
    # displayed alongside the inspectable arithmetic, never converted to consent.
    try:preview_orders(symbols,list(weights.values()),observations,account,fee_bps=bps)
    except ValueError as exc:reasons.append(str(exc))
    result.update(status='CALCULATED_NON_EXECUTABLE',orders=orders,
        after=dict(cash_paise=final_cash,holdings=quantities,valuation_paise=final_nav,
            weights=after_weights,cash_weight=final_cash/final_nav,hypothetical=True),
        diagnostics=dict(nav_paise=nav,available_paise=account['cash_paise']-account['reserved_paise'],
            estimated_fee_paise=fees,fee_bps=bps,gross_notional_paise=gross,one_way_reallocation=one_way,
            target_distance=target_distance,maximum_target_distance=.2,stock_hhi=hhi,maximum_stock_hhi=.09,
            residual_above_target_cash_paise=final_cash-.1*final_nav,
            whole_share_target_drift=sum(abs(after_weights[s]-weights[s]) for s in symbols),
            minimum_rebalance_fraction=.001,max_order_quantity=100000,max_order_notional_paise=10000000))
    result['reasons']=sorted(set(reasons+['EXECUTION_AUTHORITY_DISABLED']))
    return result

class Bridge:
    def __init__(self,shadow,account):
        self.shadow=shadow;self.account=account;self.cache=OrderedDict();self.lock=RLock()
    def preview(self,request):
        with self.lock,self.shadow.provider.lock:
            b=bindings();now,status,obs,a=self.shadow.snapshot()
            raw=self.account.account();a['fee_bps']=raw.get('fee_bps')
            if a.get('initialized') and (request.epoch!=a['epoch'] or request.revision!=a['revision']):raise ValueError('ACCOUNT_EPOCH_OR_REVISION_CHANGED')
            observations={o.symbol:o for o in obs};session=[]
            if status.get('market_state')!='MARKET_OPEN':session.append('MARKET_CLOSED_OR_SESSION_UNQUALIFIED')
            snap=dict(request=request.model_dump(),account=a,quotes=[o.model_dump() for o in obs],provider=status)
            # snapshot_at is display-only; idempotency binds epoch/revision,
            # cash/holdings, quote IDs/timestamps, and provider session state.
            snap['account']=dict(a);snap['account'].pop('snapshot_at',None)
            key=fingerprint(snap)
            if request.request_id in self.cache:
                previous=self.cache[request.request_id]
                if previous['source_snapshot_hash']!=key:raise ValueError('IDEMPOTENCY_CONFLICT_REFRESH_REQUIRED')
                # Recheck aging/session before replay. Cached readiness is never authority.
                current=calculate(b['strategies'][request.strategy],observations,a,now,session_reasons=session)
                if current['reasons']!=previous['preview']['reasons']:raise ValueError('QUOTE_OR_SESSION_CHANGED_REFRESH_REQUIRED')
                return deepcopy(previous)
            selected=calculate(b['strategies'][request.strategy],observations,a,now,session_reasons=session)
            paired={sid:calculate(b['strategies'][sid],observations,a,now,session_reasons=session) for sid in ['S1','S2']}
            result=dict(request_id=request.request_id,proposal_id=key,source_snapshot_hash=key,
                calculated_at=now.isoformat(),preview=selected,paired_previews=paired,comparison=b['comparison'],
                account_id='AUTHORIZED_LIVE',provider=status,
                actual_provider_observations_read=sum(o.quote_id is not None and o.provider=='Upstox' and o.source_type=='LIVE_OR_DELAYED_AUTHORIZED' for o in obs),
                mode='PREVIEW_ONLY',execution_enabled=False,virtual_orders_executed=0)
            self.cache[request.request_id]=deepcopy(result)
            while len(self.cache)>50:self.cache.popitem(last=False)
            return result
