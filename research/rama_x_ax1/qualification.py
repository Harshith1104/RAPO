"""Measured existing-data coverage; no retrospective timestamp substitution."""
import json
import os
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from research.nse_direct_a35 import CAPABILITY
from research.nse_direct_a35.data import FreeSourceStore
from research.nse_manual_bhavcopy.parser import parse
from .integrity import ROOT,OUT,read,digest

UNKNOWN_IDENTITIES={'BAJFINANCE','DRREDDY','KOTAKBANK','NESTLEIND'}
TIME_FIELDS={'published_at','publication_time','available_at','first_observed_at','observed_at','retrieved_at'}


def available_before(observed,completed,cutoff):
    """Exact UTC instants; NaT/naive/missing is ineligible,never next-day fiction."""
    if any(pd.isna(x) for x in [observed,completed,cutoff]):return False
    times=[pd.Timestamp(x) for x in [observed,completed,cutoff]]
    if any(x.tzinfo is None for x in times):raise ValueError('TIMEZONE_REQUIRED')
    a,b,c=[x.tz_convert('UTC') for x in times]
    return b<=a<c


def sector_at(records,symbol,session,cutoff):
    if records.empty:return None
    needed={'symbol','sector','effective_from','effective_to','available_at','source_sha256'}
    if not needed.issubset(records):raise ValueError('DATED_SECTOR_SCHEMA_REQUIRED')
    q=records[records.symbol.eq(symbol)].copy()
    q=q[(pd.to_datetime(q.effective_from)<=pd.Timestamp(session))&(pd.to_datetime(q.effective_to)>=pd.Timestamp(session))]
    eligible=[]
    for row in q.to_dict('records'):
        time=pd.Timestamp(row['available_at'])
        if pd.isna(time):continue
        if time.tzinfo is None:raise ValueError('TIMEZONE_REQUIRED')
        h=row['source_sha256'];bound=isinstance(h,str) and len(h)==64 and all(c in '0123456789abcdef' for c in h)
        if time<pd.Timestamp(cutoff) and bound:eligible.append(row)
    if len(eligible)!=1:return None  # overlapping or conflicting source versions require review
    return eligible[0]['sector']


def require_inputs(evidence,*,sector=False,volume=False):
    required=['source_hashes_verified','price_basis_supported','identity_scope_supported','actions_complete',
              'action_publication_supported','bar_availability_supported','calendar_completion_supported']
    if sector:required+=['historical_sector_supported']
    if volume:required+=['volume_units_supported','volume_availability_supported']
    missing=[k for k in required if evidence.get(k) is not True]
    if missing:raise PermissionError('AX1_INPUT_QUALIFICATION_BLOCKED:'+','.join(missing))
    if evidence.get('scope') not in ['AX1_PIT_EXPLORATORY','SYNTHETIC_TEST_ONLY']:raise PermissionError('WRONG_RESEARCH_SCOPE')
    return True


def verify_sources(bindings):
    """A corrected source needs a new immutable experiment version,not erasure."""
    from pathlib import Path
    if not bindings:raise PermissionError('SOURCE_BINDINGS_REQUIRED')
    for name,expected in bindings.items():
        path=Path(name)
        if path.name.startswith('.env') or path.is_symlink() or not path.is_file():raise PermissionError('SOURCE_PATH_REJECTED')
        if digest(path)!=expected:raise ValueError('SOURCE_CORRECTION_REQUIRES_NEW_VERSION')
    return True


def sector_files():
    found=[]
    for base,dirs,files in os.walk(ROOT):
        dirs[:]=[d for d in dirs if d not in {'.venv','node_modules','.git','__pycache__','rama_x_ax1'} and not d.startswith('build')]
        for name in files:
            if any(k in name.lower() for k in ['sector','industry','constituent']) and name.endswith(('.csv','.parquet','.json')):
                found.append(str((__import__('pathlib').Path(base)/name).relative_to(ROOT)))
    return sorted(found)


def inspect_data():
    store=FreeSourceStore();r=store.load_returns(capability=CAPABILITY,as_of='2023-12-31')
    receipt=read(store.run/'ingress_receipt.json');old_gate=read(store.run/'data_audit_gate.json')
    base=ROOT/'research_data/free_sources/v1'
    raw=pd.read_parquet(base/'normalized/raw_exchange_derived_EQ40.parquet')
    raw['date']=pd.to_datetime(raw.date);actions=pd.read_parquet(base/'actions/nse_2017_2023.parquet')
    flags=pd.read_parquet(base/'normalized/return_quality_flags.parquet');flags['date']=pd.to_datetime(flags.date)
    sessions=r.index;symbols=list(r);rows=[];missing=sessions.difference(pd.DatetimeIndex(raw.date.unique()))
    numeric=['open','high','low','close','volume']
    missing_fields=sorted(TIME_FIELDS-set(raw.columns))
    available_fields=sorted(TIME_FIELDS&set(raw.columns))
    # Do not map the 2026 download time backwards onto2017–2023 decisions.
    assert not available_fields,'New timestamp-bearing input requires explicit versioned review'
    for symbol in symbols:
        q=raw[raw.symbol.eq(symbol)].set_index('date').reindex(sessions)
        mask=r[symbol].notna()
        volume=pd.to_numeric(q.volume,errors='coerce')
        valid=np.isfinite(volume)&volume.gt(0)&volume.mod(1).eq(0)
        # This is coverage arithmetic only,not an executed surprise feature.
        safe_volume=volume.where(valid&mask)
        rolling=safe_volume.shift(1).rolling(20,min_periods=20).count().eq(20)&safe_volume.notna()
        a=actions[actions.symbol.eq(symbol)]
        rows.append(dict(symbol=symbol,expected_sessions=len(sessions),source_rows=int(q.close.notna().sum()),
            actual_positive_integer_volume=int(valid.sum()),admitted_exploratory_returns=int(mask.sum()),
            structural_volume_windows=int(rolling.sum()),explicit_identity_chain_unresolved=symbol in UNKNOWN_IDENTITIES,
            distinct_source_isins=int(q['isin'].nunique()),action_records=len(a),
            historical_bar_availability_supported=0,historical_volume_availability_supported=0,
            historical_sector_assignments=0,qualified_AX1_rows=0))
    rawkey=raw.set_index(['date','symbol'])
    required=pd.MultiIndex.from_product([sessions,symbols],names=['session','symbol']).to_frame(index=False)
    keys=pd.MultiIndex.from_arrays([required.session,required.symbol])
    required['raw_record_missing']=~keys.isin(rawkey.index)
    for name in ['bar_availability_missing','session_completion_evidence_missing','action_vintage_scope_missing','dated_sector_assignment_missing','volume_unit_chain_unverified']:
        required[name]=True
    official=[]
    hashes={'cm16JAN2023bhav.csv.zip':'0e6647522a43a0401bb9480e178b94e3d2bf24805011de2dd108e4a54fcabcf3',
            'cm15JUN2023bhav.csv.zip':'872d0bbc89f2575cbafd5f1fc082113228f5487ec4e0c3f8f613c34bb38479f4'}
    for name,expected in hashes.items():
        path=ROOT/name
        if digest(path)!=expected:raise ValueError('ORIGINAL_NSE_HASH_CHANGED')
        data=parse(path.read_bytes(),name,sessions=sessions)
        for row in data['pilot_rows']:
            key=(pd.Timestamp(data['session']),row['symbol']);original=rawkey.loc[key]
            official.append(dict(session=data['session'],symbol=row['symbol'],archive=name,archive_sha256=expected,
                internal_member=data['member'],nse_volume=int(row['volume']),source_volume=int(original.volume),
                volume_exact_match=int(row['volume'])==int(original.volume),isin_match=row['isin']==original['isin'],
                historical_download_time_verified=False,scope='SAMPLED_ARCHIVE_CONTENT_CORROBORATION_ONLY_NOT_PIT_VOLUME_CHAIN'))
    evidence=dict(scope='RETROSPECTIVE_FREE_SOURCE_EXPLORATORY_ONLY',source_hashes_verified=True,
        price_basis_supported=False,identity_scope_supported=False,actions_complete=False,action_publication_supported=False,
        bar_availability_supported=False,calendar_completion_supported=False,historical_sector_supported=False,
        volume_units_supported=False,volume_availability_supported=False)
    catalog=[dict(dataset='Screened close returns',classification='B_VERIFIED_BUT_LIMITED',
        scope='Existing hash-screened retrospective exploratory capability only;not newly PIT-qualified',rows=int(r.count().sum()),hash=digest(store.run/'ingress_receipt.json')),
        dict(dataset='Daily raw OHLCV',classification='B_VERIFIED_BUT_LIMITED',scope='Actual supplied volume and dated quote contents;historical availability and full unit chain unresolved',rows=len(raw),hash=digest(base/'normalized/raw_exchange_derived_EQ40.parquet')),
        dict(dataset='Historical PIT evidence for2017–2023',classification='C_INCOMPLETE_OR_AMBIGUOUS',scope='No per-bar availability or original action-publication fields',rows=0),
        dict(dataset='Historical sector membership',classification='D_UNAVAILABLE',scope='No dated mapping found in repository;current classifications cannot substitute',rows=0),
        dict(dataset='Two original NSE archives',classification='B_VERIFIED_BUT_LIMITED',scope='10sampled pilot rows;ZIP/hash/content proof,not whole-history vintage',rows=len(official)),
        dict(dataset='Authenticated2026evidence',classification='B_VERIFIED_BUT_LIMITED',scope='Current bounded interval support;cannot certify2017–2023or AX1sector mapping',rows=None)]
    summary=dict(schema_version='AX1_DATA_AUDIT_V1',source_run=str(store.run),source_capability=CAPABILITY,
        source_receipt_sha256=digest(store.run/'ingress_receipt.json'),source_gate=old_gate,
        sessions=len(sessions),source_sessions=int(raw.date.nunique()),raw_rows=len(raw),expected_rows=len(required),assets=len(symbols),
        screened_return_observations=int(r.count().sum()),raw_duplicate_keys=int(raw.duplicated(['date','symbol','series']).sum()),
        minimum_date=str(sessions.min().date()),maximum_date=str(sessions.max().date()),
        missing_sessions=[str(d.date()) for d in missing],missing_raw_records=int(required.raw_record_missing.sum()),
        raw_timestamp_fields=available_fields,missing_timestamp_fields=missing_fields,sector_candidate_files=sector_files(),
        qualified_price_rows=0,qualified_sector_rows=0,qualified_volume_rows=0,qualified_OOS_dates=0,
        actions_total=len(actions),actions_for40=int(actions.symbol.isin(symbols).sum()),action_types={str(k):int(v) for k,v in actions.type.value_counts().items()},
        action_publication_fields=sorted(TIME_FIELDS&set(actions.columns)),evidence=evidence,catalog=catalog,
        models_fit=0,verdict='BLOCKED_PIT_AND_SECTOR_QUALIFICATION',
        scope_warning='Existing lower-trust retrospective research permission is preserved;it does not certify historical PIT availability. No B49approval prerequisite was imposed on AX1.',
        data_sources=[dict(path=s['path'],sha256=s['sha256'],filename=s.get('filename')) for s in receipt['sources']])
    return summary,dict(per_asset=pd.DataFrame(rows),required_observations=required,official_volume_checks=pd.DataFrame(official),missing_sessions=pd.DataFrame(dict(session=[str(d.date()) for d in missing],missing_symbols=len(symbols)))),r


def archived_metrics():
    """Recompute already-published scores only; no new forecasting or fitting."""
    path=ROOT/'outputs/b4_3/v2/predictions.parquet';p=pd.read_parquet(path);rows=[]
    for (method,date),q in p.groupby(['model','decision'],sort=True):
        q=q[np.isfinite(q.score)&np.isfinite(q.future_return20)]
        value=None
        if len(q)>=15 and q.score.nunique()>1 and q.future_return20.nunique()>1:value=float(spearmanr(q.score,q.future_return20).statistic)
        rows.append(dict(model=method,decision=str(pd.Timestamp(date).date()),names=len(q),rank_ic=value))
    frame=pd.DataFrame(rows);means=frame.groupby('model').rank_ic.mean().to_dict()
    summary=dict(scope='ARCHIVED_RESULT_REPRODUCTION_ONLY_NOT_AX1_OUT_OF_SAMPLE_EXPERIMENT',
        source=str(path.relative_to(ROOT)),sha256=digest(path),mean_rank_IC={k:float(v) for k,v in means.items()},
        new_model_fits=0,new_predictions=0,selection_exposed=True,
        comparability_to_B1='NOT_COMPARABLE_AS_IDENTICAL_MODELS:archived walk-forward Ridge uses year-specific coefficients;B1is fixed2023artifact',
        comparability_RAMA_X_RAMA_RANK='NOT_COMPARABLE:one-session residual target versus20-session raw price-return target;universe40versus36')
    return summary,frame
