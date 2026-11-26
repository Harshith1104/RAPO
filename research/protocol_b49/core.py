"""Monthly prospective policy primitives, independent of broker/account code."""
from datetime import date, timedelta
import math

import numpy as np
import pandas as pd
from scipy.stats import spearmanr, norm

from research.prospective_b45.ledger import instant, sha
from research.rama_rank.core import FEATURES, inputs
from research.nse_data_recovery.controls import digest

MODEL='60575d38a59b9146f96250800518c58138e07c2ab3c904a11396a8c7f976ece4'
VERSION='B49_MONTHLY_EVENT_SCREENED_DYNAMIC40_V1'


def validate_protocol(p, expected_hash):
    if sha(p)!=expected_hash: raise ValueError('PROTOCOL_HASH_MISMATCH')
    if p['processing']['version']!=VERSION or p['model']['artifact_hash']!=MODEL:
        raise ValueError('MODEL_OR_PROCESSING_MISMATCH')
    if p['model']['features']!=FEATURES or p['eligibility']['minimum_stocks']!=15 or p['eligibility']['minimum_history']!=126:
        raise ValueError('FROZEN_FEATURE_OR_MINIMUM_CHANGED')
    pop=p['population']
    if len(pop)!=40 or len({r['symbol'] for r in pop})!=40 or len({r['instrument_key'] for r in pop})!=40:
        raise ValueError('INVALID_FIXED40_POPULATION')
    if any(r['instrument_key']!='NSE_EQ|'+r['isin'] for r in pop): raise ValueError('IDENTITY_KEY_MISMATCH')
    if p['schedule']['rule']!='FIRST_EXCHANGE_SESSION_OF_CALENDAR_MONTH' or p['outcome']['sessions']!=20:
        raise ValueError('SCHEDULE_OR_HORIZON_CHANGED')
    if p['recorder']['state']!='OFF' or p['recorder']['activation_approved'] is not False:
        raise ValueError('ACTIVATION_NOT_PERMITTED_IN_B49')
    for path,h in p['processing']['code_hashes'].items():
        if digest(path)!=h: raise ValueError('PROCESSING_SOURCE_CHANGED')
    if digest(p['model']['file'])!=p['model']['file_sha256']: raise ValueError('MODEL_FILE_CHANGED')


def calendar_rows(calendar):
    rows=calendar['sessions']; dates=[r['date'] for r in rows]
    if not calendar.get('source_refs') or not dates or dates!=sorted(set(dates)):
        raise ValueError('CALENDAR_SOURCE_OR_ORDER_INVALID')
    # Monthly completeness is separately attested; an arbitrary weekday list
    # is not allowed to declare a later day the first session of the month.
    for r in rows:
        date.fromisoformat(r['date'])
        if r['type'] not in ('REGULAR','SPECIAL'): raise ValueError('INVALID_SESSION_TYPE')
        if r.get('start') is not None:
            if not r.get('end') or instant(r['end'])<=instant(r['start']): raise ValueError('INVALID_SESSION_HOURS')
        elif r.get('end') is not None: raise ValueError('PARTIAL_SESSION_HOURS')
    return rows,dates


def decision_window(calendar, signal):
    rows,dates=calendar_rows(calendar)
    if signal not in dates: raise ValueError('SIGNAL_NOT_IN_EXCHANGE_CALENDAR')
    month=signal[:7]
    if month not in calendar.get('complete_months',[]): raise ValueError('MONTH_CALENDAR_NOT_REVIEWED')
    first=next(d for d in dates if d.startswith(month))
    if first!=signal: raise ValueError('NOT_MONTHLY_DECISION_NO_CATCH_UP')
    pos=dates.index(signal)
    if pos<1 or pos+19>=len(dates): raise ValueError('CALENDAR_ENDPOINTS_UNAVAILABLE')
    return rows[pos-1],rows[pos],rows[pos:pos+20]


def ranks(scores):
    """Highest score first; alphabetical symbol resolves selection ties only."""
    if not scores or any(not math.isfinite(v) for v in scores.values()): raise ValueError('INVALID_RANK_VECTOR')
    return sorted(scores,key=lambda s:(-scores[s],s))


def target_weights(scores):
    if len(scores)<15: raise ValueError('TOO_FEW_ELIGIBLE_STOCKS')
    top=ranks(scores)[:10]
    return {s:.09 for s in top}|{'CASH':.10}


def weight_turnover(previous,current):
    # Target-to-target only, no drift, fill, cost or wealth-path assumption.
    if previous is None: return None
    return .5*sum(abs(current.get(s,0)-previous.get(s,0)) for s in set(previous)|set(current))


def evidence_eligible(rows, population, *, start, cutoff, now):
    mapping={r['symbol']:r for r in population}; seen=set(); accepted=[]; excluded=[]
    if len(rows)!=len(population): raise ValueError('MISSING_CANDIDATE_DIAGNOSTIC_ROWS')
    for r in rows:
        s=r['symbol']
        if s not in mapping or s in seen: raise ValueError('UNKNOWN_OR_DUPLICATE_POPULATION_MEMBER')
        seen.add(s); reasons=[]
        if r['instrument_key']!=mapping[s]['instrument_key']: reasons.append('INSTRUMENT_IDENTITY_CHANGED_REVIEW_REQUIRED')
        for name in ['identity','basis','actions']:
            ev=r[name]
            if ev.get('supported') is not True or ev.get('start','9999')>start or ev.get('end','')<cutoff or not ev.get('source_refs'):
                reasons.append(name.upper()+'_INTERVAL_UNSUPPORTED')
        if not r.get('completed_pair') or r.get('cutoff')!=cutoff: reasons.append('CURRENT_COMPLETED_PAIR_MISSING')
        if not r.get('observed_at') or instant(r['observed_at'])>=instant(now): reasons.append('OBSERVATION_NOT_BEFORE_DECISION')
        if r.get('integrity_ok') is not True: reasons.append('RETURN_INTEGRITY_UNRESOLVED')
        if r.get('blockers'): reasons+=r['blockers']
        if reasons: excluded.append(dict(symbol=s,reasons=sorted(set(reasons))))
        else: accepted.append(s)
    return accepted,excluded


def frame_payload(r):
    return dict(dates=[str(t.date()) for t in r.index],symbols=list(r.columns),
                values=[[None if pd.isna(v) else float(v) for v in row] for row in r.to_numpy()])


def make_candidate(p, expected_hash, spec, calendar, returns, evidence, *, signal, now):
    """Pure candidate, no recording. Hash-bound source reviews remain required."""
    validate_protocol(p,expected_hash)
    if sha(spec['artifact'])!=MODEL or spec['feature_names']!=FEATURES: raise ValueError('FROZEN_MODEL_MISMATCH')
    cut,decision,horizon=decision_window(calendar,signal)
    if not decision.get('start') or not cut.get('end') or any(not r.get('end') for r in horizon):
        raise ValueError('CALENDAR_SESSION_HOURS_NOT_VERIFIED')
    if not instant(cut['end'])+timedelta(minutes=30)<instant(now)<instant(decision['start']):
        raise ValueError('OUTSIDE_COMPLETED_CLOSE_PREOPEN_WINDOW')
    if instant(now)<=instant(p['registered_at']): raise ValueError('CANDIDATE_PRECEDES_REGISTRATION')
    if instant(calendar['reviewed_at'])>=instant(now): raise ValueError('CALENDAR_NOT_AVAILABLE_BEFORE_SIGNAL')
    if instant(evidence['reviewed_at'])>=instant(now): raise ValueError('EVIDENCE_REVIEW_NOT_AVAILABLE')
    if not evidence['source_hashes'] or any(digest(path)!=h for path,h in evidence['source_hashes'].items()):
        raise ValueError('SOURCE_EVIDENCE_CHANGED')
    if evidence['returns_hash']!=sha(frame_payload(returns)) or evidence['rows_hash']!=sha(evidence['rows']):
        raise ValueError('UNBOUND_RETURNS_OR_REVIEW')
    _,dates=calendar_rows(calendar); at=dates.index(signal); history=dates[max(0,at-190):at]
    if len(history)!=190: raise ValueError('INSUFFICIENT190_CLOSE_SLOTS')
    if list(returns.index)!=list(pd.to_datetime(history)): raise ValueError('RETURN_CALENDAR_OR_CUTOFF_MISMATCH')
    if not returns.iloc[0].isna().all(): raise ValueError('RETURN_CROSSES_UNREVIEWED_START_BOUNDARY')
    numeric=returns.to_numpy()
    if np.isinf(numeric).any() or (numeric<=-1).any(): raise ValueError('INVALID_RETURN_VALUES')
    assets,excluded=evidence_eligible(evidence['rows'],p['population'],start=history[0],cutoff=cut['date'],now=now)
    anchors=evidence.get('anchor_closes',{})
    if any(s not in anchors or not math.isfinite(anchors[s]) or anchors[s]<=0 for s in assets):
        raise ValueError('COMMITTED_ANCHOR_CLOSE_MISSING')
    if any(s not in returns for s in assets): raise ValueError('QUALIFIED_RETURN_COLUMN_MISSING')
    # Same evidence policy for all40; do not retain B43's unresolved historical
    # identity exclusions forever when their NEW scoped evidence later passes.
    while len(assets)>=15:
        r=returns[assets].reindex(returns.index.append(pd.DatetimeIndex([signal])))
        x,eligible=inputs(r)
        finite=[s for s in assets if bool(eligible.loc[signal,s]) and all(np.isfinite(x[n].loc[signal,s]) for n in FEATURES)]
        if finite==assets: break
        excluded += [dict(symbol=s,reasons=['NONFINITE_FROZEN_FEATURES_OR126_HISTORY']) for s in assets if s not in finite]
        assets=finite
    if len(assets)<15: raise ValueError('TOO_FEW_ELIGIBLE_STOCKS:'+str(len(assets)))
    matrix=np.array([[x[n].loc[signal,s] for n in FEATURES] for s in assets])
    a=spec['artifact']; z=np.c_[np.where(np.isnan(matrix),a['imputation'],matrix),np.isnan(matrix)[:,a['indicator_indices']]]
    y=((z-np.asarray(a['scale_mean']))/np.asarray(a['scale']))@np.asarray(a['coef'])+a['intercept']
    momentum=matrix[:,FEATURES.index('momentum20')]
    if not np.isfinite(y).all(): raise ValueError('NONFINITE_MODEL_OUTPUT')
    scores={s:dict(ridge=float(v),momentum=float(m)) for s,v,m in zip(assets,y,momentum)}
    subgroup=[s for s in p['robustness_cohort'] if s in assets]
    return dict(schema_version='B49_OBSERVATION_CANDIDATE_V1',protocol_hash=expected_hash,
        model_hash=MODEL,processing_version=VERSION,signal_session=signal,cutoff=cut['date'],
        generated_at=instant(now).isoformat(),feature_names=FEATURES,feature_input_hash=sha(dict(assets=assets,matrix=matrix.tolist())),
        population_hash=sha(p['population']),eligible=assets,eligible_count=len(assets),excluded=excluded,
        scores=scores,ridge_order=ranks({s:v['ridge'] for s,v in scores.items()}),
        instrument_keys={r['symbol']:r['instrument_key'] for r in p['population'] if r['symbol'] in assets},
        anchor_closes={s:anchors[s] for s in assets},
        momentum_order=ranks({s:v['momentum'] for s,v in scores.items()}),
        top10_targets=target_weights({s:v['ridge'] for s,v in scores.items()}),
        robustness_eligible=subgroup,robustness_estimable=len(subgroup)>=15,
        outcome_sessions=[r['date'] for r in horizon],calendar_hash=sha(calendar),
        calendar_sessions_at_commit=calendar['sessions'],input_evidence_hash=sha(evidence),
        source_hashes=evidence['source_hashes'],source_observed_at=evidence['reviewed_at'],
        activation=False,trading=False,genuine=False)


def mature(candidate, calendar, observations, *, now):
    """Fixed20 EXCHANGE sessions, partial censoring, no horizon extension.

    Observations: per-stock21 close records(anchor+20), raw screened-admitted
    interval flags, reviewed identity/action/basis coverage and source hashes.
    Missing values remain PENDING until five scheduled sessions after endpoint.
    """
    rows,dates=calendar_rows(calendar); sessions=candidate['outcome_sessions']; anchor=candidate['cutoff']
    endpoint=sessions[-1]
    if endpoint not in dates or anchor not in dates: raise ValueError('CALENDAR_ENDPOINT_REMOVED')
    at=dates.index(anchor)
    if dates[at+1:at+21]!=sessions: raise ValueError('CALENDAR_CHANGED_LABEL_UNSCORABLE')
    end=rows[dates.index(endpoint)].get('end')
    if not end or instant(now)<=instant(end)+timedelta(minutes=30): raise ValueError('OUTCOME_NOT_MATURE')
    pos=dates.index(endpoint); deadline=rows[pos+5].get('end') if pos+5<len(rows) else None
    late=bool(deadline and instant(now)>instant(deadline)+timedelta(minutes=30))
    valid={}; censored={}; pending={}; refs={}
    for s in candidate['eligible']:
        o=observations.get(s,{})
        if o.get('input_revision'): censored[s]='INPUT_REVISED_OR_IDENTITY_INVALIDATED'; continue
        if o.get('instrument_key')!=candidate['instrument_keys'][s]:
            (censored if late else pending)[s]='OUTCOME_IDENTITY_KEY_MISMATCH'; continue
        if not all(o.get(k) is True for k in ['identity_supported','action_coverage_supported','basis_supported']):
            (censored if late else pending)[s]='OUTCOME_IDENTITY_ACTION_BASIS_UNSUPPORTED'; continue
        if o.get('coverage_start','9999')>anchor or o.get('coverage_end','')<endpoint:
            (censored if late else pending)[s]='OUTCOME_INTERVAL_NOT_COVERED'; continue
        bars=o.get('bars',[])
        if ([b.get('date') for b in bars]!=[anchor]+sessions or any(not b.get('stable') for b in bars)):
            (censored if late else pending)[s]='MISSING_SUSPENDED_DELISTED_OR_UNSTABLE_BAR'; continue
        if not o.get('source_hashes') or any(not b.get('observed_at') or instant(b['observed_at'])>=instant(now) for b in bars):
            raise ValueError('OUTCOME_SOURCE_OR_AVAILABILITY_INVALID')
        if not o.get('reviewed_at') or instant(o['reviewed_at'])>=instant(now):
            raise ValueError('OUTCOME_REVIEW_NOT_AVAILABLE')
        if any(digest(path)!=h for path,h in o['source_hashes'].items()): raise ValueError('OUTCOME_SOURCE_CHANGED')
        for b in bars:
            session=rows[dates.index(b['date'])]
            if not session.get('end') or instant(b['observed_at'])<instant(session['end'])+timedelta(minutes=30):
                raise ValueError('OUTCOME_NOT_POST_CLOSE_STABLE')
        if any(not b.get('admitted') for b in bars[1:]): censored[s]='EVENT_OR_QUALITY_SCREENED_RETURN'; continue
        prices=np.array([b.get('close',np.nan) for b in bars],float)
        if prices[0]!=candidate['anchor_closes'][s]:
            censored[s]='COMMITTED_ANCHOR_REVISED'; continue
        if deadline and max([instant(b['observed_at']) for b in bars]+[instant(o['reviewed_at'])])>instant(deadline)+timedelta(minutes=30):
            censored[s]='LATE_EVIDENCE_SENSITIVITY_ONLY'; continue
        if not np.isfinite(prices).all() or prices.min()<=0 or np.max(np.abs(prices[1:]/prices[:-1]-1))>.30:
            censored[s]='PRICE_INTEGRITY_FAILURE'; continue
        valid[s]=float(prices[-1]/prices[0]-1); refs[s]=o['source_hashes']
    result=dict(status='PENDING' if pending else 'MATURED_WITH_CENSORING' if censored else 'MATURED',
        returns=valid,censored=censored,pending=pending,metrics=None,top10_return_NON_EXECUTABLE=None,
        source_lineage=sha(dict(observations=observations,calendar=calendar)),outcome_endpoint=endpoint,
        earliest_clock=instant(end).isoformat(),genuine=False)
    # Evaluate both signals on exactly the same valid names,never reselect top10.
    if not pending and len(valid)>=15:
        metrics={m:float(spearmanr([candidate['scores'][s][m] for s in valid],list(valid.values())).statistic) for m in ['ridge','momentum']}
        if all(np.isfinite(list(metrics.values()))): result['metrics']=metrics|dict(delta_ic=metrics['ridge']-metrics['momentum'],n=len(valid))
        subset=[s for s in candidate['robustness_eligible'] if s in valid]
        result['secondary_fixed16']=dict(n=len(subset),estimable=len(subset)>=15,
            ridge_ic=float(spearmanr([candidate['scores'][s]['ridge'] for s in subset],[valid[s] for s in subset]).statistic) if len(subset)>=15 else None)
        selected=candidate['ridge_order'][:10]
        if all(s in valid for s in selected): result['top10_return_NON_EXECUTABLE']=float(.09*sum(valid[s] for s in selected))
    return result


def monthly_statistics(series, *, minimum=126):
    """One preregistered2-lag HAC and3-calendar-month block CI. No promotion."""
    s=pd.Series(series,dtype=float).sort_index()
    s.index=pd.PeriodIndex(s.index,freq='M')
    if s.index.has_duplicates: raise ValueError('ONE_DECISION_PER_MONTH')
    if len(s): s=s.reindex(pd.period_range(s.index.min(),s.index.max(),freq='M'))
    a=s.to_numpy(); good=np.isfinite(a); n=int(good.sum())
    result=dict(matched_months=n,calendar_slots=len(s),formal_inference=None,decision='INSUFFICIENT_EVIDENCE')
    if n<minimum: return result
    mean=float(a[good].mean()); z=np.where(good,a-mean,0.); var=float(z@z)
    for lag in [1,2]:
        if lag<len(z): var+=2*(1-lag/3)*float(z[lag:]@z[:-lag])
    se=float(np.sqrt(max(var,0))/n)
    windows=np.lib.stride_tricks.sliding_window_view(a,3)
    windows=windows[np.isfinite(windows).all(axis=1)]
    if se<=0 or len(windows)<20: return result
    rng=np.random.default_rng(49); chosen=rng.integers(len(windows),size=(1000,int(np.ceil(n/3))))
    means=windows[chosen].reshape(1000,-1)[:,:n].mean(axis=1); low,high=np.quantile(means,[.025,.975])
    result.update(formal_inference=dict(mean_delta_ic=mean,hac_se=se,hac_p_two_sided=float(2*norm.sf(abs(mean/se))),
        bootstrap_low=float(low),bootstrap_high=float(high),hac_lags_months=2,block_months=3,seed=49,repetitions=1000,family_size=1),
        decision='FIXED_TERMINAL_MANUAL_REVIEW_NO_AUTOMATIC_PROMOTION')
    return result
