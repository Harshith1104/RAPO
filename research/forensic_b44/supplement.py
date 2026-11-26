"""Independent saved-HMM filtering/mixture and exact clean-window checks."""
import json
import numpy as np
import pandas as pd
from scipy.special import logsumexp
from .audit import OLD,ROOT,save

def main():
    r=pd.read_parquet(OLD/'screened_returns.parquet');m=r.mean(axis=1).where(r.count(axis=1)>=30)
    x=np.c_[m,np.log(m.rolling(20,min_periods=20).std().where(lambda s:s>0)),r.std(axis=1).where(r.count(axis=1)>=30)]
    diagnostics=json.loads((OLD/'hmm_diagnostics.json').read_text());mats=np.load(OLD/'covariance_forecasts.npz');results=[]
    for h in diagnostics:
        k=h['states'];a=np.array(h['transition']);means=np.array(h['means']);cov=np.array(h['covars']);post=[];prob=np.array(h['startprob'])
        z=(x-np.array(h['scaler_mean']))/np.array(h['scaler_scale'])
        for t,row in enumerate(z):
            prior=prob if t==0 else prob@a;valid=np.isfinite(row)
            loglik=np.zeros(k)
            for j in range(k):
                v=np.diag(cov[j])[valid];delta=row[valid]-means[j,valid]
                loglik[j]=-.5*np.sum(np.log(2*np.pi*v)+delta*delta/v)
            lp=np.log(np.maximum(prior,1e-300))+loglik;prob=np.exp(lp-logsumexp(lp));post.append(prob.copy())
        post=np.array(post);saved=pd.read_csv(OLD/f'hmm{k}_{h["fold"]}_filtered.csv')[[f'filtered_{j}' for j in range(k)]].to_numpy()
        error=float(abs(post-saved).max());assert error<1e-10
        errors=[]
        for name in mats.files:
            if not name.endswith(f'_hmm{k}') or int(name[:4])!=h['fold']:continue
            date=pd.Timestamp(name[:10]);pos=r.index.get_loc(date);assets=mats[name[:10]+'_symbols'].tolist()
            hist=r.iloc[:pos].tail(756)[assets].dropna();ids=r.index.get_indexer(hist.index);base=mats[name[:10]+'_plain'];cs=[];mu=[]
            for w in post[ids].T:
                mass=w.sum();mean=w@hist.to_numpy()/mass;v=hist.to_numpy()-mean
                c=(v*w[:,None]).T@v/mass;cs.append((mass*c+126*base)/(mass+126));mu.append(mean)
            q=post[pos-1]@a;mu=np.array(mu);center=q@mu
            mixture=sum(q[j]*(cs[j]+np.outer(mu[j]-center,mu[j]-center)) for j in range(k))
            errors.append(float(abs(mixture-mats[name]).max()))
        results.append(dict(fold=h['fold'],states=k,independent_filter_error=error,mixture_dates=len(errors),mixture_error=max(errors,default=0)))
    action=pd.read_parquet(ROOT/'research_data/free_sources/v1/actions/nse_2017_2023.parquet');clean=[]
    prices=pd.read_parquet(OLD/'price_reference_panel.parquet')
    for s in ['ICICIBANK','INFY','TCS']:
        index=r.loc['2023-01-02':'2023-03-31'].index;bars=prices[prices.symbol.eq(s)].set_index('date').reindex(index)
        events=action[action.symbol.eq(s)&pd.to_datetime(action.ex_date).between(index.min(),index.max())]
        clean.append(dict(symbol=s,session_slots=len(index),missing_close=int(bars.close.isna().sum()),screened_invalid_return_sessions=[str(d.date()) for d in index[r.loc[index,s].isna()]],
            known_actions=events[['ex_date','type']].astype(str).to_dict('records'),
            decision='NO_EXECUTION: known excluded intervals plus unverified completeness/publication/unit conventions; zero invented fills'))
    save('hmm_independent_filter.json',results);save('clean_subset_checks.json',clean)
    print(results,flush=True);print(clean,flush=True)

if __name__=='__main__':main()
