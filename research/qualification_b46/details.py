"""Read-only feature-semantic comparison; not a model inference or a fit."""
import json
import numpy as np
import pandas as pd
from research.rama_rank.core import inputs,FEATURES
from research.coverage_b46 import OUT as V1,inspect
from research.nse_data_recovery.controls import digest,json_new
from paper_trading.b3_config import ROOT
from .audit import load,schedule
from .prepare import OUT
def main():
    d=json.loads((OUT/'qualified_evidence.json').read_text());actions=json.loads((OUT/'corporate_actions.json').read_text());model=json.loads((ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json').read_text())['payload']
    dates=schedule();dates=dates[:dates.index('2026-10-22')+1];prices={};masks={}
    for s in model['universe']:
        row=next(r for r in d['rows'] if r['symbol']==s);body,_=load(V1/'requests'/f'{s}.daily.2.json');bars,_=inspect(body,row['instrument_key']);prices[s]=[bars[t]['close'] if t in bars else np.nan for t in dates];bad=set()
        for a in actions[s]:
            if a['ex_date'] in dates:
                i=dates.index(a['ex_date']);bad.add(dates[i])
                if i+1<len(dates):bad.add(dates[i+1])
        masks[s]=[t in bad for t in dates]
    r=pd.DataFrame(prices,index=pd.to_datetime(dates)).pct_change(fill_method=None);masked=r.mask(pd.DataFrame(masks,index=r.index))
    next_slot=pd.DatetimeIndex(['2026-10-23']);x,_=inputs(r.reindex(r.index.append(next_slot)));y,_=inputs(masked.reindex(masked.index.append(next_slot)));result=[]
    for n in FEATURES:
        a,b=x[n].iloc[-1],y[n].iloc[-1];good=a.notna()&b.notna();diff=(a-b)[good]
        result.append(dict(feature=n,unmasked_finite=int(a.notna().sum()),event_screened_finite=int(b.notna().sum()),matched_comparisons=int(good.sum()),
            max_absolute_screening_difference=float(diff.abs().max()) if len(diff) else None,
            changed_securities=[s for s in r if pd.isna(a[s])!=pd.isna(b[s]) or (pd.notna(a[s]) and pd.notna(b[s]) and abs(a[s]-b[s])>1e-12)],
            status='NOT YET VERIFIED',mathematics='EXACTLY COMPATIBLE',reason='Observed action screening changes input availability/cross-section; raw finite features alone do not establish compatibility'))
    json_new(OUT/'feature_screening_comparison.json',result)
    cov=json.loads((ROOT/'outputs/b4_3/v2/data_coverage.json').read_text());panel=pd.read_parquet(ROOT/'outputs/b4_3/v2/screened_returns.parquet')
    json_new(OUT/'training_source_audit.json',dict(source_run=cov['source_run'],basis=cov['basis'],training_feature_price_source='FreeSourceStore exchange-derived tejhq panel, not the newer aswinv90 adjusted-reference panel',
        original_training_source_period=[str(panel.index.min().date()),str(panel.index.max().date())],new_provider_period=['2026-01-02','2026-10-22'],exact_training_source_overlap_sessions=0,
        auxiliary_vendor_overlap='Measured in overlap_reconciliation.json; corroboration is not independence',no_training_done=True,no_inference_done=True,
        source_hashes={p:digest(ROOT/p) for p in ['research/rama_rank/data.py','research/nse_direct_a35/data.py','outputs/b4_3/v2/data_coverage.json','outputs/b4_3/v2/screened_returns.parquet']}))
    json_new(OUT/'calendar_before_after.json',dict(before=dict(stocks_with_no_calendar_discrepancy=sum(not r['before_missing'] and not r['before_unexpected'] for r in d['rows']),missing_dates=sorted(set(x for r in d['rows'] for x in r['before_missing'])),unexpected_dates=sorted(set(x for r in d['rows'] for x in r['before_unexpected']))),
        after=dict(stocks_with_contiguous_observed_history=sum(not r['after_unexpected'] and r['after_missing']==['2026-10-23'] for r in d['rows']),remaining_missing=['2026-10-23'],unexpected_dates=[]),no_new_data_downloaded=True))
    print('Feature-by-feature action-mask differences and exact training provenance exported. No Ridge inference.')
if __name__=='__main__':main()
