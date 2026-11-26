"""Synthetic-only power checks; never added to historical research panels."""
import numpy as np
from sklearn.linear_model import Ridge
from .audit import ic,uncertainty,save,csv

def main():
    rows=[]
    for strength in [0,.03,.1,.3,1]:
        for seed in range(12):
            rng=np.random.default_rng(seed+400);n=820;assets=24
            x=rng.normal(size=(n,assets));eps=rng.normal(size=(n+20,assets));common=rng.normal(size=n+20)
            for t in range(1,n):x[t]=.6*x[t-1]+.8*x[t]
            noise=np.stack([eps[t:t+20].sum(axis=0)/np.sqrt(20)+.3*common[t:t+20].sum()/np.sqrt(20) for t in range(n)])
            y=strength*x+noise
            # Train ends399; gap20; subsequent test420...819. No overlapping labels.
            model=Ridge(alpha=10).fit(x[:400].reshape(-1,1),y[:400].ravel())
            pred=model.predict(x[420:].reshape(-1,1)).reshape(-1,assets)
            values=[ic(a,b) for a,b in zip(pred,y[420:])]
            s=uncertainty(values,repeats=300)
            rows.append(dict(strength=strength,seed=seed,known_positive_relationship=strength>0,
                population_pearson_own_feature=float(strength/np.sqrt(1+strength**2)),
                **s,detected=bool(s['low']>0 and s['p']<.05),synthetic=True))
    csv('control_replicates.csv',rows)
    summary=[]
    for strength in [0,.03,.1,.3,1]:
        d=[z for z in rows if z['strength']==strength]
        summary.append(dict(strength=strength,replicates=len(d),mean_ic=float(np.mean([z['mean'] for z in d])),
            detections=sum(z['detected'] for z in d),monte_carlo_resolution=1/12,
            note='12 replicates only; not a precise Type-I error estimate; finite-sample results conditional on synthetic DGP'))
    save('control_summary.json',summary);print(summary,flush=True)

if __name__=='__main__':main()
