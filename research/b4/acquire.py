"""Bounded read-only Upstox pilot; never exports credentials or error bodies."""
import json,time
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import quote
import httpx
from paper_trading.b3_config import ROOT,load_settings,silence_upstream_logs
from paper_trading.b3_universe import active
from paper_trading.research_adapter import ResearchAdapter
from research.nse_data_recovery.controls import json_new,write_new,digest

OUT=ROOT/'outputs/b4/v1'

def main():
    silence_upstream_logs();settings=load_settings();receipts=[]
    if not settings.enabled:
        json_new(OUT/'acquisition.json',dict(status='UNAVAILABLE',reason=settings.error,requests=0));return
    mapping,_=active(ResearchAdapter().instruments)
    by_symbol={v['symbol']:k for k,v in mapping.items()}
    with httpx.Client(timeout=15,follow_redirects=False) as c:
        for symbol in ('RELIANCE','HDFCBANK','ICICIBANK','INFY','TCS'):
            if symbol not in by_symbol:continue
            key=by_symbol[symbol];isin=key.split('|')[1]
            routes={'daily':f'/v3/historical-candle/{quote(key,safe="")}/days/1/2023-12-31/2017-01-01',
                    'actions':f'/v2/fundamentals/{isin}/corporate-actions'}
            for kind,route in routes.items():
                url='https://api.upstox.com'+route
                row=dict(symbol=symbol,kind=kind,url=url,instrument_key=key,retrieved_at=datetime.now(timezone.utc).isoformat())
                try:
                    with c.stream('GET',url,headers={'Authorization':'Bearer '+settings.token,'Accept':'application/json'}) as r:
                        row['http_status']=r.status_code
                        if r.status_code in (401,403,429):
                            receipts.append(row|dict(status='DENIED_STOP_ALL_REQUESTS'));json_new(OUT/'acquisition.json',dict(status='STOPPED',files=receipts));return
                        r.raise_for_status();raw=b''.join(r.iter_bytes())
                        if len(raw)>4_000_000:raise ValueError('response budget')
                    data=json.loads(raw)
                    if data.get('status')!='success':raise ValueError('unsuccessful provider body')
                    p=OUT/'private_provider'/f'{symbol}_{kind}.json';write_new(p,raw)
                    p.chmod(0o600)
                    row.update(status='RECEIVED_NOT_YET_QUALIFIED',path=str(p.relative_to(ROOT)),sha256=digest(p),bytes=len(raw))
                    if kind=='daily':row['candles']=len(data.get('data',{}).get('candles',[]))
                except Exception as e:row.update(status='BOUNDED_REQUEST_FAILED',error_type=type(e).__name__)
                receipts.append(row);time.sleep(.5)
    json_new(OUT/'acquisition.json',dict(status='BOUNDED_PILOT_COMPLETE',request_budget=10,files=receipts,
        permission='Configured private read-only user scope; no redistribution; retention/adjustment basis not independently established'))

if __name__=='__main__':main()
