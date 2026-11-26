import json, math
from pathlib import Path
from datetime import datetime,timezone
import numpy as np
import pandas as pd
from scipy.stats import rankdata,norm
from sklearn.linear_model import Ridge
from research.nse_data_recovery.controls import digest,json_new,write_new

ROOT=Path(__file__).resolve().parents[2]
OLD=ROOT/'outputs/b4_3/v2'
OUT=ROOT/'outputs/b4_4/v1'

def ic(x,y):
    x,y=np.asarray(x,float),np.asarray(y,float)
    ok=np.isfinite(x)&np.isfinite(y);a=rankdata(x[ok],method='average');b=rankdata(y[ok],method='average')
    a-=a.mean();b-=b.mean();den=np.linalg.norm(a)*np.linalg.norm(b)
    return float(a@b/den) if den else np.nan

def uncertainty(values,repeats=1000):
    x=np.asarray(values,float);x=x[np.isfinite(x)];n=len(x);z=x-x.mean()
    variance=z@z/n
    for lag in range(1,min(40,n-1)+1):variance+=2*(1-lag/41)*(z[lag:]@z[:-lag]/n)
    se=float(np.sqrt(max(variance,0)/n));rng=np.random.default_rng(44)
    starts=rng.integers(n,size=(repeats,math.ceil(n/40)))
    ids=((starts[:,:,None]+np.arange(40))%n).reshape(repeats,-1)[:,:n]
    means=x[ids].mean(axis=1)
    return dict(n=n,mean=float(x.mean()),median=float(np.median(x)),sd=float(x.std(ddof=1)),se_hac=se,
        p=float(2*norm.sf(abs(x.mean()/se))) if se else 1.,low=float(np.quantile(means,.025)),high=float(np.quantile(means,.975)),
        approximate_effective_n=float(np.var(x,ddof=1)/se**2) if se else None,
        approximate_mde_80pct_bonferroni4=float((norm.ppf(1-.05/8)+norm.ppf(.8))*se),
        note='40 scored-date HAC/block intervals; approximate MDE, not guaranteed prospective power')

def holm(p):
    order=np.argsort(p);result=np.zeros(len(p));last=0
    for j,i in enumerate(order):last=max(last,min(1,(len(p)-j)*p[i]));result[i]=last
    return result.tolist()

def available(info,decision):
    if pd.Timestamp(info)>=pd.Timestamp(decision):raise ValueError('feature not available before decision')

def save(name,value):json_new(OUT/name,value)
def csv(name,rows):write_new(OUT/name,pd.DataFrame(rows).to_csv(index=False).encode())

def main():
    seal=json.loads((OLD/'completion_receipt.json').read_text())['sha256']
    bad=[p for p,h in seal.items() if not (ROOT/p).exists() or digest(ROOT/p)!=h]
    if bad:raise ValueError('B4.3 changed before audit: '+str(bad))
    sources=list(seal)+['research/rama_x/model.py','research/rama_x/run.py','research/nse_direct_a35/data.py','research/nse_alpha_repair/filtering.py','research/nse_mvo_stability/optimizer.py','paper_trading/b3_research.py']
    sources=[p for p in sources if (ROOT/p).is_file()]
    save('before.json',dict(recorded_at=datetime.now(timezone.utc).isoformat(),files={p:digest(ROOT/p) for p in sources},env_metadata_only=dict(size=(ROOT/'.env').stat().st_size,mtime_ns=str((ROOT/'.env').stat().st_mtime_ns))))
    save('audit_protocol.json',dict(no_new_historical_fit=True,selection='all five saved models; leave-one-security-out, historical volatility median stratification; no sector guesses',
        synthetic_strengths=[0,.03,.1,.3,1],synthetic_replicates=12,block=40,placebo_offsets=[80,160,240],clean_subset=['ICICIBANK','INFY','TCS'],clean_window=['2023-01-02','2023-03-31'],
        minimum15=True,old_thresholds_unchanged=True,passive_activation=False))
    p=pd.read_parquet(OLD/'predictions.parquet');r=pd.read_parquet(OLD/'screened_returns.parquet');panel=pd.read_parquet(OLD/'feature_label_panel.parquet')
    rows=[];removal=[];ridge_groups={}
    for (date,model),d in p.groupby(['decision','model']):
        q=d.dropna(subset=['score','future_return20'])
        if len(q)<15:continue
        value=ic(q.score,q.future_return20)
        rows.append(dict(decision=date,model=model,n=len(q),rank_ic=value,nonoverlap=r.index.get_loc(pd.Timestamp(date))%20==0))
        if model=='ridge':
            ridge_groups[date]=q
            removal.extend(dict(decision=date,removed=s,ic=ic(q.loc[q.symbol.ne(s),'score'],q.loc[q.symbol.ne(s),'future_return20'])) for s in r.columns if len(q)-int(s in set(q.symbol))>=15)
    f=pd.DataFrame(rows);csv('independent_ic.csv',f);csv('stock_removal.csv',removal)
    old=pd.read_csv(OLD/'rank_ic.csv');joined=f.merge(old,on=['decision','model'],suffixes=('_audit','_old'),validate='one_to_one')
    err=float(abs(joined.rank_ic_audit-joined.rank_ic_old).max());assert len(joined)==len(old)==len(f) and err<1e-12
    wide=f.pivot(index='decision',columns='model',values='rank_ic');summary={m:uncertainty(d.rank_ic) for m,d in f.groupby('model')}
    tests=[]
    for base in ['xgb','momentum','reversal','volmom']:
        delta=wide.ridge-wide[base];tests.append(dict(baseline=base,**uncertainty(delta),folds={str(k):float(v) for k,v in delta.groupby(pd.to_datetime(delta.index).year).mean().items()}))
    for t,adjusted in zip(tests,holm([t['p'] for t in tests])):t['audit_holm4']=adjusted
    save('ridge_comparisons.json',tests);save('ic_summary.json',dict(maximum_production_difference=err,models=summary,
        observation_weighted_ridge=float(np.average(f[f.model.eq('ridge')].rank_ic,weights=f[f.model.eq('ridge')].n)),
        nonoverlap={m:dict(n=len(d[d.nonoverlap]),mean=float(d.loc[d.nonoverlap,'rank_ic'].mean())) for m,d in f.groupby('model')},
        ridge_years={str(k):float(v) for k,v in wide.ridge.groupby(pd.to_datetime(wide.index).year).mean().items()},
        stock_removal_means=pd.DataFrame(removal).groupby('removed').ic.mean().to_dict(),sector_removal='NOT_ESTIMABLE: reliable point-in-time sector classification not established'))
    # Independently multiply every future interval; no production label function.
    future=np.ones(r.shape);valid=np.ones(r.shape,dtype=bool)
    for k in range(20):
        a=r.shift(-k).to_numpy();valid&=np.isfinite(a);future*=1+np.nan_to_num(a)
    future=np.where(valid,future-1,np.nan);truth=pd.DataFrame(future,index=r.index,columns=r.columns)
    pairs=panel[panel.target_rank.notna()];ind=np.array([truth.at[d,s] for d,s in zip(pairs.decision,pairs.symbol)])
    label_error=float(np.max(abs(ind-pairs.future_return20.to_numpy())));assert label_error<1e-12
    timing_bad=0;endpoint_bad=0
    for z in p.itertuples():
        available(z.information_through,z.decision)
        if pd.notna(z.target_end):endpoint_bad+=int(r.index.get_loc(pd.Timestamp(z.target_end))-r.index.get_loc(pd.Timestamp(z.decision))!=19)
    split=pd.read_csv(OLD/'walk_forward_splits.csv')
    assert all(pd.Timestamp(z.training_label_last)<pd.Timestamp(z.validation_first) and pd.Timestamp(z.validation_label_last)<pd.Timestamp(z.calibration_first) and pd.Timestamp(z.calibration_label_last)<pd.Timestamp(z.outer_first) for z in split.itertuples())
    # Reload existing models and reproduce preprocessing from TRAIN rows only.
    from research.rama_rank.core import FEATURES,inputs
    from xgboost import XGBRegressor
    modelchecks=[];coefs=[]
    for year in [2021,2022,2023]:
        train=panel[panel.eligible_feature & panel.target_rank.notna() & panel.target_end.lt(f'{year-2}-01-01')]
        artifact=json.loads((OLD/f'models/ridge_{year}.json').read_text());a=train[FEATURES].to_numpy();med=np.nanmedian(a,axis=0)
        flags=np.isnan(a).any(axis=0);imputed=np.where(np.isnan(a),med,a);a=np.c_[imputed,np.isnan(a)[:,flags]]
        scale=np.std(a,axis=0);scale[scale==0]=1
        train_error=max(float(np.max(abs(med-np.array(artifact['imputation'])))),float(np.max(abs(a.mean(axis=0)-artifact['scale_mean']))),float(np.max(abs(scale-artifact['scale']))))
        df=p[p.model.eq('ridge') & p.fold.eq(year)].copy();df['decision']=pd.to_datetime(df.decision)
        df=df.merge(panel,on=['decision','symbol'],suffixes=('','_panel'),validate='one_to_one');x=df[FEATURES].to_numpy()
        z=np.c_[np.where(np.isnan(x),med,x),np.isnan(x)[:,flags]]
        v=((z-artifact['scale_mean'])/artifact['scale'])@np.array(artifact['coef'])+artifact['intercept']
        ridge_error=float(abs(v-df.score).max())
        xgb=XGBRegressor();xgb.load_model(OLD/f'models/xgb_{year}.ubj')
        dx=p[p.model.eq('xgb') & p.fold.eq(year)].copy();dx['decision']=pd.to_datetime(dx.decision);dx=dx.merge(panel,on=['decision','symbol'],validate='one_to_one',suffixes=('','_panel'))
        xgb_error=float(abs(xgb.predict(dx[FEATURES].to_numpy())-dx.score).max())
        assert max(train_error,ridge_error,xgb_error)<1e-9
        modelchecks.append(dict(fold=year,training_preprocessing_error=train_error,ridge_prediction_error=ridge_error,xgb_prediction_error=xgb_error))
        coefs.extend(dict(fold=year,feature=n,standardized_coefficient=float(v)) for n,v in zip(FEATURES,artifact['coef']))
    csv('ridge_coefficients.csv',coefs)
    actual,_=inputs(r);alter=r.copy();alter.iloc[1200:]=.2;changed,_=inputs(alter)
    prefix=max(float((actual[n].iloc[:1201]-changed[n].iloc[:1201]).abs().max().max()) for n in actual)
    assert prefix==0
    attacks=[]
    for shift in [0,1,-1]:
        try:available(pd.Timestamp('2023-01-03')+pd.Timedelta(days=shift),pd.Timestamp('2023-01-03'));status='ADMITTED_PAST'
        except ValueError:status='REJECTED_UNAVAILABLE'
        attacks.append(dict(shift_days=shift,status=status))
    save('leakage.json',dict(label_product_max_error=label_error,endpoint_mismatches=endpoint_bad,feature_prefix_max_error=prefix,model_reproduction=modelchecks,time_attacks=attacks,
        complete_historical_vintage_verified=False,survivor_universe=True,retrospective_quality_mask=True,conclusion='date arithmetic reproduces, historical publication and universe information remain unverified'))
    vol=r.mean(axis=1).rolling(20).std().shift(1);cut=vol.loc['2020'].median()
    regime=pd.Series([vol.get(pd.Timestamp(d),np.nan)>cut for d in wide.index],index=wide.index)
    save('volatility_sensitivity.json',{str(k):uncertainty(wide.ridge[regime.eq(k)]) for k in [False,True]})
    # Residual rank controls are an audit decomposition, NOT a newly fitted alpha.
    partial=[]
    for date in wide.index:
        d=p[p.decision.eq(date)].pivot(index='symbol',columns='model',values='score')
        q=ridge_groups[date].set_index('symbol');d=d.loc[q.index]
        design=np.c_[np.ones(len(d)),*[rankdata(d[n]) for n in ['momentum','reversal','volmom']]]
        pred_rank=rankdata(d.ridge);yr=rankdata(q.future_return20)
        a=pred_rank-design@np.linalg.lstsq(design,pred_rank,rcond=None)[0];b=yr-design@np.linalg.lstsq(design,yr,rcond=None)[0]
        partial.append(float(a@b/(np.linalg.norm(a)*np.linalg.norm(b))))
    save('partial_rank_diagnostic.json',dict(**uncertainty(partial),label='within-date residual rank association controlling three saved scores; retrospective descriptive, not a new deployable score'))
    placebo=[]
    for offset in [80,160,240]:
        values=[]
        for date,q in ridge_groups.items():
            j=(r.index.get_loc(pd.Timestamp(date))+offset)%len(r)
            y=truth.iloc[j].reindex(q.symbol).to_numpy();ok=np.isfinite(y)
            if ok.sum()>=15:values.append(ic(q.score.to_numpy()[ok],y[ok]))
        placebo.append(dict(offset_sessions=offset,**uncertainty(values)))
    save('historical_placebos.json',dict(results=placebo,limitations='circular target-date shift preserves security labels and within-date target dependence; changing missingness and nonstationarity prevent exact randomization p-values'))
    # Prior RAMA-X MSE is recomputed from per-date metrics, not copied reports.
    rx=pd.read_csv(ROOT/'outputs/b4_2/v2/forecast_date_metrics.csv')
    save('rama_x_reproduction.json',rx[rx.model.isin(['X4','B4'])].groupby('model').mse.mean().to_dict())
    # Independent covariance-mixture and target arithmetic checks on saved arrays.
    mats=np.load(OLD/'covariance_forecasts.npz');w=pd.read_csv(OLD/'theoretical_weights.csv');checks=[]
    for (date,model),d in w.groupby(['decision','model']):
        symbols=mats[date+'_symbols'].tolist();c=mats[date+'_plain'];v=d.set_index('symbol').weight.reindex(symbols,fill_value=0).to_numpy()
        checks.append(dict(decision=date,model=model,cash=float(1-v.sum()),max_weight=float(v.max()),min_eigenvalue=float(np.linalg.eigvalsh(c).min()),base_risk=float(np.sqrt(v@c@v))))
    diag=pd.read_csv(OLD/'allocation_diagnostics.csv');ch=pd.DataFrame(checks).merge(diag[diag.status.eq('SUCCESS')],on=['decision','model'],suffixes=('_audit','_saved'))
    arithmetic_error=float(abs(ch.base_risk-ch.base_risk_daily).max());assert arithmetic_error<1e-12
    hm=json.loads((OLD/'hmm_diagnostics.json').read_text());states=[]
    for h in hm:
        k=h['states'];filt=pd.read_csv(OLD/f'hmm{k}_{h["fold"]}_filtered.csv');cols=[f'filtered_{i}' for i in range(k)];probs=filt[cols].to_numpy();a=np.array(h['transition'])
        states.append(dict(fold=h['fold'],states=k,training_end=h['training_end'],posterior_sum_error=float(abs(probs.sum(axis=1)-1).max()),transition_sum_error=float(abs(a.sum(axis=1)-1).max()),uses_smoothing=h['uses_smoothing']))
    save('numerical_checks.json',dict(allocation_rows=len(ch),base_risk_max_error=arithmetic_error,min_eigenvalue=float(ch.min_eigenvalue.min()),max_weight=float(ch.max_weight_audit.max()),hmm=states,
        caveats=['20-session active means divided by20 are approximate daily means','20-session residual SD divided by20 is uncertainty-of-average scaling, not proven one-day innovation SD','minimum exposure .9 prevents a true cash-risk aversion response','three-state support gates also restrict the saved matched two-state risk sample']))
    print('IC reproduction',err,'label error',label_error,'Ridge',summary['ridge'],flush=True)
    print('paired',tests,flush=True)

if __name__=='__main__':main()
