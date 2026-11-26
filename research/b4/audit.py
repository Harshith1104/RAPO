"""Provider receipts are evidence, never automatic execution certification."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from research.nse_data_recovery.controls import json_new,write_new,digest
from .acquire import ROOT,OUT

def candles(payload):
    rows=payload.get('data',{}).get('candles')
    if payload.get('status')!='success' or not isinstance(rows,list) or not rows:raise ValueError('missing candle observations')
    if any(not isinstance(r,list) or len(r)!=7 for r in rows):raise ValueError('unknown candle schema')
    f=pd.DataFrame(rows,columns=['timestamp','open','high','low','close','volume','open_interest'])
    stamp=pd.to_datetime(f.timestamp,utc=True,errors='raise')
    f['date']=stamp.dt.tz_convert('Asia/Kolkata').dt.tz_localize(None).dt.normalize()
    if f.date.duplicated().any():raise ValueError('duplicate daily bars')
    prices=f[['open','high','low','close']].apply(pd.to_numeric,errors='coerce')
    if not np.isfinite(prices).all().all() or (prices<=0).any().any():raise ValueError('invalid price')
    if (prices.low>prices[['open','close']].min(axis=1)).any() or (prices.high<prices[['open','close']].max(axis=1)).any():raise ValueError('invalid OHLC envelope')
    if (pd.to_numeric(f.volume,errors='coerce').fillna(-1)<0).any():raise ValueError('invalid volume')
    return f.sort_values('date').reset_index(drop=True)

def require_execution(evidence):
    # Existing capability flags are NOT translated into stronger permissions.
    keys=('authentic_unadjusted_units','complete_actions','historical_identity_continuity','price_availability_supported')
    if evidence.get('capability')!='B4_EXPLICITLY_REVIEWED_EXECUTION_INPUT' or not all(evidence.get(k) is True for k in keys):
        raise PermissionError('Historical executions blocked: return screening/provider receipt is not execution evidence')

def main():
    receipt=json.loads((OUT/'acquisition.json').read_text())
    reference_path=ROOT/'outputs/nse_a3_5_data_recovery/v1/price_reconciliation.csv'
    reference=pd.read_csv(reference_path);rows=[];coverage=[];actions=[]
    from research.nse_direct_a35.data import FreeSourceStore
    from research.nse_direct_a35 import CAPABILITY
    store=FreeSourceStore();r=store.load_returns(capability=CAPABILITY,as_of='2023-12-31')
    for e in receipt['files']:
        if e['status']!='RECEIVED_NOT_YET_QUALIFIED':continue
        path=ROOT/e['path']
        if digest(path)!=e['sha256']:raise ValueError('acquired original changed')
        body=json.loads(path.read_text())
        if e['kind']=='actions':
            dates=pd.to_datetime([x.get('expiry_date') for x in body['data']],format='%d %b %Y',errors='coerce')
            actions.append(dict(symbol=e['symbol'],events=len(dates),development_period_events=int(((dates.year>=2017)&(dates.year<=2023)).sum()),
                min_effective=str(dates.min().date()) if len(dates) else None,max_effective=str(dates.max().date()) if len(dates) else None,
                establishes_complete_development_history=False,source_sha256=e['sha256']))
            continue
        f=candles(body);csvpath=OUT/f'{e["symbol"]}_provider_audit.csv'
        close=f.set_index('date').close;missing=r.index.difference(close.index)
        coverage.append(dict(symbol=e['symbol'],rows=len(f),start=str(f.date.min().date()),end=str(f.date.max().date()),
            missing_sessions=[str(d.date()) for d in missing],source_sha256=e['sha256'],adjustment_basis='UNKNOWN_PENDING_RECONCILIATION'))
        for _,ref in reference[reference.symbol.eq(e['symbol']) & reference.date.lt('2024-01-01')].iterrows():
            d=pd.Timestamp(ref.date);q=f[f.date.eq(d)]
            if q.empty:continue
            q=q.iloc[0];ratio=[float(q[k])/float(ref['nse_'+k]) for k in ('open','high','low','close')]
            match=all(abs(float(q[k])-float(ref['nse_'+k]))<=.011 for k in ('open','high','low','close'))
            rows.append(dict(symbol=e['symbol'],date=ref.date,provider_close=float(q.close),nse_close=float(ref.nse_close),
                all_ohlc_match=match,median_provider_to_nse_ratio=float(np.median(ratio)),
                nse_origin_accepted=bool(ref.source_origin_accepted),nse_source_sha256=ref.source_sha256,provider_sha256=e['sha256'],
                decision='EXACT_OBSERVATION_ONLY' if match else 'NOT_UNADJUSTED_EXECUTION_UNITS'))
    write_new(OUT/'provider_nse_reconciliation.csv',pd.DataFrame(rows).to_csv(index=False).encode())
    json_new(OUT/'provider_qualification.json',dict(schema_version='B4_PROVIDER_AUDIT_V1',coverage=coverage,corporate_actions=actions,
        acquisition_requests=len(receipt['files']),received_originals=sum(e['status']=='RECEIVED_NOT_YET_QUALIFIED' for e in receipt['files']),
        failed_requests=sum(e['status']!='RECEIVED_NOT_YET_QUALIFIED' for e in receipt['files']),
        comparison_rows=len(rows),exact_ohlc_rows=sum(x['all_ohlc_match'] for x in rows),
        exact_observations_do_not_certify_whole_series=True,original_reference_sha256=digest(reference_path),
        historical_execution=False,blockers=['HDFCBANK acquired 2023 OHLC are scaled relative to authentic NSE units',
            'Action endpoint returned zero 2017–2023 events; absence is not evidence of no corporate actions',
            'Four contemporary ISIN changes do not establish historical continuity',
            'No independently supported historical availability/vintage'],
        empirical_research_scope='Existing screened analytical returns only; no new raw/trading/total-return permissions'))

if __name__=='__main__':main()
