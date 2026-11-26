"""Date-level descriptive ICs; dependent inference only at the frozen sample size."""
import numpy as np
from .data import DataChain

def evaluation(store):
    rows=store.events();f=DataChain(store).latest('FREEZE');pred={e['record_hash']:e for e in rows if e['kind']=='PREDICTION' and f and e['payload']['experiment_id']==f['record_hash']}
    invalid={e['payload']['prediction_hash'] for e in rows if e['kind']=='INVALIDATION'};latest={};sources={}
    for e in rows:
        if e['kind']=='BAR':sources[('BAR',e['payload']['instrument_key'],e['payload']['session_date'])]=e['record_hash']
        elif e['kind'] in ('ACTIONS','IDENTITY','CALENDAR'):sources[(e['kind'],e['payload'].get('instrument_key'))]=e['record_hash']
        elif e['kind']=='SCORE' and e['payload']['prediction_hash'] in pred:latest[e['payload']['prediction_hash']]=e
    by_hash={e['record_hash']:e for e in rows};valid={};stale=[]
    for h,e in latest.items():
        if h in invalid:continue
        for ref in e['payload']['outcome_event_hashes']:
            source=by_hash[ref];p=source['payload'];key=('BAR',p['instrument_key'],p['session_date']) if source['kind']=='BAR' else (source['kind'],p.get('instrument_key'))
            if sources.get(key)!=ref:stale.append(h);break
        else:valid[h]=e
    ordered=sorted(valid,key=lambda h:pred[h]['payload']['signal_session']);metrics={}
    for model in ('ridge','momentum'):
        a=np.array([valid[h]['payload']['metrics'][model] for h in ordered]);metrics[model]=dict(mean=float(a.mean()) if len(a) else None,median=float(np.median(a)) if len(a) else None)
    # Nonoverlap is based on actual committed horizon intersections, not every20 available rows.
    nonoverlap=[];last_end=''
    for h in ordered:
        p=pred[h]['payload']
        if p['outcome_sessions'][0]>last_end:nonoverlap.append(h);last_end=p['outcome_sessions'][-1]
    result=dict(schema_version='B45_EVALUATION_V1',namespace='DRY_RUN' if store.test else 'REAL_OBSERVATION',scored_dates=len(ordered),stale_score_predictions=stale,
        minimum_dates=126,metrics=metrics,nonoverlap_dates=len(nonoverlap),formal_inference=None,
        decision='INSUFFICIENT_PROSPECTIVE_EVIDENCE',trading='NOT AUTHORIZED IN B4.5')
    if len(ordered)>=126:
        # Keep gaps on their qualified calendar positions; do not compress sparse scores.
        from research.nse_alpha_stage1.statistics import hac_mean,block_mean_ci
        import pandas as pd
        sessions=list(__import__('research.prospective_b45.data',fromlist=['calendar']).calendar(DataChain(store).latest('CALENDAR')['payload']))
        values={pred[h]['payload']['signal_session']:valid[h]['payload']['metrics']['ridge']-valid[h]['payload']['metrics']['momentum'] for h in ordered}
        first,last=min(values),max(values);s=pd.Series([values.get(d,np.nan) for d in sessions if first<=d<=last],index=pd.to_datetime([d for d in sessions if first<=d<=last]))
        hac=hac_mean(s,lags=40);lo,hi=block_mean_ci(s,block=40,repetitions=1000,seed=45)
        if np.isfinite([hac['hac_p_value'],lo,hi]).all():
            periods=s.groupby(s.index.to_period('Q')).mean().dropna()
            result['formal_inference']=dict(**hac,block_low=float(lo),block_high=float(hi),holm_p=hac['hac_p_value'],family_size=1,period_means={str(k):float(v) for k,v in periods.items()})
            result['decision']='MANUAL_REVIEW_ONLY_NO_AUTOMATIC_PROMOTION'
    return result
