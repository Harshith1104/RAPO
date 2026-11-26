"""Verify frozen projections/metrics; optional exact refit into /tmp only.

No fit occurs unless --refit is explicitly passed. Prior files never change.
"""
import argparse
import tempfile
from study import *


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--refit',action='store_true');args=ap.parse_args()
    c=config();result=read(OUT/'results.json');d=pd.read_csv(SOURCE,keep_default_na=False)
    events=pd.read_csv(OUT/'event_unit_mapping.csv');verified=[]
    for name,lag in [('primary',2),('lag1',1),('lag5',5)]:
        p=matrices(masks(d,events,c),c,lag);art=read(OUT/name/'model_artifacts.json')
        stored=pd.read_parquet(OUT/name/'predictions.parquet');preds={}
        for arm in ('B2','V1'):
            matrix=np.column_stack([p['base'][f].to_numpy().ravel() for f in FEATURES])
            if arm=='V1':matrix=np.column_stack([matrix,p['volume'].to_numpy().ravel()])
            scores=np.full(matrix.shape[0],np.nan)
            for year in c['evaluation_years']:
                a=next(v for v in art if v['arm']==arm and v['year']==year)
                _,mask,_,_=fold_masks(p,year);x=matrix[mask]
                missing=np.isnan(x)
                z=np.column_stack([np.where(missing,np.asarray(a['medians']),x),missing[:,a['indicator_indices']]])
                scores[mask]=((z-np.asarray(a['scale_mean']))/np.asarray(a['scale']))@np.asarray(a['coefficients'])+a['intercept']
            full=pd.DataFrame(scores.reshape(p['target'].shape),index=p['target'].index,columns=p['target'].columns)
            old=stored[stored.model==arm].pivot(index='decision',columns='symbol',values='score').reindex(columns=c['pilot'])
            projected=full.reindex(old.index)
            check(np.allclose(projected,old,atol=1e-12,rtol=1e-12,equal_nan=True),'PROJECTION_MISMATCH')
            preds[arm]=projected
        target=p['target'].reindex(preds['B2'].index)
        metrics=NUM['paired_ic'](preds['B2'],preds['V1'],target)
        summary=summarize(metrics,c)
        check(abs(summary['paired_delta_IC']-result['scenarios'][name]['paired_delta_IC'])<1e-14,'METRIC_MISMATCH')
        check(np.allclose(summary['uncertainty']['CI95'],result['scenarios'][name]['uncertainty']['CI95'],atol=1e-14),'BOOTSTRAP_MISMATCH')
        if args.refit:
            for year in c['evaluation_years']:
                _,newart=fit_pair(p,c,year)
                for a in newart:
                    old=next(v for v in art if v['arm']==a['arm'] and v['year']==year)
                    check(np.allclose(a['coefficients'],old['coefficients'],atol=1e-10),'REFIT_COEFFICIENT_MISMATCH')
        verified.append(dict(scenario=name,projection_matches=True,metrics_match=True,bootstrap_matches=True,optional_refit=args.refit))
    receipt=dict(verified_at_utc=now(),input_source_hashes_checked=len(c['input_sha256']),scenarios=verified,
        historical_refits=18 if args.refit else 0,old_artifacts_written=False)
    scratch=Path(tempfile.mkdtemp(prefix='rama_x_exploratory_reproduce_'))
    with (scratch/'receipt.json').open('x') as f:json.dump(receipt,f,indent=2)
    print(json.dumps(receipt|dict(receipt_file=str(scratch/'receipt.json')),indent=2))


if __name__=='__main__':main()
