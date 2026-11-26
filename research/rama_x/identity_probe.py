"""Two bounded read-only probes for known archived/current ISINs, no relinking."""
import json,time
from datetime import datetime,timezone
from urllib.parse import quote
import httpx
from paper_trading.b3_config import ROOT,load_settings,silence_upstream_logs
from paper_trading.research_adapter import ResearchAdapter
from paper_trading.b3_universe import active
from research.nse_data_recovery.controls import json_new,write_new,digest
OUT=ROOT/'outputs/b4_2/v2'

def main():
    silence_upstream_logs();settings=load_settings();instrument=ResearchAdapter().instruments
    mapping,_=active(instrument);current=next(v for v in mapping.values() if v['symbol']=='DRREDDY')
    rows=[]
    if settings.enabled:
        with httpx.Client(timeout=15,follow_redirects=False) as c:
            for label,isin in [('archived',instrument['DRREDDY']['isin']),('current',current['isin'])]:
                url='https://api.upstox.com/v3/historical-candle/'+quote('NSE_EQ|'+isin,safe='')+'/days/1/2023-01-17/2023-01-16'
                e=dict(symbol='DRREDDY',identity=label,isin=isin,url=url,retrieved_at=datetime.now(timezone.utc).isoformat())
                try:
                    with c.stream('GET',url,headers={'Authorization':'Bearer '+settings.token,'Accept':'application/json'}) as r:
                        e['http_status']=r.status_code
                        if r.status_code in (401,403,429):rows.append(e|dict(status='DENIED_STOP'));break
                        if r.status_code!=200:rows.append(e|dict(status='UNAVAILABLE_NOT_RELINKED'));continue
                        chunks=[];total=0
                        for chunk in r.iter_bytes():
                            total+=len(chunk)
                            if total>500_000:raise ValueError('probe byte cap')
                            chunks.append(chunk)
                    raw=b''.join(chunks);body=json.loads(raw)
                    path=OUT/'identity_probes'/(label+'.json');write_new(path,raw);path.chmod(0o600)
                    e.update(status='RECEIVED_NOT_CONTINUITY_PROOF',sha256=digest(path),candles=len(body.get('data',{}).get('candles',[])))
                except Exception as ex:e.update(status='BOUNDED_FAILURE',error_type=type(ex).__name__)
                rows.append(e);time.sleep(.5)
    json_new(OUT/'older_identity_probe.json',dict(request_budget=2,results=rows,automatic_history_relinking=False))

if __name__=='__main__':main()
