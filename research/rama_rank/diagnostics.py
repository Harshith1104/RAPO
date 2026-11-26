"""Descriptive post-run audits only: no extra fit, selection or strategy trial."""
import json
import numpy as np
import pandas as pd
from research.nse_data_recovery.controls import json_new,write_new,digest
from .data import OUT

def main():
    p=pd.read_parquet(OUT/'predictions.parquet');scores=pd.read_csv(OUT/'rank_ic.csv')
    stability=[]
    for model,g in p.groupby('model'):
        previous=None
        for date,d in g.groupby('decision',sort=True):
            top=set(d.sort_values(['score','symbol'],ascending=[False,True]).head(10).symbol)
            stability.append(dict(decision=date,model=model,top10_retained_fraction=None if previous is None else len(top&previous)/10,
                jaccard=None if previous is None else len(top&previous)/len(top|previous),past_eligible=len(d),future_labels=int(d.target_rank.notna().sum())))
            previous=top
    write_new(OUT/'ranking_stability.csv',pd.DataFrame(stability).to_csv(index=False).encode())
    ic=scores.pivot(index='decision',columns='model',values='rank_ic')
    non=set(scores[scores.nonoverlap].decision);d=ic.loc[ic.index.isin(non)]
    # n=26 is too short for our >=50 date asymptotic/CI policy. Report means,
    # chronological signs and explicit non-estimability, not an IID p-value.
    nonoverlap=dict(dates=len(d),means={k:float(v) for k,v in d.mean().items()},
        xgb_minus_ridge=float((d.xgb-d.ridge).mean()),xgb_minus_momentum=float((d.xgb-d.momentum).mean()),
        interval=None,p_value=None,reason='Only26 nonoverlapping dates; no asymptotic or IID significance claimed')
    json_new(OUT/'nonoverlap_sensitivity.json',nonoverlap)
    important=pd.read_csv(OUT/'feature_importance.csv')
    importance=important.pivot(index='feature',columns='fold',values='importance')
    json_new(OUT/'feature_stability.json',dict(top_features={str(y):important[important.fold.eq(y)].nlargest(5,'importance').feature.tolist() for y in important.fold.unique()},
        gain_rank_correlation=importance.corr(method='spearman').to_dict(),permutation_not_run=True))
    csv=scores.pivot(index='decision',columns='model',values='top_bottom20_diagnostic').dropna()
    json_new(OUT/'label_spread_diagnostic.json',dict(common_complete_dates=len(csv),
        means={k:float(v) for k,v in csv.mean().items()},label='unexecuted20-session top-minus-bottom10 analytical price-label diagnostic; no compounded returns',
        selection='require every selected top/bottom label for every model; outcome-availability selection remains; not a strategy performance estimator'))
    split=pd.read_csv(OUT/'walk_forward_splits.csv')
    ordering=all(pd.Timestamp(z.training_label_last)<pd.Timestamp(z.validation_first) and pd.Timestamp(z.validation_label_last)<pd.Timestamp(z.calibration_first) and pd.Timestamp(z.calibration_label_last)<pd.Timestamp(z.outer_first) for z in split.itertuples())
    q=pd.read_csv(OUT/'allocation_diagnostics.csv');ok=q[q.status.eq('SUCCESS')]
    audit=dict(chronological_label_purge_passed=ordering,minimum_training_dates=int(split.train_dates.min()),
        score_min=float(p[p.model.eq('xgb')].score.min()),score_max=float(p[p.model.eq('xgb')].score.max()),
        minimum_risk_eigenvalue=float(pd.read_csv(OUT/'risk_forecasts.csv').min_eigenvalue.min()),
        maximum_target_constraint_violation=float(ok.constraint_violation.max()),maximum_weight=float(ok.max_weight.max()),
        min_cash=float(ok.cash.min()),max_cash=float(ok.cash.max()),maximum_target_turnover=float(ok.turnover.max()),
        no_executed_targets=not bool(p.executed.any()),all_label_information_precedes_decision=bool((pd.to_datetime(p.information_through)<pd.to_datetime(p.decision)).all()),
        synthetic_history=False,financial_metrics_computed=False,
        source_hashes={n:digest(OUT/n) for n in ('predictions.parquet','risk_forecasts.csv','allocation_diagnostics.csv','walk_forward_splits.csv')})
    json_new(OUT/'numerical_audit.json',audit)
    print(json.dumps(audit,indent=2));print(json.dumps(nonoverlap,indent=2))

if __name__=='__main__':main()
