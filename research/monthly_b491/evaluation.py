"""Read-only monthly evidence extraction and one fixed terminal analysis."""
import math
import numpy as np
import pandas as pd

from research.protocol_b49.core import monthly_statistics,weight_turnover
from research.prospective_b45.ledger import instant
from research.nse_data_recovery.controls import digest


def sources_intact(*groups):
    """Recheck bound bytes, not merely the hashes saved in a prior assessment."""
    try:
        return all(digest(path)==h for group in groups for path,h in group.items())
    except OSError:
        return False


def evaluate(events,protocol,protocol_hash,*,now,namespace):
    predictions=[e for e in events if e['kind']=='B491_PREDICTION' and e['payload']['protocol_hash']==protocol_hash]
    empty=dict(namespace=namespace,genuine_predictions=0 if namespace=='SYNTHETIC_QA' else len(predictions),
               mean_ridge_ic=None,mean_momentum_ic=None,mean_delta_ic=None,formal_inference=None,
               primary_decision='INSUFFICIENT_EVIDENCE',trading=False,pnl=None)
    if not predictions:return empty|dict(status='NO_GENUINE_PREDICTIONS',dates=[],matched_months=0)
    latest={}
    for e in events:
        if e['kind']=='B491_OUTCOME' and e['payload']['protocol_hash']==protocol_hash:
            latest[e['payload']['prediction_hash']]=e
    rows=[];series={};pending=0;nonoverlap=[];last_end='';previous_target=None;previous_month=None
    for pred in sorted(predictions,key=lambda e:e['payload']['signal_session']):
        p=pred['payload'];out=latest.get(pred['record_hash']);o=out['payload'] if out else None
        month=pd.Period(p['signal_session'],freq='M')
        if str(month) in series:raise ValueError('DUPLICATE_MONTHLY_COMMITMENTS')
        series[str(month)]=np.nan
        metrics=o.get('metrics') if o else None
        reason=None
        if o and (o.get('input_revision_invalidated') or o['status']=='REVISION_SENSITIVITY_ONLY'):
            metrics=None;reason='INVALIDATED_OR_REVISION_SENSITIVITY_ONLY'
        if not sources_intact(p.get('source_hashes',{}),o.get('source_versions',{}) if o else {}):
            metrics=None;reason='SOURCE_HASH_CHANGED_OR_UNAVAILABLE'
        if any(not all(m in p['scores'].get(s,{}) and math.isfinite(p['scores'][s][m]) for m in ['ridge','momentum']) for s in p['eligible']):
            metrics=None;reason='COMPARATOR_OMISSION_OR_NONFINITE_COMMITTED_SCORE'
        if o and o.get('outcome_endpoint')!=p['outcome_sessions'][-1]:metrics=None;reason='MIXED_ENDPOINT'
        if metrics and (metrics.get('n',0)<15 or not np.isfinite([metrics.get('ridge',np.nan),metrics.get('momentum',np.nan),metrics.get('delta_ic',np.nan)]).all()):
            metrics=None;reason='INVALID_MATCHED_METRIC'
        if metrics:
            series[str(month)]=metrics['delta_ic']
            if p['outcome_sessions'][0]>last_end:
                nonoverlap.append(dict(signal_session=p['signal_session'],delta_ic=metrics['delta_ic']))
                last_end=p['outcome_sessions'][-1]
        elif o is None or o.get('pending'):pending+=1
        consecutive=previous_month is not None and month.ordinal==previous_month.ordinal+1
        turnover=weight_turnover(previous_target,p['top10_targets']) if consecutive else None
        previous_target=p['top10_targets'];previous_month=month
        rows.append(dict(signal_session=p['signal_session'],prediction_hash=pred['record_hash'],
            forecast_commit_at=pred['created_at'],cutoff=p['cutoff'],model_hash=p['model_hash'],
            protocol_hash=protocol_hash,processing_hash=p.get('processing_hash'),eligible_count=p['eligible_count'],
            maturity_assessment_at=out['created_at'] if out else None,outcome_endpoint=p['outcome_sessions'][-1],
            metrics=metrics,censored=o.get('censored',{}) if o else {},pending=o.get('pending',{}) if o else {s:'NOT_YET_ASSESSED' for s in p['eligible']},
            unscorable_reason=reason,secondary16=o.get('secondary_fixed16') if o and metrics else None,
            top10_NON_EXECUTABLE=o.get('top10_return_NON_EXECUTABLE') if o and metrics else None,
            target_weight_turnover_NON_EXECUTABLE=turnover,source_versions=o.get('source_versions',{}) if o else {}))
    first=min(pd.Period(e['payload'].get('approved_first_signal',e['payload']['signal_session']),freq='M') for e in predictions)
    last_elapsed=pd.Period(instant(now).astimezone(__import__('zoneinfo').ZoneInfo('Asia/Kolkata')).date(),freq='M')
    last=max(max(pd.Period(k,freq='M') for k in series),last_elapsed)
    slots=pd.period_range(first,last,freq='M')[:180]
    grid=pd.Series([series.get(str(m),np.nan) for m in slots],index=slots)
    matched=int(grid.notna().sum());statistics=None
    if matched>=126:
        stop=np.flatnonzero(grid.notna().cumsum().to_numpy()>=126)[0]
        terminal=grid.iloc[:stop+1]
        statistics=monthly_statistics({str(k):v for k,v in terminal.items()})
        grid=terminal;matched=int(grid.notna().sum())
    elif len(slots)>=180:
        statistics=dict(decision='INSUFFICIENT_EVIDENCE_AT180_MONTH_CAP',formal_inference=None)
    chosen=[r for r in rows if r['metrics'] and pd.Period(r['signal_session'],freq='M') in grid.index]
    status='EVALUATION_AVAILABLE' if statistics and statistics.get('formal_inference') else 'PREDICTIONS_PENDING_MATURITY' if not chosen and pending else 'INSUFFICIENT_MATURED_OBSERVATIONS'
    return empty|dict(status=status,dates=rows,matched_months=matched,scheduled_month_slots=len(slots),
        committed_dates=len(predictions),matured_label_count=sum(len(latest[p['record_hash']]['payload']['returns']) for p in predictions if p['record_hash'] in latest),
        censored_label_count=sum(len(latest[p['record_hash']]['payload']['censored']) for p in predictions if p['record_hash'] in latest),
        mean_ridge_ic=float(np.mean([r['metrics']['ridge'] for r in chosen])) if chosen else None,
        mean_momentum_ic=float(np.mean([r['metrics']['momentum'] for r in chosen])) if chosen else None,
        mean_delta_ic=float(grid.dropna().mean()) if matched else None,
        formal_inference=statistics.get('formal_inference') if statistics else None,
        primary_decision=statistics.get('decision') if statistics else 'INSUFFICIENT_EVIDENCE',
        nonoverlap_sensitivity=nonoverlap,fixture_inference_not_genuine_evidence=namespace=='SYNTHETIC_QA')
