"""Measured overlapping sources and exact return-interval diagnostics; no forecasts."""
import json
import numpy as np
import pandas as pd
from research.coverage_b46 import OUT as V1,inspect
from research.nse_data_recovery.controls import digest,json_new
from paper_trading.b3_config import ROOT
from .prepare import OUT
from .audit import load,schedule

def return_intervals(dates,bars,invalid_returns=()):
    runs=[];start=None;length=0;previous=None
    for d in dates:
        valid=previous is not None and previous in bars and d in bars and d not in invalid_returns
        if valid:
            if not length:start=previous
            length+=1
        else:
            if length:runs.append(dict(anchor=start,end=previous,returns=length,closes=length+1))
            length=0
        previous=d
    if length:runs.append(dict(anchor=start,end=previous,returns=length,closes=length+1))
    return length,runs

def main():
    public=json.loads((OUT/'public_evidence.json').read_text());actions=json.loads((OUT/'corporate_actions.json').read_text());overlap=[];calendar=schedule();hist=calendar[:calendar.index('2026-10-22')+1]
    for row in public['rows']:
        symbol=row['symbol'];body,receipt=load(V1/'requests'/f'{symbol}.daily.2.json');bars,_=inspect(body,row['instrument_key'])
        provider=pd.DataFrame(bars.values()).set_index('session_date').sort_index();provider.index=pd.to_datetime(provider.index)
        vendor=pd.read_parquet(ROOT/f'research_data/normalized/daily/aswinv90/{symbol}.parquet').set_index('date');vendor.index=pd.to_datetime(vendor.index)
        if vendor.index.has_duplicates:raise ValueError('vendor ambiguous dates')
        dates=provider.index.intersection(vendor.index);v=vendor.reindex(provider.index);p=provider
        pr=p.close.pct_change(fill_method=None);vr=v.close.pct_change(fill_method=None);good=pr.notna()&vr.notna()
        ratios=v.loc[dates,'close']/p.loc[dates,'close'];rd=(vr-pr)[good]
        oh={c:float((v.loc[dates,c]-p.loc[dates,c]).abs().max()) for c in ('open','high','low','close')}
        event_rows=[]
        for e in actions[symbol]:
            d=pd.Timestamp(e['ex_date']) if e['ex_date'] else None
            if d in provider.index:
                event_rows.append(dict(event_type=e['event_type'],ex_date=e['ex_date'],amount=e['amount'],ratio=e['ratio'],provider_return=None if pd.isna(pr[d]) else float(pr[d]),vendor_return=None if pd.isna(vr[d]) else float(vr[d]),vendor_to_provider_close_ratio=None if pd.isna(v.loc[d,'close']) else float(v.loc[d,'close']/p.loc[d,'close']),
                    interpretation='Observed event-day price return is not a mechanical dividend correction; no adjusted/total return inferred'))
        result=dict(symbol=symbol,overlap_sessions=len(dates),overlap_start=str(dates.min().date()) if len(dates) else None,overlap_end=str(dates.max().date()) if len(dates) else None,
            vendor_to_provider_close_ratio_min=float(ratios.min()),ratio_median=float(ratios.median()),ratio_max=float(ratios.max()),max_absolute_ohlc_difference=oh,
            matched_consecutive_return_pairs=int(good.sum()),mean_absolute_return_difference=float(rd.abs().mean()),max_absolute_return_difference=float(rd.abs().max()),
            matching_volume_count=int(v.loc[dates,'volume'].eq(p.loc[dates,'volume']).sum()),volume_max_absolute_difference=float((v.loc[dates,'volume']-p.loc[dates,'volume']).abs().max()),
            vendor_only_dates=sorted(str(d.date()) for d in vendor.index if provider.index.min()<=d<=provider.index.max() and d not in provider.index),provider_dates_missing_in_vendor=sorted(str(d.date()) for d in provider.index if d not in vendor.index),events=event_rows,
            implication='Cross-source corroboration only, not independent adjustment or identity certification')
        overlap.append(result)
        invalid=set()
        for e in actions[symbol]:
            if e['ex_date'] in calendar:
                i=calendar.index(e['ex_date']);invalid.add(e['ex_date'])
                if i+1<len(calendar):invalid.add(calendar[i+1])
        trailing,runs=return_intervals(hist,bars,invalid)
        row['action_screened_trailing_returns']=trailing;row['action_screened_trailing_closes']=trailing+1 if trailing else 0;row['action_screened_intervals']=runs
        row['overlap']=result;row['current_missing_sessions']=[d for d in calendar[-190:] if d not in bars]
        # Primary observed blocker is explicit; secondary independent checks remain shown.
        if row['symbol'] not in ('BAJFINANCE','DRREDDY','KOTAKBANK','NESTLEIND') and row['events_in_candidate127']:
            row['blockers'].remove('DOCUMENTED_ACTION_IN_CANDIDATE_WINDOW');row['blockers'].insert(0,'DOCUMENTED_ACTION_IN_CANDIDATE_WINDOW');row['first_blocker']=row['blockers'][0]
    public['counts']['action_screened_consecutive126']=sum(r['action_screened_trailing_returns']>=126 for r in public['rows'])
    public['qualification_policy']=dict(version='B46_WINDOW_LOCAL_V2',structural='OHLC valid is not evidence of price adjustment',
        price_return='Documented actions excluded on ex/following return as existing training source; exact frozen service additionally rejects action-crossing required history',
        absence='No universal no-action certificate required; reviewed event coverage, provider adjustment semantics and bounded identity support must jointly support features',
        units='Constant positive price scaling cancels in close returns; time-varying scale does not; no observed jump alone proves neither',
        dividend_total_return='NOT SUPPORTED',execution='NOT SUPPORTED',minimum_stocks=15,minimum_returns=126)
    json_new(OUT/'overlap_reconciliation.json',overlap);json_new(OUT/'return_intervals.json',{r['symbol']:r['action_screened_intervals'] for r in public['rows']})
    for name in ('overlap_reconciliation.json','return_intervals.json','funnel.json','feature_compatibility.json','model_hashes.json','inference_preview.json','calendar.json','corporate_actions.json','identity_matrix.json'):
        path=OUT/name;public['source_hashes'][str(path.relative_to(ROOT))]=digest(path)
    json_new(OUT/'qualified_evidence.json',public);json_new(OUT/'qualified_manifest.json',dict(schema_version='B46_MANIFEST_V2',file='qualified_evidence.json',sha256=digest(OUT/'qualified_evidence.json')))
    print('Overlapping source measurements:',len(overlap),'stocks; no fit or inference; final action-screened return counts corrected at interval boundaries.')
if __name__=='__main__':main()
