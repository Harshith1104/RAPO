"""Explain scoped capabilities without promoting historical or execution evidence."""
from collections import Counter
from .data import DataChain,calendar
from .ledger import instant

def readiness(store):
    data=DataChain(store);events=store.events();f=data.latest('FREEZE');cal=data.latest('CALENDAR');now=instant(store.now())
    schedule=calendar(cal['payload']) if cal else {};dates=list(schedule)
    future=[d for d in dates if instant(schedule[d]['start'])>now]
    signal=future[0] if future else None;at=dates.index(signal) if signal else len(dates)
    history=dates[max(0,at-190):at];last={}
    for e in events:
        if e['kind']=='BAR':last[(e['payload']['instrument_key'],e['payload']['session_date'])]=e
    table=[]
    for symbol,key in (f['payload']['universe'] if f else {}).items():
        scope_start=history[0] if history else '0000-01-01';cut=history[-1] if history else '9999-12-31'
        reasons,identity,actions=data.scoped(key,scope_start,cut,now)
        bars=[e['payload'] for (k,d),e in last.items() if k==key and d in history and e['payload']['completion_status']=='STABLE_COMPLETED']
        if len(bars)<127:reasons.append('INSUFFICIENT_QUALIFIED_LOOKBACK')
        if at<128:reasons.append('INSUFFICIENT_CALENDAR_LOOKBACK')
        if not signal:reasons.append('NO_QUALIFIED_NEXT_SESSION')
        table.append(dict(symbol=symbol,instrument_key=key,window_start=scope_start,window_end=cut,
            completed_bars=len(bars),current_identity=identity is not None,identity_history_supported='IDENTITY_CHAIN_UNSUPPORTED' not in reasons,
            actions_supported=not any('ACTION' in r for r in reasons),reasons=reasons,
            training_features='NOT REQUALIFIED: frozen historical vendor model only',current_forecast_features='BLOCKED' if reasons else 'REQUIRES_FEATURE_CHECK',
            future_ranking_labels='PENDING_20_QUALIFIED_SESSIONS',historical_executed_returns='BLOCKED',prospective_observation='BLOCKED' if reasons else 'REQUIRES_FEATURE_CHECK'))
    from .service import ResearchService
    eligible=[];feature_check='MODEL_OR_NEXT_SESSION_MISSING'
    if f and signal:
        try:
            result=ResearchService(store).features(f['payload'],signal);eligible=result['assets'];feature_check='FEATURES_READY'
        except ValueError as exc:feature_check=str(exc)
    for row in table:
        if row['symbol'] in eligible:
            row['current_forecast_features']='QUALIFIED_FOR_FROZEN_RESEARCH_INFERENCE';row['prospective_observation']='REQUIRES_EXPLICIT_OPERATOR_OPT_IN'
    for symbol in ('BAJFINANCE','DRREDDY','KOTAKBANK','NESTLEIND'):
        if not any(r['symbol']==symbol for r in table):table.append(dict(symbol=symbol,instrument_key=None,completed_bars=0,current_identity=False,identity_history_supported=False,actions_supported=False,
            reasons=['EXCLUDED_UNRESOLVED_ARCHIVED_CURRENT_ISIN'],training_features='EXCLUDED',current_forecast_features='BLOCKED',future_ranking_labels='BLOCKED',historical_executed_returns='BLOCKED',prospective_observation='BLOCKED'))
    source=Counter(e['kind'] for e in events)
    return dict(schema_version='B45_READINESS_V1',signal_session=signal,feature_cutoff=history[-1] if history else None,
        eligible_stocks=len(eligible),eligible_cross_section=len(eligible)>=15,minimum_stocks=15,minimum_history=126,
        instruments=table,source_events=source['SOURCE'],source_failures=source['SOURCE_FAILURE'],
        policy='Readiness table is conservative diagnostics, never an execution capability',
        feature_check=feature_check)
