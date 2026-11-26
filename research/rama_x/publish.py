"""Public evidence projection; no raw provider payload or credentials."""
import json
import numpy as np
import pandas as pd
from research.nse_data_recovery.controls import json_new,digest
from research.b4.validation import hac
from research.b4.pilot import block_ci
from .data import ROOT
OUT=ROOT/'outputs/b4_2/v2'

def main():
    scores=pd.read_csv(OUT/'forecast_date_metrics.csv');points=pd.read_csv(OUT/'filtered_research_points.csv');alloc=pd.read_csv(OUT/'allocation_diagnostics.csv')
    risks=pd.read_csv(OUT/'reliability_date_metrics.csv');regimes=json.loads((OUT/'hmm_diagnostics.json').read_text())
    comparison=[]
    for model in scores.model.unique():
        d=scores[scores.model.eq(model)]
        comparison.append(dict(model=model,dates=len(d),mse=float(d.mse.mean()),rank_ic=None if d.rank_ic.isna().all() else float(d.rank_ic.mean()),ic_interval=block_ci(d.rank_ic),sensitivity=model.startswith('S_')))
    reliability=dict(target='Squared residual-expert error, NOT market volatility or portfolio returns',conventional_qlike=float(risks.conventional_qlike.mean()),hmm_qlike=float(risks.hmm_qlike.mean()),paired_interval=block_ci(risks.hmm_qlike-risks.conventional_qlike),hac=hac(risks.hmm_qlike-risks.conventional_qlike))
    stability=[]
    for x in regimes:
        a=np.array(x['transition']);k=x['states'];p=points[points.fold.eq(x['fold'])][['p0','p1']].to_numpy();error=None
        if k==2:
            h=1-p@np.diag(a);z=np.column_stack([np.ones(len(p)),p[:,1]])
            error=float(abs(h-z@np.linalg.lstsq(z,h,rcond=None)[0]).max())
        stability.append(dict(fold=x['fold'],states=k,fit_end=x['training_end'],iterations=x['iterations'],persistence=a.diagonal().tolist(),hazard_affine_in_p_max_error=error))
    weights=pd.read_csv(OUT/'theoretical_weights.csv');latest=weights[weights.model.eq('X4')].decision.max()
    common=set.intersection(*[set(alloc[alloc.model.eq(m)&alloc.status.eq('SUCCESS')].decision) for m in alloc.model.unique()])
    allocation=[]
    for model,d in alloc[alloc.decision.isin(common)&alloc.status.eq('SUCCESS')].groupby('model'):
        allocation.append(dict(model=model,paired_dates=len(d),turnover=float(d.turnover.median()),risk_daily=float(np.sqrt(d.variance).median()),effective_holdings=float(d.effective_holdings.median()),cash=float(d.cash.median()),max_weight=float(d.max_weight.max())))
    wide=scores.pivot(index='decision',columns='model',values='mse');sens=[]
    for s in [x for x in wide if x.startswith('S_')]:
        pair=wide[[s,'X4']].dropna();sens.append(dict(model=s,paired_dates=len(pair),delta_mse=block_ci(pair[s]-pair.X4),selected=False))
    json_new(OUT/'sensitivity_comparisons.json',sens)
    result=dict(schema_version='RAMA_X_PUBLIC_V1',label='Exploratory development research; not execution or validated alpha',primary='Residualized HMM hazard/entropy reliability shrinkage',null='No error reduction beyond conventional risk and state controls',evidence_level=0,
        forward_observations=0,forward_state='INACTIVE',current_live_signal=False,coverage=dict(sessions=1733,stocks=40,screened_returns=67336,decision_dates=len(points)),
        comparisons=comparison,hypothesis_tests=json.loads((OUT/'hypothesis_tests.json').read_text()),reliability=reliability,regimes=stability,research_points=points.tail(40).to_dict('records'),allocation_comparisons=allocation,
        latest_allocations=weights[weights.model.eq('X4')&weights.decision.eq(latest)].to_dict('records'),allocation_label='Historical theoretical target: '+str(latest),
        net_return=None,net_excess_return=None,sharpe=None,drawdown=None,costs=None,execution_blocker='Historical price/action and vintage chain unresolved; no share-accounting P&L inferred',
        warnings=['Survivor-selected universe; historical membership unverified','2017–2023 development; exposed 2024–2025 excluded','Hazard is affine in state probabilities under fixed transitions','Positive scalar shrinkage cannot change cross-sectional ranks','Error reliability is not market volatility or alpha','No forward candidate, synthetic fallback or automatic orders'],
        source_hashes={n:digest(OUT/n) for n in ('preregistration.json','forecast_summary.csv','hypothesis_tests.json','filtered_research_points.csv','allocation_diagnostics.csv')})
    json_new(OUT/'public_evidence.json',result)
    json_new(OUT/'public_evidence_manifest.json',dict(schema_version='RAMA_X_PUBLIC_MANIFEST_V1',file='public_evidence.json',sha256=digest(OUT/'public_evidence.json')))

if __name__=='__main__':main()
