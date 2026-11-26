"""Hash-bound exploratory ingress and bounded authorized source corroboration."""
import json,time
from datetime import datetime,timezone
from urllib.parse import quote
import httpx
import numpy as np
import pandas as pd
from research.b4.audit import candles
from research.nse_direct_a35.data import FreeSourceStore
from research.nse_direct_a35 import CAPABILITY
from research.nse_data_recovery.controls import digest,json_new,write_new
from paper_trading.b3_config import ROOT,load_settings,silence_upstream_logs
from paper_trading.b3_universe import active
from paper_trading.research_adapter import ResearchAdapter

OUT=ROOT/'outputs/b4_2/v1'

def prepare():
    store=FreeSourceStore();r=store.load_returns(capability=CAPABILITY,as_of='2023-12-31')
    json_new(OUT/'input_binding.json',dict(source_run=str(store.run),receipt_sha256=digest(store.run/'ingress_receipt.json'),
        capability=CAPABILITY,rows=len(r),assets=list(r.columns),valid_returns=int(r.notna().sum().sum()),
        publication='conservatively available next session; historical vintage unverified',execution=False,total_return=False))
    write_new(OUT/'screened_returns.parquet',r.to_parquet())
    settings=load_settings();silence_upstream_logs();mapping,_=active(ResearchAdapter().instruments)
    by_symbol={v['symbol']:k for k,v in mapping.items()};receipts=[]
    # Six ordinary GETs, no retries or parallel bursts; authenticated read only.
    if settings.enabled:
        with httpx.Client(timeout=15,follow_redirects=False) as c:
            for symbol in ('ICICIBANK','INFY','TCS'):
                key=by_symbol.get(symbol)
                if not key:continue
                for kind,route in [('daily',f'/v3/historical-candle/{quote(key,safe="")}/days/1/2023-12-31/2017-01-01'),('weekly',f'/v3/historical-candle/{quote(key,safe="")}/weeks/1/2023-12-31/2017-01-01')]:
                    row=dict(symbol=symbol,kind=kind,url='https://api.upstox.com'+route,retrieved_at=datetime.now(timezone.utc).isoformat())
                    try:
                        with c.stream('GET',row['url'],headers={'Authorization':'Bearer '+settings.token,'Accept':'application/json'}) as response:
                            row['http_status']=response.status_code
                            if response.status_code in (401,403,429):
                                receipts.append(row|dict(status='DENIED_STOP'));json_new(OUT/'acquisition.json',receipts);return
                            response.raise_for_status();chunks=[];n=0
                            for chunk in response.iter_bytes():
                                n+=len(chunk)
                                if n>4_000_000:raise ValueError('response budget')
                                chunks.append(chunk)
                        raw=b''.join(chunks);payload=json.loads(raw)
                        if payload.get('status')!='success':raise ValueError('unsuccessful response')
                        p=OUT/'private_provider'/f'{symbol}_{kind}.json';write_new(p,raw);p.chmod(0o600)
                        row.update(status='RECEIVED_NOT_CERTIFIED',path=str(p.relative_to(ROOT)),sha256=digest(p))
                    except Exception as e:row.update(status='BOUNDED_FAILURE',error_type=type(e).__name__)
                    receipts.append(row);time.sleep(.5)
    json_new(OUT/'acquisition.json',receipts)

def reconcile():
    r=pd.read_parquet(OUT/'screened_returns.parquet');rows=[];coverage=[]
    ref=pd.read_csv(ROOT/'outputs/nse_a3_5_data_recovery/v1/price_reconciliation.csv')
    acq=json.loads((OUT/'acquisition.json').read_text());samples=[]
    for receipt in acq:
        if receipt['kind']!='daily' or receipt['status']!='RECEIVED_NOT_CERTIFIED':continue
        path=ROOT/receipt['path']
        if digest(path)!=receipt['sha256']:raise ValueError('source changed')
        f=candles(json.loads(path.read_text())).set_index('date');symbol=receipt['symbol']
        q=f.close.pct_change(fill_method=None).reindex(r.index)
        for date,value in q.items():
            screened=r.at[date,symbol];agreement=bool(pd.notna(screened) and pd.notna(value) and abs(value-screened)<=1e-4)
            rows.append(dict(date=str(date.date()),symbol=symbol,provider_price_return=float(value) if pd.notna(value) else None,
                screened_return=float(screened) if pd.notna(screened) else None,
                status='EXPLORATORY_CROSS_SOURCE_AGREEMENT' if agreement else 'EXCLUDED_OR_DISAGREEMENT',sha256=receipt['sha256'],
                capability=CAPABILITY if agreement else None,execution=False))
        coverage.append(dict(symbol=symbol,rows=len(f),missing_sessions=[str(x.date()) for x in r.index.difference(f.index)],
            return_agreement=sum(x['status']=='EXPLORATORY_CROSS_SOURCE_AGREEMENT' and x['symbol']==symbol for x in rows)))
        for _,v in ref[ref.symbol.eq(symbol)&ref.date.lt('2024')].iterrows():
            date=pd.Timestamp(v.date)
            if date in f.index:samples.append(dict(symbol=symbol,date=v.date,official_origin_accepted=bool(v.source_origin_accepted),
                match=all(abs(f.at[date,k]-v['nse_'+k])<=.011 for k in ('open','high','low','close')),nse_sha256=v.source_sha256,provider_sha256=receipt['sha256']))
        weekly=next((e for e in acq if e['symbol']==symbol and e['kind']=='weekly' and e['status']=='RECEIVED_NOT_CERTIFIED'),None)
        if weekly:
            w=candles(json.loads((ROOT/weekly['path']).read_text())).set_index('date');checks=[]
            for date,v in w.iterrows():
                week=f[(f.index>=date)&(f.index<date+pd.Timedelta(days=7))]
                if len(week):checks.append(abs(float(week.close.iloc[-1])-float(v.close))<=.011)
            coverage[-1]['weekly_close_checks']=len(checks);coverage[-1]['weekly_close_matches']=sum(checks)
    write_new(OUT/'return_reconciliation.parquet',pd.DataFrame(rows).to_parquet(index=False))
    json_new(OUT/'data_repair.json',dict(coverage=coverage,official_samples=samples,execution=False,
        price_units='No inverse scaling or dividend adjustment inferred',
        actions='B4 original action responses cover no 2017–2023 events; no absence inference',
        identity='Current unique unchanged ISIN for pilot symbols; four known changed ISINs remain historically unresolved',
        verified='Only exact source-origin-accepted sampled prices; not verified return chains',
        exploratory='Hash-qualified screened returns, further cross-source corroborated rows where observed',
        excluded='Existing invalid/action/identity return intervals remain missing; new disagreements are not repaired',
        permission='Private configured research only; no public raw-data redistribution inferred'))

if __name__=='__main__':prepare();reconcile()
