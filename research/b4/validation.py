"""Additive uncertainty, integrity and target-distance audits; no new trials."""
import json,platform
from importlib.metadata import version
import numpy as np
import pandas as pd
from scipy.stats import norm
from research.nse_data_recovery.controls import json_new,write_new,digest
from research.nse_mvo_stability.optimizer import target_turnover
from .acquire import ROOT,OUT
from .pilot import block_ci

def hac(values,lags=10):
    a=np.asarray(values,float);a=a[np.isfinite(a)];n=len(a)
    if n<50:return dict(n=n,mean=None,se=None,p_value=None)
    mean=float(a.mean());z=a-mean;v=float(z@z/n)
    for k in range(1,min(lags,n-1)+1):v+=2*(1-k/(lags+1))*float(z[k:]@z[:-k]/n)
    se=float(np.sqrt(max(v,0)/n));p=float(2*norm.sf(abs(mean/se))) if se>0 else (1. if mean==0 else 0.)
    return dict(n=n,mean=mean,se=se,p_value=p)

def holm(values):
    p=np.asarray(values,float)
    if not np.isfinite(p).all() or (p<0).any() or (p>1).any():raise ValueError('invalid family p-values')
    order=np.argsort(p);out=np.empty(len(p));out[order]=np.minimum(1,np.maximum.accumulate(p[order]*(len(p)-np.arange(len(p)))))
    return out

def main():
    f=pd.read_csv(OUT/'forecast_date_metrics.csv');stats=[]
    for name,d in f.groupby('model'):
        test=hac(d.rank_ic);stats.append(dict(model=name,**test))
    corrected=holm([s['p_value'] for s in stats])
    for s,p in zip(stats,corrected):s['holm_p_12_rank_tests']=float(p)
    json_new(OUT/'rank_ic_hac_holm.json',stats)
    risk=pd.read_csv(OUT/'risk_date_metrics.csv').pivot(index='decision',columns='model',values='qlike').dropna()
    paired=[dict(model=m,baseline='ewma_variance',loss_difference=block_ci(risk[m]-risk.ewma_variance),hac=hac(risk[m]-risk.ewma_variance)) for m in risk if m!='ewma_variance']
    adj=holm([x['hac']['p_value'] for x in paired])
    for d,p in zip(paired,adj):d['holm_p_3_risk_comparisons']=float(p)
    json_new(OUT/'risk_paired_uncertainty.json',paired)
    weights=pd.read_csv(OUT/'theoretical_weights.csv');symbols=sorted(pd.read_parquet(OUT/'screened_returns.parquet').columns);rows=[]
    for method,group in weights.groupby('method'):
        old=np.zeros(len(symbols))
        for date,d in group.groupby('decision',sort=True):
            new=d.set_index('symbol').weight.reindex(symbols,fill_value=0).to_numpy()
            rows.append(dict(method=method,decision=date,full_universe_target_turnover=target_turnover(new,old),
                max_weight=float(new.max()),equity=float(new.sum()),cash=float(1-new.sum()),effective_holdings=float(new.sum()**2/(new@new)),executed=False))
            old=new
    write_new(OUT/'full_universe_allocation_checks.csv',pd.DataFrame(rows).to_csv(index=False).encode())
    original=json.loads((ROOT/'outputs/b0/v1/protected_before.json').read_text())['files']
    b31=json.loads((ROOT/'outputs/b3_1/v1/completion_receipt.json').read_text())['sha256']
    def verify(files):
        if any(PathName.startswith('.env') for PathName in files):raise ValueError('Private configuration not hashable')
        bad=[p for p,h in files.items() if not (ROOT/p).is_file() or digest(ROOT/p)!=h]
        return dict(total=len(files),unchanged=len(files)-len(bad),changed=bad)
    json_new(OUT/'archive_integrity.json',dict(original_research=verify(original),b31_completion=verify(b31),
        no_old_manifest_rebased=True,private_configuration_not_read_or_hashed_by_audit=True,
        live_accounts_not_started_or_written=True))
    json_new(OUT/'environment.json',dict(python=platform.python_version(),packages={p:version(p) for p in ('numpy','pandas','scipy','scikit-learn','hmmlearn','pyarrow')},
        code_sha256={str(p.relative_to(ROOT)):digest(p) for p in sorted((ROOT/'research/b4').rglob('*.py'))},
        note='Post-run reproducibility binding; the frozen protocol preceded all model comparisons. No strategy candidate is frozen for trading.'))

if __name__=='__main__':main()
