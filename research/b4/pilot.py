"""Bounded B4 models on the existing hash-qualified exploratory return panel.

No execution capability escalation; no old models refitted or overwritten.
Output labels are prediction/target-weight diagnostics, never trading returns.
"""
import json,sys,warnings
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
import pandas as pd
from hmmlearn.hmm import GaussianHMM
from sklearn.preprocessing import StandardScaler
from research.nse_direct_a35.data import FreeSourceStore
from research.nse_direct_a35 import CAPABILITY
from research.nse_data_recovery.controls import json_new,write_new,digest
from research.nse_risk_stage2.hmm import complete_sequences,check_convergence
from research.nse_alpha_repair.filtering import SessionClock,forward_filter
from research.nse_direct_a35.numerics import estimate
from research.nse_mvo_stability.optimizer import allocate,Constraints
from .acquire import ROOT,OUT

def csv(path,frame):write_new(path,frame.to_csv(index=False).encode())

def features(returns):
    """Features stamped at actual information session; no future filling."""
    m=returns.mean(axis=1).where(returns.count(axis=1)>=30)
    vol=m.rolling(20,min_periods=20).std()
    regime=pd.DataFrame({'market_return':m,'log_vol20':np.log(vol.where(vol>0)),
                         'dispersion':returns.std(axis=1).where(returns.count(axis=1)>=30)})
    def rank(x):return x.rank(axis=1,pct=True)-.5
    mom63=returns.rolling(63,min_periods=50).sum()-returns.rolling(5,min_periods=5).sum()
    mom126=returns.rolling(126,min_periods=100).sum()-returns.rolling(5,min_periods=5).sum()
    risk=returns.rolling(60,min_periods=50).std()
    signals={'momentum63':rank(mom63),'momentum126':rank(mom126),
             'volatility_momentum':rank(mom126/risk),'reversal3':rank(-returns.rolling(3,min_periods=3).sum()),
             'low_volatility':rank(-risk)}
    signals['ensemble']=(signals['momentum126']+signals['reversal3']+signals['low_volatility'])/3
    return regime,signals

def calibrate(signal,returns,end):
    # X at s; label at s+2. Last label must be complete within training.
    y=returns.shift(-2);center=y.sub(y.mean(axis=1),axis=0)
    dates=pd.Series(returns.index,index=returns.index).shift(-2)
    mask=dates.le(end)&signal.index.to_series().le(end)
    x=signal.loc[mask].to_numpy().ravel();v=center.loc[mask].to_numpy().ravel()
    ok=np.isfinite(x)&np.isfinite(v)
    if ok.sum()<1260:raise ValueError('insufficient completed calibration labels')
    return float(np.dot(x[ok],v[ok])/(np.dot(x[ok],x[ok])+100))

def fit_regime(x,returns,end,states,config):
    train=x.loc[:end];complete,lengths=complete_sequences(train)
    if len(complete)<config['hmm_minimum_training_rows']:raise ValueError('HMM short training window')
    scaler=StandardScaler().fit(complete)
    model=GaussianHMM(n_components=states,covariance_type='diag',n_iter=config['hmm_iterations'],
        tol=.01,min_covar=1e-3,random_state=config['seed'])
    with warnings.catch_warnings(record=True) as caught:model.fit(scaler.transform(complete),lengths=lengths)
    history=check_convergence(model,config['hmm_iterations'])
    # Stable economic ordering is by training volatility, not a bull/bear claim.
    order=np.argsort(model.means_[:,1],kind='stable');transition=model.transmat_[np.ix_(order,order)]
    clock=SessionClock(x.index,'A3.5 direct v2 screened NSE clock')
    filtered=forward_filter(model,scaler,x,clock,state_order=order)
    p=filtered[[f'filtered_{i}' for i in range(states)]].to_numpy(float)
    q=p@transition@transition
    label_date=pd.Series(returns.index,index=returns.index).shift(-2)
    mask=(returns.index<=end)&label_date.le(end).to_numpy()
    weights=q[mask];mass=weights.sum(axis=0)
    if mass.min()<config['hmm_minimum_state_mass']:raise ValueError('insufficient state support')
    y=returns.shift(-2).loc[mask].to_numpy();valid=np.isfinite(y);clean=np.nan_to_num(y)
    prior=config['hmm_state_prior_rows'];global_mean=np.nanmean(y,axis=0)
    moments=(weights.T@clean+prior*global_mean)/(weights.T@valid.astype(float)+prior)
    m=returns.mean(axis=1).where(returns.count(axis=1)>=30).shift(-2).loc[mask].to_numpy()
    good=np.isfinite(m);variance=(weights[good].T@(m[good]**2)+prior*np.mean(m[good]**2))/(weights[good].sum(axis=0)+prior)
    params=dict(states=states,training_end=str(pd.Timestamp(end).date()),training_rows=len(complete),state_mass=mass.tolist(),
        state_order=order.tolist(),transition=transition.tolist(),means=model.means_[order].tolist(),covars=model.covars_[order].tolist(),
        startprob=model.startprob_[order].tolist(),scaler_mean=scaler.mean_.tolist(),scaler_scale=scaler.scale_.tolist(),
        training_sequence_lengths=lengths,iterations=int(model.monitor_.iter),convergence_history=list(history),
        entropy_mean=float(-(p*np.log(p.clip(1e-300))).sum(axis=1).mean()/np.log(states)),
        warnings=[str(w.message) for w in caught],uses_smoothing=False,parameter_cutoff=str(end))
    return q@moments,q@variance,filtered,params

def block_ci(values,seed=42,repeats=1000,block=10):
    a=np.asarray(values,float);a=a[np.isfinite(a)]
    if len(a)<50:return dict(n=len(a),mean=float(a.mean()) if len(a) else None,low=None,high=None,status='NOT_ESTIMABLE_SHORT_SAMPLE')
    rng=np.random.default_rng(seed);starts=rng.integers(0,len(a),size=(repeats,int(np.ceil(len(a)/block))))
    ids=(starts[:,:,None]+np.arange(block))%len(a);means=a[ids.reshape(repeats,-1)[:,:len(a)]].mean(axis=1)
    return dict(n=len(a),mean=float(a.mean()),low=float(np.quantile(means,.025)),high=float(np.quantile(means,.975)),status='DESCRIPTIVE_BLOCK_BOOTSTRAP_NOT_MULTIPLICITY_ADJUSTED')

def main():
    config=json.loads((Path(__file__).parent/'protocol.json').read_text())
    if (OUT/'frozen_protocol.json').exists():raise FileExistsError('Choose a separately reviewed version; no rerun overwrite')
    json_new(OUT/'frozen_protocol.json',dict(config,frozen_at=datetime.now(timezone.utc).isoformat(),sha256=digest(Path(__file__).parent/'protocol.json')))
    store=FreeSourceStore();r=store.load_returns(capability=CAPABILITY,as_of=config['end'])
    write_new(OUT/'screened_returns.parquet',r.to_parquet())
    inputs=json.loads((store.run/'ingress_receipt.json').read_text())
    json_new(OUT/'input_binding.json',dict(source_run=str(store.run),receipt_sha256=digest(store.run/'ingress_receipt.json'),
        capability=CAPABILITY,rows=len(r),stocks=len(r.columns),valid_returns=int(r.notna().sum().sum()),
        original_sources=inputs['sources'],execution_capability=False,publication='one-session conservative delay; vintage unverified',
        full_2024_2025_excluded=True))
    x,signals=features(r);means=r.rolling(252,min_periods=126).mean();pooled=means.mean(axis=1)
    baselines={'historical_mean':means,'pooled_shrinkage':means.mul(.1).add(pooled.mul(.9),axis=0)}
    counts=r.rolling(252,min_periods=126).count()
    uncertainty=r.rolling(252,min_periods=126).std()/np.sqrt(counts)
    predictions=[];riskrows=[];hdiags=[];allocrows=[];allocdiags=[];previous={}
    market=r.mean(axis=1).where(r.count(axis=1)>=30)
    variance={'historical_variance':market.rolling(252,min_periods=126).apply(lambda a:np.mean(a*a)),
              'ewma_variance':market.pow(2).ewm(alpha=.06,min_periods=126,adjust=False).mean()}
    for year in config['evaluation_years']:
        end=pd.Timestamp(f'{year-1}-12-31');fold={k:v.copy() for k,v in baselines.items()}
        for name,s in signals.items():fold[name]=baselines['pooled_shrinkage']+calibrate(s,r,end)*s
        risks=dict(variance)
        for states in config['hmm_states']:
            name=f'hmm{states}'
            try:
                mu,v,post,diag=fit_regime(x,r,end,states,config)
                fold[name+'_shrinkage']=pd.DataFrame(mu,index=r.index,columns=r.columns)
                risks[name+'_variance']=pd.Series(v,index=r.index)
                diag.update(fold=year,status='VALID_NUMERICAL_FIT_NOT_MODEL_PROMOTION');hdiags.append(diag)
                csv(OUT/f'{name}_{year}_filtered.csv',post.reset_index())
                if states==2:
                    shift=fold[name+'_shrinkage']-baselines['pooled_shrinkage']
                    fold['hmm2_momentum']=fold['momentum126']+shift
                    fold['hmm2_reversal']=fold['reversal3']+shift
            except (ValueError,RuntimeError,np.linalg.LinAlgError) as e:hdiags.append(dict(fold=year,states=states,status='REJECTED_FIT',reason=str(e)))
        ids=np.flatnonzero(r.index.year==year)
        for pos in ids:
            if pos<2 or pos+1>=len(r):continue
            date=r.index[pos];cut=r.index[pos-1];target=r.index[pos+1];truth=r.iloc[pos+1]
            for name,f in fold.items():
                mu=f.loc[cut].clip(-config['return_bound_daily'],config['return_bound_daily'])
                for symbol in r.columns:
                    if np.isfinite(mu[symbol]) and np.isfinite(truth[symbol]):
                        predictions.append(dict(decision=str(date.date()),information_through=str(cut.date()),target_session=str(target.date()),fold=year,
                            model=name,symbol=symbol,expected_return=float(mu[symbol]),target=float(truth[symbol]),
                            uncertainty=float(uncertainty.loc[cut,symbol]),units='decimal_simple_return_per_session',label=config['label']))
            if pd.notna(market.iloc[pos+1]):
                for name,v in risks.items():
                    value=float(v.loc[cut]);realized=float(market.iloc[pos+1]**2)
                    if np.isfinite(value) and value>0:riskrows.append(dict(decision=str(date.date()),fold=year,model=name,forecast_variance=value,realized_square=realized,qlike=np.log(value)+realized/value,information_through=str(cut.date()),target_session=str(target.date())))
            if pos%config['allocation_stride_sessions']!=0:continue
            hist=r.iloc[:pos].tail(504);assets=hist.columns[hist.count()>=400];h=hist[assets].dropna()
            if len(h)<126 or len(assets)<10:continue
            cov,cd=estimate(h.to_numpy(),'ledoit_wolf')
            mu=baselines['pooled_shrinkage'].loc[cut,assets].to_numpy();se=uncertainty.loc[cut,assets].to_numpy()
            for method in config['allocated_diagnostics']:
                prev=previous.get(method,pd.Series(0.,index=r.columns)).reindex(assets).to_numpy()
                cfg=Constraints(min_exposure=.9,max_exposure=.9,max_weight=.1)
                try:
                    w,diag=allocate(mu,cov,se,prev,np.ones(len(assets),bool),cfg,method=method)
                    previous[method]=pd.Series(0.,index=r.columns);previous[method].loc[assets]=w
                    allocrows.extend(dict(decision=str(date.date()),method=method,symbol=s,weight=float(z),cash=diag['cash'],information_through=str(cut.date()),executed=False) for s,z in zip(assets,w))
                    allocdiags.append(dict(diag,decision=str(date.date()),training_rows=len(h),assets=len(assets)))
                except ValueError as e:allocdiags.append(dict(method=method,decision=str(date.date()),status='NO_TARGET',reason=str(e)))
        print('completed fold',year,'predictions',len(predictions),flush=True)
    f=pd.DataFrame(predictions);write_new(OUT/'forecasts.parquet',f.to_parquet(index=False))
    # Exactly the same date/security intersection across ALL 12 declared models.
    size=f.groupby(['decision','symbol']).model.nunique();keys=size[size==len(config['return_candidates'])].index
    matched=f.set_index(['decision','symbol']).loc[keys].reset_index();scores=[]
    for (date,model),d in matched.groupby(['decision','model']):
        if len(d)<15:continue
        e=d.expected_return-d.target
        scores.append(dict(decision=date,fold=int(date[:4]),model=model,n=len(d),mse=float(np.mean(e*e)),mae=float(abs(e).mean()),bias=float(e.mean()),rank_ic=float(d.expected_return.rank().corr(d.target.rank()))))
    scores=pd.DataFrame(scores);csv(OUT/'forecast_date_metrics.csv',scores)
    summary=scores.groupby('model').agg(dates=('decision','size'),mse=('mse','mean'),mae=('mae','mean'),bias=('bias','mean'),rank_ic=('rank_ic','mean')).reset_index()
    csv(OUT/'forecast_summary.csv',summary);csv(OUT/'forecast_folds.csv',scores.groupby(['fold','model'])[['mse','mae','bias','rank_ic']].mean().reset_index())
    paired=[];wide=scores.pivot(index='decision',columns='model',values='mse')
    for name in wide:
        base='momentum126' if name=='hmm2_momentum' else 'reversal3' if name=='hmm2_reversal' else 'pooled_shrinkage'
        paired.append(dict(model=name,baseline=base,loss_difference_ci=block_ci(wide[name]-wide[base]),rank_ic_ci=block_ci(scores.loc[scores.model.eq(name),'rank_ic'])))
    json_new(OUT/'paired_uncertainty.json',paired)
    risk=pd.DataFrame(riskrows);csv(OUT/'risk_date_metrics.csv',risk)
    csv(OUT/'risk_summary.csv',risk.groupby('model')[['qlike','forecast_variance','realized_square']].mean().reset_index())
    json_new(OUT/'hmm_diagnostics.json',hdiags);json_new(OUT/'allocation_diagnostics.json',allocdiags);csv(OUT/'theoretical_weights.csv',pd.DataFrame(allocrows))
    json_new(OUT/'experiment_registry.json',dict(protocol_sha256=digest(OUT/'frozen_protocol.json'),attempted_models=config['return_candidates'],
        attempted_hmm_fits=len(config['hmm_states'])*len(config['evaluation_years']),hmm_fit_failures=sum(x['status']=='REJECTED_FIT' for x in hdiags),
        scored_rows=len(matched),scored_dates=int(scores.decision.nunique()),allocation_snapshots=len(allocdiags),
        historical_execution=False,financial_alpha_validated=False,forward_observations=0,
        blocked_stages=['execution-aware backtest','net-cost leaderboard','candidate trading freeze','shadow portfolio activation','UI integration'],
        reason='Acquired candles not proven unadjusted; action responses do not cover development period. Forecast/weight diagnostics do not grant historical execution capability.'))
    print(summary.to_string(index=False))

if __name__=='__main__':main()
