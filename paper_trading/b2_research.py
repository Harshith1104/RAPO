"""Stored-only strategy/HMM projections. Never trains or schedules models."""
import json
import numpy as np
import pandas as pd
from .engine import DomainError

def hmm_archive(adapter):
    base='outputs/nse_a3_4_stage2/v1/'
    pp=base+'filtered_and_next_session_probabilities.parquet';dp=base+'hmm_parameters_and_diagnostics.json'
    # Bind not just the artifact, but the inspected filtering implementation.
    code='research/nse_risk_stage2/hmm.py';filter_code='research/nse_alpha_repair/filtering.py'
    params=adapter.json(dp);d=pd.read_parquet(adapter.checked(pp))
    result=[]
    for model,states in [('H1',2),('H2',3)]:
        q=d[d.model.eq(model)].sort_values('information_through')
        unsupported=q.forecast_session.isna()|q.forecast_session.le(q.information_through)|q.information_through.gt(pd.Timestamp('2023-12-31'))
        excluded_boundary_rows=int(unsupported.sum());q=q.loc[~unsupported].tail(252)
        selected=[x for x in params if x['states']==states and x['fold'] in set(q.fold)]
        if any(x.get('status')!='CONVERGED' or x.get('refit',{}).get('uses_smoothing') is not False for x in selected):raise DomainError('HMM_ARCHIVE','Unsupported historical HMM semantics',503)
        for x in selected:
            if pd.Timestamp(x['refit']['train_end'])>=q[q.fold.eq(x['fold'])].information_through.min():raise DomainError('HMM_ARCHIVE','Invalid refit boundary',503)
        p=q[[f'filtered_{i}' for i in range(states)]].to_numpy()
        if not np.isfinite(p).all() or (p<0).any() or not np.allclose(p.sum(axis=1),1):raise DomainError('HMM_ARCHIVE','Invalid posteriors',503)
        if q.information_through.max()>pd.Timestamp('2023-12-31') or not (q.forecast_session>q.information_through).all():raise DomainError('HMM_ARCHIVE','Incorrect date alignment',503)
        q=q.copy();q['entropy']=-(p*np.log(np.clip(p,1e-300,None))).sum(axis=1)/np.log(states)
        result.append(dict(model=model,states=states,excluded_boundary_rows=excluded_boundary_rows,records=json.loads(q.to_json(orient='records',date_format='iso')),
            parameters=selected,state_semantics='ascending training-only standardized log-variance mean; lower/middle/higher risk, NOT bull/bear labels',
            probability_semantics='filtered_t uses observations through t; forecast_t+1=filtered_t × transition; yearly parameter refits refilter training history'))
    return adapter.envelope(dict(models=result,current_signal='ABSTAIN',reason='Historical 2021–2023 models and exploratory input vintage do not qualify a 2026 forward signal.',
        previous_incremental_value_gate='FAILED; HMM is not a production risk/allocation model',automatic_trading=False),[pp,dp,code,filter_code,'A3_4_STAGE2_GATE_DECISION.md'],'Stage2/v1 historical filtered research')

def allocation(adapter,method):
    if method!='shrinkage_mvo':return adapter.allocation(method)
    wp=adapter.run+'/target_weights.csv';sp=adapter.run+'/solver_diagnostics.csv'
    w=pd.read_csv(adapter.checked(wp));date=w.date.max();w=w[w.date.eq(date)&w.method.eq(method)]
    s=pd.read_csv(adapter.checked(sp));s=s[s.decision_session.eq(date)&s.method.eq(method)]
    if len(w)!=41 or len(s)!=1 or w.symbol.duplicated().any() or not np.isfinite(w.weight).all() or (w.weight<0).any() or abs(w.weight.sum()-1)>1e-7 or w.loc[w.symbol.ne('CASH'),'weight'].max()>.1000001 or s.iloc[0]['status']!='SUCCESS':raise DomainError('ALLOCATION_GATE','Stored vector failed checks',503)
    return adapter.envelope(dict(date=date,method=method,experimental=True,risk_model='Stored Ledoit-Wolf daily covariance',weights=json.loads(w[['symbol','weight']].to_json(orient='records')),
        diagnostics=json.loads(s.to_json(orient='records'))[0],sensitivity='HIGH: shrinkage MVO failed the full promotion gate; illustrative historical weights only',
        order_conversion_enabled=False,refitted=False),[wp,sp,adapter.run+'/gate_decision.json'])

def forward_signal_status():
    return dict(status='ABSTAIN',model_version='Stage2/v1 H1/H2 — historical only',signal_timestamp=None,feature_cutoff=None,
        filtered_probabilities=None,next_session_regime=None,entropy=None,risk_adjustment=None,
        missing_evidence=['current qualified features and publication times','current validated frozen model and convergence evidence',
                          'incremental-value promotion gate','prospective model/input hash and pre-outcome decision registry'],
        modes={'A':'STORED_RESEARCH_PREVIEW','B':'UNAVAILABLE: historical forecasts are not current allocation instructions','C':'DISABLED: no valid forward HMM signal'},
        automated_forward_orders=False)
