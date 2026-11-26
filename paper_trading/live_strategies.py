"""Explicit, memory-only shadow decisions. No execution or recorder dependency.

The production history port intentionally has no admitted source. Numeric adapters
can be exercised independently, but missing qualification never becomes a signal.
"""
from __future__ import annotations
import hashlib
import json
import threading
from collections import OrderedDict
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Literal
from zoneinfo import ZoneInfo
import numpy as np
from pydantic import BaseModel, ConfigDict, Field

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'outputs/rama_live_paper_integration/v1'
IDS = ('RAMA_RANK', 'RAMA_RANK_MARKOWITZ', 'HMM_MARKOWITZ', 'RAMA_X_COMBINED')
VERSION = 'SHADOW_INTERFACE_V1'
CATALOG_SHA256 = '233cd97980111958d92c35190428a3046f84c83e09b3f8f798447608056abba3'
STATE_PINS_SHA256 = '69f3ea6877545c2ffdd2d441f0e15be73b9289e3406b7070cbe5312a2ababc58'

def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', frozen=True)

class EvaluateRequest(Strict):
    request_id: Annotated[str, Field(pattern=r'^[A-Za-z0-9_-]{8,64}$')]

class Observation(Strict):
    symbol: str
    isin: str | None = None
    instrument_key: str | None = None
    quote_id: str | None = None
    provider: str | None = None
    source_type: str | None = None
    market_timestamp: str | None = None
    provider_timestamp: str | None = None
    receive_timestamp: str | None = None
    price_paise: int | None = None
    eligible: bool = False
    reasons: list[str] = []

class SignalDecision(Strict):
    strategy_id: str
    strategy_version: str = VERSION
    status: str
    reasons: list[str]
    evaluation_timestamp: str
    market_session: str | None
    candidate_local_date: str
    data_availability_cutoff: str | None = None
    feature_coverage: dict
    models: list[dict]
    forecast: dict | None = None
    hmm_probabilities: list[float] | None = None
    covariance: dict | None = None
    target_weights: dict | None = None
    proposed_orders: list[dict] = []
    preflight: str = 'BLOCKED_NO_QUALIFIED_TARGET'

class ShadowDecision(Strict):
    schema_version: str = VERSION
    decision_id: str
    request_id: str
    evaluated_at: str
    mode: Literal['SHADOW_ONLY'] = 'SHADOW_ONLY'
    source_snapshot_hash: str
    source: dict
    observations: list[Observation]
    strategies: list[SignalDecision]
    virtual_portfolio: dict
    actual_provider_observations_read: int
    virtual_orders_executed: Literal[0] = 0
    brokerage_execution_enabled: Literal[False] = False
    genuine_evidence: Literal[False] = False

def catalog():
    state = (OUT / 'state_pins.json').read_bytes()
    if hashlib.sha256(state).hexdigest() != STATE_PINS_SHA256:
        raise ValueError('PROTECTED_STATE_PINS_CHANGED')
    for name, expected in json.loads(state)['sha256'].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            raise ValueError('PROTECTED_PROSPECTIVE_STATE_CHANGED')
    body = (OUT / 'model_catalog.json').read_bytes()
    if hashlib.sha256(body).hexdigest() != CATALOG_SHA256:
        raise ValueError('CATALOG_HASH_MISMATCH')
    value = json.loads(body)
    for model in value['artifacts']:
        path = ROOT / model['path']
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != model['sha256']:
            raise ValueError('FROZEN_MODEL_HASH_MISMATCH')
    return value

def instant(value):
    result = datetime.fromisoformat(value.replace('Z', '+00:00'))
    if result.tzinfo is None:
        raise ValueError('TIMEZONE_REQUIRED')
    return result

def validate_history(returns, available_at, evaluation, *, minimum=126):
    """Numeric/cutoff checks only; callers still need scoped source certificates.

    A decision slot is appended separately by the Rank adapter, so the final
    history row always means a completed previous session, never today's tick.
    """
    if returns.index.has_duplicates or not returns.index.is_monotonic_increasing:
        raise ValueError('INVALID_HISTORY_CLOCK')
    if len(returns) < minimum or returns.shape[1] < 15 or returns.shape[1] > 40:
        raise ValueError('INSUFFICIENT_FEATURE_HISTORY_OR_UNIVERSE')
    if len(available_at) != len(returns):
        raise ValueError('MISSING_AVAILABILITY_TIMESTAMPS')
    cut = evaluation.astimezone(ZoneInfo('Asia/Kolkata')).date()
    if returns.index[-1].date() >= cut:
        raise ValueError('UNCOMPLETED_OR_FUTURE_SESSION')
    if any(instant(t) >= evaluation for t in available_at):
        raise ValueError('INPUT_NOT_AVAILABLE_BEFORE_DECISION')
    values = returns.to_numpy(float)
    if not np.isfinite(values).all() or np.any(np.abs(values) > .30):
        raise ValueError('MISSING_HISTORY_OR_UNIT_DISCONTINUITY')
    if (returns.count() < minimum).any():
        raise ValueError('INSUFFICIENT_QUALIFIED_LOOKBACK')
    return values

def rank_inference(returns, available_at, evaluation, artifact, allowed_universe):
    """Exact existing feature builder and serialized frozen Ridge arithmetic.

    Pure computation, not source admission. Production does not call this until
    a qualified history adapter and compatibility evidence are supplied.
    """
    import pandas as pd
    from research.rama_rank.core import inputs, FEATURES
    validate_history(returns, available_at, evaluation)
    if not set(returns.columns).issubset(allowed_universe):
        raise ValueError('TRAINED_UNIVERSE_MISMATCH')
    date = pd.Timestamp(evaluation.astimezone(ZoneInfo('Asia/Kolkata')).date())
    frame = returns.reindex(returns.index.append(pd.DatetimeIndex([date])))
    features, eligible = inputs(frame)
    if not eligible.loc[date].all():
        raise ValueError('INCOMPLETE_FEATURE_UNIVERSE')
    matrix = np.array([[features[n].loc[date, s] for n in FEATURES] for s in returns.columns])
    if not np.isfinite(matrix).all():
        raise ValueError('NONFINITE_FROZEN_FEATURE')
    # The pinned serialized 2023 Ridge has no imputation indicator columns.
    if len(artifact['coef']) != len(FEATURES) or len(artifact['scale']) != len(FEATURES):
        raise ValueError('FROZEN_MODEL_SCHEMA_MISMATCH')
    scale = np.asarray(artifact['scale'], float)
    if not np.isfinite(scale).all() or (scale <= 0).any():
        raise ValueError('INVALID_FROZEN_SCALER')
    scores = ((matrix - artifact['scale_mean']) / scale) @ np.asarray(artifact['coef']) + artifact['intercept']
    if not np.isfinite(scores).all():
        raise ValueError('NONFINITE_FORECAST')
    ranks = pd.Series(scores, index=returns.columns).rank(pct=True)
    return dict(scores=dict(zip(returns.columns, map(float, scores))), ranking=ranks.to_dict(), feature_count=len(FEATURES))

def filtered_regime(model, scaler, features, clock, evaluation, *, parameter_available_at, terminal=None, terminal_session=None):
    """Delegate to existing causal filter. No fit, predict_proba or smoothing.

    State continuity/terminal must be for this exact model, with all admitted
    sessions supplied; source qualification belongs to the upstream adapter.
    """
    from research.nse_alpha_repair.filtering import forward_filter
    if instant(parameter_available_at) >= evaluation or features.index[-1].date() >= evaluation.astimezone(ZoneInfo('Asia/Kolkata')).date():
        raise ValueError('HMM_FUTURE_INFORMATION')
    return forward_filter(model, scaler, features, clock, terminal=terminal, terminal_session=terminal_session)

def constrained_target(mu, covariance, previous):
    from research.nse_mvo_stability.optimizer import allocate, Constraints
    m, p = np.asarray(mu, float), np.asarray(previous, float)
    if len(m) < 10 or len(m) > 40:
        raise ValueError('INFEASIBLE_OR_UNBOUNDED_UNIVERSE')
    return allocate(m, covariance, np.zeros(len(m)), p, np.ones(len(m), bool),
                    Constraints(min_exposure=.9, max_exposure=.9, max_weight=.1,
                                max_turnover=.2, max_stock_hhi=.09, turnover_penalty=.0001), method='regularized_mvo')

def preview_orders(symbols, weights, observations, portfolio, *, fee_bps=50):
    """Bounded integer-share proposal, all-or-nothing preflight, no submission.

    Market/source/session admission is also rechecked by the caller. References
    are frozen to the snapshot; a future execution UI must obtain new consent
    and revalidate through the original ProviderAccount workflow.
    """
    if not isinstance(fee_bps, int) or isinstance(fee_bps, bool) or not 0 <= fee_bps <= 100:
        raise ValueError('INVALID_COST_SCENARIO')
    if not portfolio.get('initialized') or portfolio.get('reserved_paise', 0):
        raise ValueError('VIRTUAL_ACCOUNT_UNAVAILABLE_OR_RESERVED')
    if len(symbols) != len(set(symbols)) or not 1 <= len(symbols) <= 40:
        raise ValueError('INVALID_TARGET_UNIVERSE')
    w = np.asarray(weights, float)
    if w.shape != (len(symbols),) or not np.isfinite(w).all() or (w < 0).any() or (w > .1 + 1e-9).any() or w.sum() > .9 + 1e-9:
        raise ValueError('TARGET_BOUNDS_OR_CASH_RESERVE')
    holdings = portfolio.get('holdings', {})
    if set(holdings) - set(symbols) or any(not isinstance(q, int) or isinstance(q, bool) or q < 0 for q in holdings.values()):
        raise ValueError('HOLDINGS_IDENTITY_OR_LONG_ONLY')
    if any(s not in observations or not observations[s].eligible or not observations[s].price_paise for s in symbols):
        raise ValueError('INELIGIBLE_PREVIEW_QUOTE')
    if not isinstance(portfolio.get('cash_paise'), int) or portfolio['cash_paise'] < 0:
        raise ValueError('INVALID_VIRTUAL_CASH')
    prices = {s: observations[s].price_paise for s in symbols}
    nav = portfolio['cash_paise'] + sum(holdings.get(s, 0) * prices[s] for s in symbols)
    if nav <= 0:
        raise ValueError('INVALID_NAV')
    target = {s: int(float(weight) * nav // prices[s]) for s, weight in zip(symbols, w)}
    orders = []
    gross = 0
    final_cash = portfolio['cash_paise']
    for s in symbols:
        delta = target[s] - holdings.get(s, 0)
        notional = abs(delta) * prices[s]
        if not delta:
            continue
        # Small nonzero target deviations remain explicitly in the proposed
        # final holdings, so they are never silently ignored for cash/exposure.
        if notional / nav < .001:
            raise ValueError('REBALANCE_BELOW_THRESHOLD')
        if abs(delta) > 100000 or notional > 10_000_000 or notional / nav > .1 + 1e-9:
            raise ValueError('ORDER_SIZE_LIMIT')
        fee = (notional * fee_bps + 9999) // 10000
        final_cash += (-notional if delta > 0 else notional) - fee
        gross += notional
        q = observations[s]
        orders.append(dict(symbol=s, instrument_key=q.instrument_key, isin=q.isin, quote_id=q.quote_id,
                           side='BUY' if delta > 0 else 'SELL', quantity=abs(delta), notional_paise=notional,
                           illustrative_fee_paise=fee, hypothetical=True, executable=False,
                           current_weight=holdings.get(s, 0) * prices[s] / nav, target_weight=target[s] * prices[s] / nav))
    fees = sum(o['illustrative_fee_paise'] for o in orders)
    final_nav = nav - fees
    final_values = np.array([target[s] * prices[s] for s in symbols], float)
    if final_cash < .1 * final_nav or final_cash < 0 or final_nav <= 0:
        raise ValueError('INSUFFICIENT_CASH_OR_FEE_RESERVE')
    if (final_values / final_nav > .1 + 1e-9).any() or np.sum((final_values / final_nav)**2) > .09 + 1e-9:
        raise ValueError('POST_COST_CONCENTRATION')
    one_way = .5 * (gross + abs(final_values.sum() - sum(holdings.get(s, 0) * prices[s] for s in symbols))) / nav
    if one_way > .2 + 1e-9:
        raise ValueError('TURNOVER_LIMIT')
    return sorted(orders, key=lambda o: (o['side'] != 'SELL', o['symbol']))

class ShadowEvaluator:
    def __init__(self, provider, account, universe, clock):
        self.provider, self.account, self.universe, self.clock = provider, account, universe, clock
        self.lock = threading.RLock()
        self.history = OrderedDict()
        self.evaluations = 0
        self.provider_observations_read = 0

    def snapshot(self):
        now = self.clock()
        with self.provider.lock:
            status = self.provider.public_status()
            observations = []
            for symbol in sorted(self.universe):
                q = self.provider.latest.get(symbol)
                identity = next((v | {'instrument_key': k} for k, v in self.provider.mapping.items() if v['symbol'] == symbol), {})
                reasons = []
                if not identity or self.provider.mapping_expired(symbol): reasons.append('CURRENT_IDENTITY_UNAVAILABLE_OR_EXPIRED')
                if not status.get('authentication_verified') or not status.get('live_connection_verified'): reasons.append('PROVIDER_NOT_AUTHENTICATED_CONNECTED')
                if status.get('market_state') != 'MARKET_OPEN': reasons.append('MARKET_CLOSED_OR_SESSION_UNQUALIFIED')
                if not q: reasons.append('MISSING_AUTHORIZED_QUOTE')
                else:
                    if q.get('provider') != 'Upstox' or q.get('source_type') != 'LIVE_OR_DELAYED_AUTHORIZED' or q.get('quality') != 'AUTHORIZED_PRIVATE_LTPC': reasons.append('QUOTE_SOURCE_PROVENANCE')
                    if q.get('instrument_key') != identity.get('instrument_key') or q.get('isin') != identity.get('isin') or q.get('series') != 'EQ': reasons.append('QUOTE_IDENTITY_MISMATCH')
                    try:
                        if any(not 0 <= (now - instant(q[t])).total_seconds() <= 30 for t in ('market_timestamp', 'provider_timestamp', 'receive_timestamp')): reasons.append('STALE_OR_FUTURE_QUOTE')
                    except (KeyError, ValueError, TypeError): reasons.append('QUOTE_TIMESTAMPS_INVALID')
                    if not self.provider.eligible(q): reasons.append('PROVIDER_PREFLIGHT_REFUSED')
                observations.append(Observation(symbol=symbol, isin=identity.get('isin'), instrument_key=identity.get('instrument_key'),
                    quote_id=q.get('id') if q else None, provider=q.get('provider') if q else None,
                    source_type=q.get('source_type') if q else None, market_timestamp=q.get('market_timestamp') if q else None,
                    provider_timestamp=q.get('provider_timestamp') if q else None, receive_timestamp=q.get('receive_timestamp') if q else None,
                    price_paise=q.get('price_paise') if q else None, eligible=not reasons, reasons=reasons))
            a = self.account.account()
            portfolio = dict(mode='AUTHORIZED_LIVE', initialized=a.get('initialized', False), epoch=a.get('epoch'), revision=a.get('revision'),
                cash_paise=a.get('cash_paise'), available_paise=a.get('available_paise'), reserved_paise=a.get('reserved_paise'),
                holdings={p['symbol']: p['quantity'] for p in a.get('positions', [])}, snapshot_at=now.isoformat())
        public = {key: status.get(key) for key in ['status', 'configured', 'authentication_verified', 'live_connection_verified', 'market_state', 'observations', 'connection_generation']}
        return now, public, observations, portfolio

    def monitor(self):
        models = catalog()
        now, source, observations, portfolio = self.snapshot()
        with self.lock:
            return dict(mode='SHADOW_ONLY', evaluation_trigger='EXPLICIT_LOCAL_REQUEST', automatic_evaluation=False,
                source=source, observations=[o.model_dump() for o in observations], virtual_portfolio=portfolio,
                model_catalog=models, history_adapter='UNAVAILABLE_NO_ADMITTED_PIT_HISTORY',
                decisions=list(reversed([d.model_dump() for d in self.history.values()])), retention_limit=50,
                evaluations=self.evaluations, actual_provider_observations_read=self.provider_observations_read,
                execution_enabled=False, genuine_recorder='OFF', candidate9='INACTIVE',
                scientific_verdict='Allocation changes established; independent HMM risk reduction and improved returns not established.')

    def evaluate(self, request):
        with self.lock:
            if request.request_id in self.history:
                return self.history[request.request_id]
            models = catalog()
            now, source, observations, portfolio = self.snapshot()
            session = now.astimezone(ZoneInfo('Asia/Kolkata')).date().isoformat()
            source_reasons = sorted({r for o in observations for r in o.reasons})
            strategies = []
            for strategy in IDS:
                requirements = models['strategies'][strategy]
                reasons = ['BLOCKED_MISSING_FEATURE_HISTORY', 'PIT_HISTORY_ADAPTER_NOT_ADMITTED',
                    'PUBLICATION_REVISION_ACTION_IDENTITY_UNIT_AND_CALENDAR_COVERAGE_UNQUALIFIED'] + source_reasons
                if requirements['compatibility_blocker']: reasons.append('BLOCKED_MODEL_INCOMPATIBILITY:' + requirements['compatibility_blocker'])
                if not portfolio['initialized']: reasons.append('VIRTUAL_ACCOUNT_NOT_INITIALIZED')
                status = ('MARKET_CLOSED' if source.get('market_state') == 'MARKET_CLOSED' else
                          'BLOCKED_SOURCE_PROVENANCE' if not source.get('authentication_verified') or not source.get('live_connection_verified') else
                          'BLOCKED_STALE_QUOTE' if 'STALE_OR_FUTURE_QUOTE' in source_reasons else 'BLOCKED_MISSING_FEATURE_HISTORY')
                strategies.append(SignalDecision(strategy_id=strategy, status=status, reasons=reasons,
                    evaluation_timestamp=now.isoformat(), market_session=session if any(o.eligible for o in observations) else None,
                    candidate_local_date=session,
                    feature_coverage=dict(required=requirements['history'], qualified_completed_sessions=0,
                                          history_source='UNAVAILABLE', current_quote_count=sum(o.quote_id is not None for o in observations)),
                    models=[m for m in models['artifacts'] if m['id'] in requirements['artifacts']]))
            inputs = dict(source=source, observations=[o.model_dump() for o in observations], portfolio=portfolio)
            digest = fingerprint(inputs)
            decision = ShadowDecision(decision_id=fingerprint(dict(request_id=request.request_id, evaluated_at=now.isoformat(), source=digest)),
                request_id=request.request_id, evaluated_at=now.isoformat(), source_snapshot_hash=digest, source=source,
                observations=observations, strategies=strategies, virtual_portfolio=portfolio,
                actual_provider_observations_read=sum(o.quote_id is not None and o.provider == 'Upstox' and o.source_type == 'LIVE_OR_DELAYED_AUTHORIZED' for o in observations))
            self.history[request.request_id] = decision
            while len(self.history) > 50: self.history.popitem(last=False)
            self.evaluations += 1
            self.provider_observations_read += decision.actual_provider_observations_read
            return decision
