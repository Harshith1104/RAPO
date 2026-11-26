"""Matched risk forecasts and theoretical targets; no execution/account writes."""
import io,json
from datetime import datetime,timezone
import numpy as np
import pandas as pd
from research.b4.pilot import features,fit_regime,block_ci
from research.b4.validation import hac,holm
from research.nse_direct_a35.numerics import estimate,validate_covariance
from research.nse_mvo_stability.optimizer import allocate,Constraints,target_turnover,capped_proportional
from research.nse_data_recovery.controls import json_new,write_new,digest
from .core import mixture,daily_mu
from .data import ROOT,OUT
from .run import csv,stats

def conditional(history,weights,global_cov):
    a=np.asarray(history);p=np.asarray(weights)
    if len(a)<126 or len(a)!=len(p) or not np.isfinite(a).all() or not np.isfinite(p).all():
        raise ValueError('insufficient matched state covariance observations')
    means=[];covariances=[];mass=[]
    for w in p.T:
        n=float(w.sum());effective=float(n*n/(w@w))
        if min(n,effective)<50:raise ValueError('unsupported conditional state')
        mean=w@a/n;z=a-mean;state=(z*w[:,None]).T@z/n
        pooled=(n*state+126*global_cov)/(n+126)
        means.append(mean);covariances.append(validate_covariance(pooled));mass.append(n)
    return np.array(means),np.array(covariances),mass

def qlike(c,y):
    validate_covariance(c)
    if not np.isfinite(y).all():raise ValueError('missing realized risk observation')
    sign,logdet=np.linalg.slogdet(c)
    if sign<=0:raise ValueError('nonpositive covariance determinant')
    return float((logdet+y@np.linalg.solve(c,y))/len(y))

def main():
    cfg=json.loads((OUT/'preregistration.json').read_text())['config']
    # Rank results are intentionally known before this separately frozen risk test.
    json_new(OUT/'risk_preregistration.json',dict(frozen_at=datetime.now(timezone.utc).isoformat(),
        code_sha256=digest(__file__),prior_ranking_sha256=digest(OUT/'ranking_summary.json'),
        comparison='same eligible assets/dates, risk matrices only differ; daily multivariate Gaussian loss; lower better',
        turnover_primary=.9,turnover_sensitivity=.2,
        clarification='Primary Top10 and optimized controls share .9 absolute maximum target distance (90% stock budget). .2 applies only uncertainty sensitivity, not matched ablation. No realized holdings drift is inferred.',
        no_selection_from_risk=True))
    r=pd.read_parquet(OUT/'screened_returns.parquet');pred=pd.read_parquet(OUT/'predictions.parquet')
    pred['decision']=pd.to_datetime(pred.decision)
    cal=json.loads((OUT/'calibration.json').read_text())
    regime,_=features(r);previous={};weights=[];diagnostics=[];riskrows=[];statepoints=[];hdiag=[];failures=[];arrays={}
    months=set(pd.Series(r.index,index=r.index).groupby(r.index.to_period('M')).first())
    for year in cfg['evaluation_years']:
        models={}
        for states in (2,3):
            try:
                conf=dict(hmm_minimum_training_rows=500,hmm_iterations=300,seed=42,hmm_minimum_state_mass=50,hmm_state_prior_rows=126)
                _,_,filtered,diag=fit_regime(regime,r,pd.Timestamp(f'{year-1}-12-31'),states,conf)
                models[states]=(filtered,np.asarray(diag['transition']))
                hdiag.append(dict(fold=year,**diag));csv(f'hmm{states}_{year}_filtered.csv',filtered.reset_index())
            except (ValueError,RuntimeError,np.linalg.LinAlgError) as exc:
                failures.append(dict(fold=year,states=states,status='FIT_REJECTED',reason=str(exc)))
        for date,df in pred[pred.decision.dt.year.eq(year)].groupby('decision'):
            pos=r.index.get_loc(date);cut=r.index[pos-1]
            score=df.pivot(index='symbol',columns='model',values='score')
            # Only PAST coverage controls risk eligibility, before future outcomes.
            history=r.iloc[:pos].tail(756)
            assets=[s for s in score.index if history[s].count()>=600]
            if len(assets)<15:continue
            history=history[assets].dropna()
            if len(history)<126:continue
            score=score.loc[assets];loc=r.columns.get_indexer(assets)
            base,cd=estimate(history.to_numpy(),'ledoit_wolf')
            short=r[assets].iloc[max(0,pos-60):pos].var().to_numpy()
            factor=np.sqrt(np.clip(short/np.diag(base),.25,4))
            vol=validate_covariance(base*np.outer(factor,factor));covs={'plain':base,'vol':vol}
            states_record={}
            for states,(filtered,a) in models.items():
                try:
                    cols=[f'filtered_{k}' for k in range(states)]
                    means,cs,mass=conditional(history,filtered.loc[history.index,cols].to_numpy(),base)
                    q=filtered.loc[cut,cols].to_numpy(float)@a
                    covs[f'hmm{states}']=mixture(q,means,cs)
                    states_record[str(states)]=dict(filtered=filtered.loc[cut,cols].tolist(),next_session=q.tolist(),mass=mass)
                except (ValueError,np.linalg.LinAlgError) as exc:
                    failures.append(dict(decision=str(date.date()),states=states,status='COVARIANCE_REJECTED',reason=str(exc)))
            y=r.iloc[pos][assets].to_numpy()
            if np.isfinite(y).all() and len(covs)==4:
                riskrows.extend(dict(decision=str(date.date()),fold=year,model=name,assets=len(assets),training_rows=len(history),
                                     gaussian_loss=qlike(c,y),basket_variance=float(np.ones(len(assets))@c@np.ones(len(assets))/len(assets)**2),
                                     realized_basket_square=float(y.mean()**2),min_eigenvalue=float(np.linalg.eigvalsh(c).min())) for name,c in covs.items())
            if date not in months:continue
            statepoints.append(dict(decision=str(date.date()),information_through=str(cut.date()),fold=year,states=states_record,
                                    current_live=False,fit_end=f'{year-1}-12-31'))
            # All target methods share the same past-qualified asset set and .9 budget.
            mapping=next(c for c in cal if c['fold']==year and c['model']=='xgb')
            pct=score.xgb.rank(pct=True).to_numpy()-.5
            mu=daily_mu(pct,mapping);se=np.full(len(assets),mapping['residual_sd_20']/20)
            for name in cfg['primary_configurations']:
                prev=previous.get(name,np.zeros(len(r.columns)));pe=prev[loc]
                c=covs.get('hmm2' if name=='F_hmm2' else 'hmm3' if name=='F3_sensitivity' else 'vol' if name=='G_vol' else 'plain')
                if c is None:
                    diagnostics.append(dict(decision=str(date.date()),model=name,status='NO_TARGET',reason='unsupported HMM'));continue
                try:
                    raw=None
                    if name=='universe':raw=np.ones(len(assets))
                    elif name in ('A_momentum','B_ridge','C_xgb','reversal','volmom','signal_weighted'):
                        model={'A_momentum':'momentum','B_ridge':'ridge','C_xgb':'xgb','signal_weighted':'xgb'}.get(name,name)
                        order=np.argsort(-score[model].to_numpy(),kind='stable')[:10]
                        raw=np.zeros(len(assets));raw[order]=1 if name!='signal_weighted' else np.arange(len(order),0,-1)
                    if raw is not None:
                        # Signal weights may require >10 holdings to satisfy cap;
                        # capped proportional never assigns to a zero-score asset.
                        w=capped_proportional(raw,.9,.1)
                        diag=dict(status='SUCCESS',constraint_violation=0,solver_message='closed form capped targets')
                    else:
                        limit=.2 if name=='uncertainty_sensitivity' and prev.sum()>0 else .9
                        config=Constraints(min_exposure=.9,max_exposure=.9,max_weight=.1,max_turnover=limit,
                            turnover_penalty=0 if name in ('D_plain','minimum_variance') else .0001)
                        method='minimum_variance' if name=='minimum_variance' else 'uncertainty_mvo' if name=='uncertainty_sensitivity' else 'regularized_mvo'
                        w,diag=allocate(mu,c,se,pe,np.ones(len(assets),bool),config,method=method)
                    allw=np.zeros(len(r.columns));allw[loc]=w
                    turn=target_turnover(allw,prev)
                    if turn>.9+1e-7 or not np.isclose(w.sum(),.9) or w.min()<-1e-8 or w.max()>.1+1e-7:
                        raise ValueError('full-universe target constraint failure')
                    if name=='uncertainty_sensitivity' and prev.sum() and turn>.2+1e-7:raise ValueError('full-universe sensitivity turnover exceeded')
                    previous[name]=allw
                    weights.extend(dict(decision=str(date.date()),information_through=str(cut.date()),model=name,symbol=s,weight=float(z),cash=float(1-w.sum()),executed=False) for s,z in zip(assets,w))
                    diagnostics.append(dict(decision=str(date.date()),model=name,status='SUCCESS',turnover=turn,risk_daily=float(np.sqrt(w@c@w)),
                        base_risk_daily=float(np.sqrt(w@base@w)),effective_holdings=float(w.sum()**2/(w@w)),cash=float(1-w.sum()),
                        max_weight=float(w.max()),expected_daily_active_return=float(mu@w),constraint_violation=float(diag['constraint_violation']),
                        solver_message=diag['solver_message'],hypothetical_cost_proxy=.0001*20*turn if name not in ('D_plain','minimum_variance') else None,
                        cost_proxy='20-session utility penalty only; NOT statutory fees or realized cost',executed=False))
                except ValueError as exc:diagnostics.append(dict(decision=str(date.date()),model=name,status='NO_TARGET',reason=str(exc)))
            arrays[str(date.date())+'_symbols']=np.asarray(assets)
            for key,c in covs.items():arrays[str(date.date())+'_'+key]=c
        print('Risk/target fold complete',year,'risk rows',len(riskrows),'target records',len(diagnostics),flush=True)
    csv('risk_forecasts.csv',riskrows);csv('theoretical_weights.csv',weights);csv('allocation_diagnostics.csv',diagnostics)
    json_new(OUT/'hmm_diagnostics.json',hdiag);json_new(OUT/'state_points.json',statepoints);json_new(OUT/'risk_failures.json',failures)
    stream=io.BytesIO();np.savez_compressed(stream,**arrays);write_new(OUT/'covariance_forecasts.npz',stream.getvalue())
    risk=pd.DataFrame(riskrows);csv('risk_summary.csv',risk.groupby('model')[['gaussian_loss','basket_variance','realized_basket_square']].mean().reset_index())
    wide=risk.pivot(index='decision',columns='model',values='gaussian_loss').dropna()
    tests=json.loads((OUT/'ranking_tests_pre_risk.json').read_text())
    for base in ('plain','vol'):
        delta=wide.hmm2-wide[base]
        tests.append(dict(hypothesis='hmm2_vs_'+base,mean_loss_difference=float(delta.mean()),**stats(delta),
                          fold_differences={str(k):float(v) for k,v in delta.groupby(pd.to_datetime(delta.index).year).mean().items()}))
    ps=holm([t['hac']['p_value'] if t['hac']['p_value'] is not None else 1. for t in tests])
    for t,p in zip(tests,ps):
        ranking=t['hypothesis'].startswith('xgb')
        direction=1 if ranking else -1
        magnitude=t.get('mean_ic_difference',t.get('mean_loss_difference'))
        t.update(holm_p=float(p),passes=bool(p<.05 and direction*magnitude>=(.01 if ranking else 0) and all(direction*v>0 for v in t['fold_differences'].values())))
    json_new(OUT/'hypothesis_tests.json',tests)
    d=pd.DataFrame(diagnostics);common=set.intersection(*(set(d[d.model.eq(m)&d.status.eq('SUCCESS')].decision) for m in cfg['primary_configurations'] if m!='uncertainty_sensitivity'))
    csv('allocation_summary.csv',d[d.decision.isin(common)&d.status.eq('SUCCESS')].groupby('model')[['turnover','risk_daily','base_risk_daily','effective_holdings','cash','max_weight']].median().reset_index().assign(paired_targets=len(common)))
    json_new(OUT/'forward_status.json',dict(schema_version='RAMA_RANK_FORWARD_V1',state='INACTIVE',candidate_frozen=False,prospective_observations=0,
        shadow_account_created=False,automatic_orders=False,broker_orders=False,
        reason='Ranking must beat both matched controls after correction and all folds; executable price/actions and genuinely new completed bars remain unqualified',
        evidence_level=1 if all(t['passes'] for t in tests[:2]) else 0,
        net_return=None,sharpe=None,cagr=None,execution=False))
    json_new(OUT/'experiment_registry.json',dict(primary_configurations=cfg['primary_configurations'],primary_count=14,
        supervised_training_fits=15,hmm_fits_attempted=6,hmm_fits_accepted=len(hdiag),ranking_dates=int(pd.read_csv(OUT/'rank_ic.csv').decision.nunique()),
        allocation_attempts=len(d),successful_allocations=int(d.status.eq('SUCCESS').sum()),risk_paired_dates=len(wide),
        previous_incomplete_attempt='v1: five supervised training fits, one outer year generated but not scored/published; retained, not hidden',
        post_result_trials=0,optional_ranker=False,rf_branch=False,executed_trades=0,pnl=None))
    print(json.dumps(tests,indent=2));print('paired target dates',len(common),flush=True)

if __name__=='__main__':main()
