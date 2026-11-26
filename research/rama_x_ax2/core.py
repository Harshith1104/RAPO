"""Small data-bound AX2 qualification and matched volume ablation.

No sectors,network,credentials,account services or recorder imports. Authentic
archive contents and historical availability are deliberately separate facts.
"""
from pathlib import Path
from datetime import datetime,timezone
from datetime import date as calendar_date
import hashlib,json
import numpy as np
import pandas as pd
from research.rama_rank.core import FEATURES,inputs,labels
from research.rama_x_ax1.research import fit_linear,paired_ic,block_uncertainty,scenario_cost

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/rama_x_ax2/v1'
GAPS=('2017-10-19','2018-11-07','2019-10-27','2020-02-01','2020-11-14','2021-11-04','2022-10-24','2023-11-12')
PILOT=tuple(json.loads((ROOT/'outputs/b4_9/v1/secondary16_cohort.json').read_text()))
SUPPORT=('price_units_supported','volume_units_supported','identity_scope_supported','action_scope_supported','completion_supported')

def read(p):return json.loads(Path(p).read_text())
def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def canonical(v):return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def output(p):
    p=Path(p)
    if not p.resolve().is_relative_to(OUT.resolve()):raise PermissionError('AX2_NAMESPACE_ONLY')
    if p.exists():raise FileExistsError(p)
    p.parent.mkdir(parents=True,exist_ok=True);return p
def save(name,v):
    with output(OUT/name).open('x') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
def frame(name,f):
    p=output(OUT/name)
    if p.suffix=='.parquet':f.to_parquet(p,index=False)
    else:f.to_csv(p,index=False)
def aware(x):
    if x is None or pd.isna(x):return None
    t=pd.Timestamp(x)
    if t.tzinfo is None:raise ValueError('TIMEZONE_REQUIRED')
    return t.tz_convert('UTC')

def availability_bound(row):
    """Direct observation OR supported conservative historical bound is valid.

    A present-day assertion of a schedule is not proof of historical source
    versions. No original download time is intrinsically demanded.
    """
    direct=aware(row.get('observed_at'))
    bound=aware(row.get('availability_upper_bound'))
    if bound is not None:
        if row.get('bound_documented') is not True or row.get('contemporaneous_version_supported') is not True:
            bound=None
    values=[v for v in (direct,bound) if v is not None]
    return min(values) if values else None

def qualified_observation(row,cutoff):
    end=aware(row.get('completed_at'));available=availability_bound(row);cut=aware(cutoff)
    if end is None or available is None or cut is None:return False
    if not end<=available<cut:return False
    if any(row.get(k) is not True for k in SUPPORT):return False
    if not row.get('source_hash_verified') is True:return False
    return True

def preserve_positive_corrections(previous,events,*,scope_start,scope_end,source_supported,complete_export):
    """Never erase a valid positive fact because a different event is unknown.

    All relevant action types exclude affected analytical intervals;none is
    repaired by inferred price/volume factors. Scope-complete absence must be
    explicitly supported;an empty partial response is unknown,not absence.
    """
    start=calendar_date.fromisoformat(scope_start);end=calendar_date.fromisoformat(scope_end)
    if start>end:raise ValueError('INVALID_CORRECTION_SCOPE')
    known={canonical(e):e for e in previous};unknown=[]
    allowed={'dividend','split','bonus','rights','buyback','demerger','merger','identity','basis'}
    for event in events:
        date=event.get('effective_date',event.get('ex_date'))
        if date is None or event.get('type') not in allowed:unknown.append(event);continue
        try:effective=calendar_date.fromisoformat(date)
        except (TypeError,ValueError):unknown.append(event);continue
        if start<=effective<=end and source_supported:known[canonical(event)]=event
    state='KNOWN_CORRECTION' if known else 'VERIFIED_ABSENCE' if source_supported and complete_export and not unknown else 'UNKNOWN'
    return dict(state=state,confirmed=list(known.values()),unknown=unknown,complete_export=complete_export,
                requires_exclusion=bool(known),absence_established=state=='VERIFIED_ABSENCE')

def volume_surprise(volume,returns,compatible):
    if not volume.index.equals(returns.index) or not volume.columns.equals(returns.columns) or not compatible.index.equals(volume.index) or not compatible.columns.equals(volume.columns):raise ValueError('ALIGNED_PANELS_REQUIRED')
    if volume.index.has_duplicates or not volume.index.is_monotonic_increasing:raise ValueError('SESSION_ORDER_REQUIRED')
    if any(not pd.api.types.is_bool_dtype(t) for t in compatible.dtypes):raise ValueError('BOOLEAN_UNIT_MASK_REQUIRED')
    valid=np.isfinite(volume)&(volume>0)&volume.mod(1).eq(0)&compatible
    log=np.log(volume.where(valid));past=log.shift(1).rolling(20,min_periods=20).median()
    ok=valid.rolling(21,min_periods=21).sum().eq(21)
    # ONE new feature only;no interaction block or search after result inspection.
    return (log-past).where(ok).shift(1).rename_axis('decision')

def build_matrices(returns,volumes,unit_ok,evidence):
    if evidence.get('all_observations_qualified') is not True:raise PermissionError('AX2_PIT_INPUTS_REQUIRED')
    if evidence.get('sample_kind') not in ['SYNTHETIC_ONLY','QUALIFIED_HISTORICAL_EXPLORATORY']:raise PermissionError('AX2_SAMPLE_SCOPE')
    if list(returns.columns)!=list(PILOT) or list(returns.columns)!=list(volumes.columns):raise ValueError('FIXED16_ORDER_REQUIRED')
    x,eligible=inputs(returns);eligible.iloc[:190]=False
    x={k:v.where(eligible) for k,v in x.items()};vs=volume_surprise(volumes,returns,unit_ok)
    # Shared input eligibility is frozen before looking at target availability.
    shared=eligible&vs.notna();x={k:v.where(shared) for k,v in x.items()};vs=vs.where(shared)
    y,rank,end=labels(returns,shared)
    return dict(base=x,volume=vs,eligible=shared,target=y,rank=rank,label_end=end,
                B2_features=list(FEATURES),V1_features=list(FEATURES)+['volume_surprise20'])

def matched_experiment(panel,spec):
    """One fixed-alpha chronological ablation;no data-dependent retuning."""
    if spec.get('input_gate_passed') is not True:raise PermissionError('AX2_DATA_GATE_BLOCKED_BEFORE_FIT')
    if spec['ridge_alpha']!=100 or spec['volume_window']!=20 or spec['horizon']!=20:raise ValueError('UNDECLARED_CONFIGURATION')
    x=panel['base'];first=next(iter(x.values()));index=first.index;assets=first.columns
    rows=[];artifacts=[];comparisons=[]
    for year in spec['evaluation_years']:
        train_before=pd.Timestamp(f'{year-2}-01-01')
        # Fixed parameters,unusedvalidation/calibration years are reserved and
        # disclosed;training labels end before validation starts.
        prediction_mask=(index>=pd.Timestamp(f'{year}-01-01'))&(index<=pd.Timestamp(f'{year}-12-31'))
        train_dates=np.repeat(index,len(assets));ends=np.repeat(panel['label_end'].to_numpy(),len(assets))
        base=np.column_stack([x[n].to_numpy().reshape(-1) for n in FEATURES])
        extended=np.column_stack([base,panel['volume'].to_numpy().reshape(-1)])
        target=panel['rank'].to_numpy().reshape(-1);admitted=panel['eligible'].to_numpy().reshape(-1)
        evalrows=np.repeat(prediction_mask,len(assets))&admitted
        model_results={}
        for method,matrix in [('B2',base),('V1',extended)]:
            train=np.isfinite(target)&admitted
            y=np.where(train,target,np.nan)
            e={k:True for k in ['source_hashes_verified','price_basis_supported','identity_scope_supported','actions_complete','action_publication_supported','bar_availability_supported','calendar_completion_supported','volume_units_supported','volume_availability_supported']}
            e['scope']='SYNTHETIC_TEST_ONLY' if spec.get('synthetic') else 'AX1_PIT_EXPLORATORY'
            valid_end=~pd.isna(ends)
            model,diag=fit_linear(matrix[valid_end],y[valid_end],train_dates[valid_end],ends[valid_end],before=train_before,evidence=e,volume=True)
            scores=np.full(len(target),np.nan);scores[evalrows]=model.predict(matrix[evalrows])
            model_results[method]=pd.DataFrame(scores.reshape(first.shape),index=index,columns=assets)
            artifacts.append(dict(year=year,model=method,diagnostics=diag,coefficients=model[-1].coef_.tolist(),intercept=float(model[-1].intercept_),
                scaler_mean=model[-2].mean_.tolist(),scaler_scale=model[-2].scale_.tolist(),imputation=model[0].statistics_.tolist()))
            for i,j in zip(*np.where(np.isfinite(scores.reshape(first.shape)))):
                rows.append(dict(decision=str(index[i].date()),symbol=str(assets[j]),model=method,fold=year,score=float(scores.reshape(first.shape)[i,j]),
                    source_scope='SYNTHETIC_TEST_ONLY' if spec.get('synthetic') else 'QUALIFIED_HISTORICAL_EXPLORATORY'))
        compare=paired_ic(model_results['B2'].loc[prediction_mask],model_results['V1'].loc[prediction_mask],panel['target'].loc[prediction_mask])
        # No universe selection from future availability;missing targets remainNaN.
        comparisons.append(compare.assign(fold=year))
    return pd.DataFrame(rows),artifacts,pd.concat(comparisons) if comparisons else pd.DataFrame(columns=['reference_ic','challenger_ic','delta_ic','fold'])
