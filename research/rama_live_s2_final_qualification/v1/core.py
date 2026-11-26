"""Read-only raw-history admission and frozen calibration contracts."""
import csv
import io
import json
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import pandas as pd
from research.rama_live_s2_reconciliation.v1.core import ROOT,digest,read

OUT=ROOT/'outputs/rama_live_s2_final_qualification/v1'
PRIOR=ROOT/'outputs/rama_live_s2_reconciliation/v1'
HISTORY=ROOT/'outputs/rama_live_covariance_extension/v1'
RANK=ROOT/'outputs/rama_live_cutoff_extension/v1'
EXPECTED_MODEL='e4e785284479ef8774b148ab28450286f63fe098a9bbc35e3af38fddb2b8adc1'
EXPECTED_CALIBRATION='70cdd360cb11e2e5545507b603f6ca034ce322fee0abb9b73ca9f59b12dd6475'


def now():return datetime.now(timezone.utc).isoformat()


def save(name,value):
    with(OUT/name).open('x')as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n')


def ref(path):return dict(path=str(path.relative_to(ROOT)),sha256=digest(path))


def parse_official(path,sessions):
    raw=Path(path).read_bytes();reader=csv.DictReader(io.StringIO(raw.decode('utf-8-sig')),strict=True)
    header=[k.strip()for k in reader.fieldnames or []]
    needed=['Symbol','Series','Date','Prev Close','Open Price','High Price','Low Price','Close Price','Total Traded Quantity']
    if len(set(header))!=len(header)or not set(needed).issubset(header):raise ValueError('OFFICIAL_HEADER')
    rows=[];seen=set()
    for original in reader:
        if None in original or None in original.values():raise ValueError('OFFICIAL_ROW_SHAPE')
        row={k.strip():v.strip()for k,v in original.items()}
        if row['Symbol']!='HDFCBANK'or row['Series']!='EQ':raise ValueError('SYMBOL_SERIES_CONFLICT')
        date=datetime.strptime(row['Date'],'%d-%b-%Y').date().isoformat()
        if date in seen or date not in sessions or date>'2026-10-30':raise ValueError('SESSION_DUPLICATE_MISSING_OR_FUTURE')
        seen.add(date)
        values={k:float(row[v].replace(',',''))for k,v in [('open','Open Price'),('high','High Price'),('low','Low Price'),('close','Close Price'),('volume','Total Traded Quantity'),('prev_close','Prev Close')]}
        if not all(np.isfinite(v)for v in values.values())or min(values.values())<=0:raise ValueError('INVALID_NUMERIC_SOURCE')
        if values['volume']%1 or not values['low']<=min(values['open'],values['close'])<=max(values['open'],values['close'])<=values['high']:
            raise ValueError('INVALID_PRICE_VOLUME_STRUCTURE')
        rows.append(dict(session=date,symbol='HDFCBANK',series='EQ',**values))
    if seen!=set(sessions):raise ValueError('OFFICIAL_SESSION_COVERAGE_INCOMPLETE')
    return pd.DataFrame(rows).set_index('session').sort_index()


def reference_agreement(official,point):
    row=official.loc[point['session']]
    return all(float(row[k])==float(point[k])for k in ['open','high','low','close','volume'])


def return_share_segment(date,previous,transitions):
    """No accepted return may bridge an effective share-unit/identity change."""
    return not any(previous<event['effective_date']<=date for event in transitions)


def verify_clock(rank,at):
    deadline=datetime.fromisoformat(rank['signal_session']+'T09:15:00+05:30')
    stamp=datetime.fromisoformat(rank['evaluated_at'])
    if rank['cutoff']!='2026-10-30'or rank['signal_session']!='2026-11-02'or not stamp<=at<deadline:
        raise ValueError('SAVED_SIGNAL_NOT_ELIGIBLE_AT_ACTUAL_DECISION')


def covariance_gate(returns,symbols,source_ready):
    from research.rama_live_covariance_extension.v1.core import risk_counts
    counts=risk_counts(returns,symbols)
    counts['source_admitted']=source_ready
    counts['status']='QUALIFIED'if counts['status']=='QUALIFIED'and source_ready else'BLOCKED'
    return counts


def calibration_gate(model_path,calibration_path,freeze,symbols,population,source_ready):
    if digest(model_path)!=EXPECTED_MODEL or digest(calibration_path)!=EXPECTED_CALIBRATION:
        raise ValueError('FROZEN_MODEL_OR_CALIBRATION_HASH_CHANGED')
    from research.rama_rank.core import FEATURES
    model=read(model_path)
    if freeze['feature_names']!=FEATURES or any(freeze['artifact'][k]!=v for k,v in model.items()):
        raise ValueError('MODEL_FEATURE_ORDER_OR_PREPROCESSING_MISMATCH')
    if set(symbols)-set(freeze['universe'])or any(population.get(s,0)<=0 for s in symbols):
        raise ValueError('CURRENT_POPULATION_NOT_REPRESENTED')
    row=next(r for r in read(calibration_path)if r['fold']==2023 and r['model']=='ridge')
    if row['units']!='daily_decimal_active_price_return'or row['horizon']!=20 or row['shrinkage']!=.1:
        raise ValueError('CALIBRATION_UNITS_HORIZON_SHRINKAGE')
    if row['training_end']!='2020-11-13'or row['calibration_end']!='2022-12-30':
        raise ValueError('CALIBRATION_ENDPOINT_MISMATCH')
    if not np.isfinite(row['slope_20'])or row['slope_20']<=0:raise ValueError('CALIBRATION_SCALE_DIRECTION_CHANGED')
    return dict(status='QUALIFIED_FROZEN_MAP_APPLICATION'if source_ready else'BLOCKED_SOURCE_BASIS',
        candidate=row,model_file_sha256=digest(model_path),calibration_file_sha256=digest(calibration_path),
        model_hash=freeze['artifact_hash'],feature_order=list(FEATURES),same_saved_preprocessing=True,
        population_counts=population,all_current_members_represented=True,
        minimum_calibration_cross_section=15,maximum_calibration_cross_section=35,
        mean_vector=None,application_requires_new_fit=False,requires_current_future_labels=False,
        current_accuracy_or_alpha_established=False,
        empirical_transport_assumptions=['Conditional rank-to-active-return relationship may drift in2026',
            'Fixed survivor cohort is not independently historical listing-universe qualified',
            'First-order daily conversion and frozen shrinkage are model assumptions, not realized returns'],
        scope='Frozen forward computational SHADOW_ONLY application on same source/target convention; no accuracy or profitability certification')


def estimate_and_allocate(rank,calibration,covariance,returns,at):
    verify_clock(rank,at)
    if calibration['status']!='QUALIFIED_FROZEN_MAP_APPLICATION'or covariance['status']!='QUALIFIED':
        return dict(status='BLOCKED',weights=None,estimator_calls=0,optimizer_calls=0)
    symbols=rank['eligible_symbols']
    if list(returns.columns)!=symbols or covariance_gate(returns,symbols,True)['status']!='QUALIFIED':
        raise ValueError('FINAL_RETURN_ALIGNMENT_OR_COUNT_CHANGED')
    if calibration['model_hash']!=rank['model_hash']:raise ValueError('MEAN_MODEL_MISMATCH')
    from research.rama_rank.core import daily_mu
    from research.nse_direct_a35.numerics import estimate
    from research.nse_mvo_stability.optimizer import allocate,Constraints
    history=returns.tail(756).dropna()
    matrix,diagnostics=estimate(history.to_numpy(),'ledoit_wolf')
    scores=pd.Series(rank['scores']).reindex(symbols)
    means=daily_mu(scores.rank(pct=True).to_numpy()-.5,calibration['candidate'])
    weights,solver=allocate(means,matrix,np.zeros(len(symbols)),np.zeros(len(symbols)),np.ones(len(symbols),bool),
        Constraints(min_exposure=.9,max_exposure=.9,max_weight=.1,gamma=10,l2=.02,max_turnover=.9,turnover_penalty=.0001),
        method='regularized_mvo')
    if not np.isfinite(weights).all()or min(weights)<-1e-8 or max(weights)>.10000001 or abs(sum(weights)-.9)>1e-7:
        raise ValueError('FROZEN_WEIGHT_CONSTRAINT_VIOLATION')
    return dict(status='SHADOW_READY',weights=dict(zip(symbols,map(float,weights))),cash=float(1-sum(weights)),
        mu=means.tolist(),covariance=matrix.tolist(),covariance_diagnostics=diagnostics,solver=solver,
        expected_daily_active_return=float(means@weights),risk_daily=float(np.sqrt(weights@matrix@weights)),
        stock_hhi=float(weights@weights),estimator_calls=1,optimizer_calls=1,orders=0)
