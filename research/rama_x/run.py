"""Frozen-budget walk-forward hypothesis and numerical allocation study."""
import json,platform
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import pandas as pd
from research.nse_data_recovery.controls import digest,json_new,write_new
from research.b4.validation import hac,holm
from research.b4.pilot import block_ci
from research.nse_direct_a35.numerics import estimate
from research.nse_mvo_stability.optimizer import allocate,Constraints,capped_proportional,target_turnover
from .data import ROOT,OUT as INGRESS
OUT=ROOT/'outputs/b4_2/v2'
from .model import residual_experts,fit_hmm,train_experts,forecast_variants

def csv(name,rows):write_new(OUT/name,pd.DataFrame(rows).to_csv(index=False).encode())

def main():
    for name in ('screened_returns.parquet','input_binding.json','data_repair.json','acquisition.json'):
        write_new(OUT/name,(INGRESS/name).read_bytes())
    json_new(OUT/'revision_record.json',dict(previous='outputs/b4_2/v1',reason='Strict-window sensitivity had fewer than 126 completed calibration rows; record rejection instead of aborting all controls.',
        prior_outer_evaluation_completed=False,thresholds_unchanged=True,previous_preregistration_sha256=digest(INGRESS/'preregistration.json')))
    config=json.loads((Path(__file__).parent/'protocol.json').read_text())
    sources={str(p.relative_to(ROOT)):digest(p) for p in sorted((Path(__file__).parent).glob('*.py'))}
    json_new(OUT/'preregistration.json',dict(config=config,frozen_at=datetime.now(timezone.utc).isoformat(),code_sha256=sources,
        hypothesis_sha256=digest(ROOT/'B4_2_RAMA_X_HYPOTHESIS_REGISTER.md'),data_sha256=digest(OUT/'screened_returns.parquet')))
    r=pd.read_parquet(OUT/'screened_returns.parquet');s,target,beta,c,regime=residual_experts(r)
    y=target.to_numpy();enddates=pd.Series(r.index,index=r.index).shift(-2)
    score=[];risk=[];hdiag=[];models=[];trials=[];allocations=[];adiag=[];points=[];previous={};skips=[]
    for year in config['evaluation_years']:
        cal=(r.index.year==year-1)&enddates.le(f'{year-1}-12-31').to_numpy()
        first=cal&(r.index.month<=6);second=cal&(r.index.month>6)
        last_first=np.flatnonzero(first)[-1];first[max(0,last_first-1):last_first+1]=False
        cv=[]
        for penalty in config['ridge_grid_training_only']:
            coeff=train_experts(s,y,first,penalty);v=np.einsum('nsi,i->ns',s[second],coeff)*.1
            loss=float(np.nanmean((v-y[second])**2));cv.append((loss,penalty));trials.append(dict(fold=year,kind='TRAIN_ONLY_RIDGE',penalty=penalty,loss=loss,selection_period=f'{year-1} Jul-Dec'))
        penalty=min(cv)[1]
        try:p,h,e,hd=fit_hmm(regime,r,year,2)
        except (ValueError,RuntimeError,np.linalg.LinAlgError) as ex:
            skips.append(dict(fold=year,status='HMM_REJECTED_NO_HMM_CONTRIBUTION',reason=str(ex)));continue
        hdiag.append(dict(fold=year,**hd));mu,rel,md=forecast_variants(s,y,c.to_numpy(),p,h,e,cal,penalty)
        models.append(dict(fold=year,penalty=penalty,calibration_year=year-1,**md))
        # Three predeclared sensitivities are never used for candidate selection.
        variants={}
        try:
            pp,hh,ee,dd=fit_hmm(regime,r,year,3);mm,_,_=forecast_variants(s,y,c.to_numpy(),pp,hh,ee,cal,penalty)
            variants['S_three_state']=mm['X4'];hdiag.append(dict(fold=year,sensitivity=True,**dd))
        except (ValueError,RuntimeError,np.linalg.LinAlgError) as ex:skips.append(dict(fold=year,status='THREE_STATE_REJECTED',reason=str(ex)))
        strict,sy,_,_,_=residual_experts(r,strict=True)
        try:
            sm,_,_=forecast_variants(strict,sy.to_numpy(),c.to_numpy(),p,h,e,cal,penalty);variants['S_strict_windows']=sm['X4']
        except ValueError as ex:skips.append(dict(fold=year,status='STRICT_WINDOW_REJECTED',reason=str(ex)))
        delay=np.full_like(mu['X4'],np.nan);delay[1:]=mu['X4'][:-1];variants['S_extra_session_delay']=delay
        ids=np.flatnonzero(r.index.year==year)
        for pos in ids:
            if pos<2 or pos+1>=len(r):continue
            j=pos-1;date=str(r.index[pos].date());cut=str(r.index[j].date());future=str(r.index[pos+1].date())
            truth=y[j];valid=np.isfinite(truth)
            for name,values in mu.items():valid&=np.isfinite(values[j])
            if valid.sum()<15:continue
            for name,values in (mu|variants).items():
                ok=valid&np.isfinite(values[j]);f=values[j,ok];t=truth[ok]
                if len(t)<15:continue
                err=f-t;ic=float(pd.Series(f).rank().corr(pd.Series(t).rank())) if np.ptp(f)>0 else None
                score.append(dict(decision=date,information_through=cut,target_session=future,model=name,fold=year,n=len(t),mse=float(np.mean(err**2)),mae=float(abs(err).mean()),rank_ic=ic,sensitivity=name.startswith('S_')))
            error=float(np.mean((mu['B4'][j,valid]-truth[valid])**2))
            base=float(np.exp(rel['control_logloss'][j]));full=float(np.exp(rel['predicted_logloss'][j]))
            risk.append(dict(decision=date,fold=year,realized_expert_mse=error,conventional_error_forecast=base,hmm_error_forecast=full,
                conventional_qlike=np.log(base)+error/base,hmm_qlike=np.log(full)+error/full,hazard=float(h[j]),entropy=float(e[j]),
                hazard_z=float(rel['hazard_z'][j]),entropy_z=float(rel['entropy_z'][j])))
            points.append(dict(decision=date,information_through=cut,fold=year,p0=float(p[j,0]),p1=float(p[j,1]),hazard=float(h[j]),entropy=float(e[j]),
                momentum_mean=float(np.nanmean(mu['B2'][j])),reversal_mean=float(np.nanmean(mu['B3'][j])),combined_mean=float(np.nanmean(mu['B4'][j])),
                adjusted_mean=float(np.nanmean(mu['X4'][j])),hazard_gate=float(rel['hazard_gate'][j]),entropy_gate=float(rel['entropy_gate'][j]),model_version=f'RAMA_X_V1_{year}',current_live=False))
            if pos%config['allocation_stride']:continue
            history=r.iloc[:pos].tail(504);assets=history.columns[history.count()>=400];hist=history[assets].dropna()
            assets=[a for a in assets if np.isfinite(beta.iloc[j][a])];hist=hist[assets]
            if len(hist)<126 or len(assets)<10:continue
            cov,cd=estimate(hist.to_numpy(),'ledoit_wolf');loc=r.columns.get_indexer(assets)
            for name,values in mu.items():
                forecast=values[j,loc]
                if not np.isfinite(forecast).all():continue
                prev=previous.get(name,np.zeros(len(r.columns)));pe=prev[loc]
                cfg=Constraints(min_exposure=.9,max_exposure=.9,max_weight=.1,max_turnover=.2 if prev.sum() else None,turnover_penalty=0 if name=='B7' else .0001)
                try:
                    if name in ('B0','B2','B3','B6'):
                        raw=np.ones(len(assets)) if name=='B0' else np.maximum(forecast-np.min(forecast)+1e-8,1e-8)
                        w=capped_proportional(raw,.9,.1);delta=target_turnover(w,pe)
                        if prev.sum() and delta>.2:w=pe+(.2/delta)*(w-pe)
                        diag=dict(status='SUCCESS',cash=float(1-w.sum()),variance=float(w@cov@w),expected_return=float(forecast@w),constraint_violation=0)
                    else:
                        factor=float(np.clip(np.exp(rel['predicted_logloss'][j]-rel['control_logloss'][j]),.5,2)) if name=='X1' else 1.
                        se=hist.std().to_numpy()/np.sqrt(len(hist))
                        if name=='X4':se=se*(1+float(e[j]));method='uncertainty_mvo'
                        else:method='shrinkage_mvo'
                        w,diag=allocate(forecast,cov*factor,se,pe,np.ones(len(assets),bool),cfg,method=method)
                    allw=np.zeros(len(r.columns));allw[loc]=w
                    total_turnover=target_turnover(allw,prev)
                    if prev.sum() and total_turnover>.2+1e-7:raise ValueError('full-universe turnover limit including unavailable holdings')
                    previous[name]=allw
                    allocations.extend(dict(decision=date,information_through=cut,model=name,symbol=a,weight=float(v),cash=float(1-w.sum()),executed=False) for a,v in zip(assets,w))
                    adiag.append(dict(decision=date,model=name,status='SUCCESS',turnover=total_turnover,variance=diag['variance'],max_weight=float(w.max()),cash=float(1-w.sum()),effective_holdings=float(w.sum()**2/(w@w)),executed=False))
                except ValueError as ex:adiag.append(dict(decision=date,model=name,status='NO_TARGET',reason=str(ex)))
        print('completed',year,'decision rows',len(points),flush=True)
    csv('forecast_date_metrics.csv',score);csv('reliability_date_metrics.csv',risk);csv('filtered_research_points.csv',points)
    csv('theoretical_weights.csv',allocations);csv('allocation_diagnostics.csv',adiag)
    json_new(OUT/'hmm_diagnostics.json',hdiag);json_new(OUT/'calibration_models.json',models);json_new(OUT/'trials.json',dict(primary_configurations=config['configurations'],sensitivities=config['sensitivity_budget'],training_trials=trials,failures=skips))
    frame=pd.DataFrame(score);csv('forecast_summary.csv',frame.groupby('model').agg(dates=('decision','size'),mse=('mse','mean'),mae=('mae','mean'),rank_ic=('rank_ic','mean')).reset_index())
    wide=frame.pivot(index='decision',columns='model',values='mse');tests=[]
    for model,baseline,hypothesis in [('X2','B4','H1'),('X3','B4','H2'),('X5','B5','H3')]:
        delta=(wide[model]-wide[baseline]).dropna();test=hac(delta)
        folds=delta.groupby(pd.to_datetime(delta.index).year).mean().to_dict()
        tests.append(dict(hypothesis=hypothesis,model=model,baseline=baseline,loss_difference=block_ci(delta),hac=test,fold_differences={str(k):float(v) for k,v in folds.items()}))
    correction=holm([t['hac']['p_value'] for t in tests])
    for t,pv in zip(tests,correction):t['holm_p']=float(pv);t['passes']=bool(pv<.05 and all(v<0 for v in t['fold_differences'].values()))
    # H1/H2 must ALSO improve over conventional reliability control B5.
    for t in tests:
        d=(wide[t['model']]-wide.B5).dropna();t['vs_conventional_mse_difference']=float(d.mean());t['passes'] &= bool(d.mean()<0)
    json_new(OUT/'hypothesis_tests.json',tests)
    json_new(OUT/'forward_status.json',dict(version='RAMA_X_FORWARD_V1',state='INACTIVE',prospective_observations=0,shadow_account_created=False,
        reason='Prediction-only evidence; execution data and genuinely current completed-bar features unqualified',candidate_frozen=False,automatic_orders=False))
    print(frame.groupby('model')[['mse','rank_ic']].mean().to_string())

if __name__=='__main__':main()
