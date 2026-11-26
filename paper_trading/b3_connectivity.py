"""Bounded real read-only probe; only a fixed, sanitized result is exported.

python -m paper_trading.b3_connectivity --prepare
Refreshes ONLY the five-equity pilot mapping from the official BOD master.
Never emits or persists the credential or the one-use WebSocket URL.
"""
import argparse
import asyncio
import gzip
import hashlib
import io
import json
from datetime import datetime, timezone
from urllib.parse import urlsplit
import httpx
from websockets.asyncio.client import connect
from .b3_config import ROOT, load_settings, silence_upstream_logs

PILOT = ('RELIANCE','HDFCBANK','ICICIBANK','INFY','TCS')
MASTER_URL = 'https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz'
AUTH_URL = 'https://api.upstox.com/v3/feed/market-data-feed/authorize'
STATUS_URL = 'https://api.upstox.com/v2/market/status/NSE'
MAPPING_PATH = ROOT / 'outputs/b3/v1/instrument_mapping.json'

def trusted_socket(url):
    try:
        p=urlsplit(url)
        return (p.scheme=='wss' and (p.hostname or '').endswith('.upstox.com')
                and not p.username and not p.password and p.port in (None,443)
                and not p.fragment)
    except (ValueError,TypeError):return False

def http_failure(code):
    return {401:'AUTHENTICATION_REJECTED',403:'ACCESS_DENIED',429:'RATE_LIMITED'}.get(code,'PROVIDER_HTTP_FAILURE')

class SafeConnect(connect):
    def process_redirect(self,exc):
        result=super().process_redirect(exc)
        if isinstance(result,str) and not trusted_socket(result):
            return ValueError('Untrusted provider redirect')
        return result

def select_pilot(rows):
    result={}
    for symbol in PILOT:
        candidates=[r for r in rows if r.get('trading_symbol')==symbol and r.get('segment')=='NSE_EQ' and r.get('exchange')=='NSE' and r.get('instrument_type')=='EQ']
        if len(candidates)!=1:raise ValueError('ambiguous or unavailable instrument')
        r=candidates[0]; key=r.get('instrument_key'); isin=r.get('isin')
        if not isinstance(key,str) or not key.startswith('NSE_EQ|') or not isinstance(isin,str) or len(isin)!=12 or not r.get('tick_size'):
            raise ValueError('incomplete official instrument identity')
        result[key]=dict(symbol=symbol,trading_symbol=symbol,isin=isin,instrument_key=key,
                         exchange='NSE',segment='NSE_EQ',instrument_type='EQ',series='EQ',
                         series_evidence='official instrument_type EQ',tick_size=r['tick_size'],name=r.get('name',symbol),eligible=True,
                         cas_eligible=r.get('cas_eligible'))
    return result

def read_mapping(now=None):
    if not MAPPING_PATH.is_file():return {}
    try:
        data=json.loads(MAPPING_PATH.read_text())
        age=((now or datetime.now(timezone.utc))-datetime.fromisoformat(data['retrieved_at'])).total_seconds()
        if not 0<=age<=86400 or data['source_url']!=MASTER_URL:return {}
        mapping=data['mapping']
        if len(mapping)!=5 or {r['symbol'] for r in mapping.values()}!=set(PILOT):return {}
        return mapping
    except (KeyError,ValueError,TypeError):return {}

def save_mapping(data):
    """Immutable content-addressed observations; only the local pointer moves."""
    MAPPING_PATH.parent.mkdir(parents=True,exist_ok=True)
    def archive(payload):
        digest=hashlib.sha256(payload.encode()).hexdigest()
        path=MAPPING_PATH.with_name('instrument_mapping.'+digest[:16]+'.json')
        if not path.exists():
            with path.open('x') as f:f.write(payload)
    if MAPPING_PATH.is_file():archive(MAPPING_PATH.read_text())
    payload=json.dumps(data,indent=2)+'\n'
    archive(payload)
    MAPPING_PATH.write_text(payload)

async def probe(settings, *, prepare=False, client_factory=httpx.AsyncClient, connector=SafeConnect):
    silence_upstream_logs()
    out=dict(schema_version='B3_CONNECTIVITY_V1',provider='Upstox',feed_version='V3',
             checked_at=datetime.now(timezone.utc).isoformat(),token_present=bool(settings.token),
             authentication='NOT_ATTEMPTED',authorization='NOT_ATTEMPTED',websocket='NOT_ATTEMPTED',
             retries=0,real_orders_enabled=False)
    if settings.error or not settings.token:
        return out|dict(error=settings.error or 'TOKEN_MISSING')
    stage='authentication'
    try:
        async with client_factory(timeout=15,follow_redirects=False) as c:
            headers={'Authorization':'Bearer '+settings.token,'Accept':'application/json'}
            r=await c.get(STATUS_URL,headers=headers)
            if r.status_code!=200:return out|dict(error=http_failure(r.status_code),failed_stage=stage,http_status=r.status_code)
            body=r.json()
            if body.get('status')!='success':return out|dict(error='INVALID_PROVIDER_RESPONSE',failed_stage=stage)
            out['authentication']='SUCCESS'
            # Whitelist status, not a provider body or error string.
            status=body.get('data',{}).get('status')
            out['exchange_status']=status if status in ('NORMAL_OPEN','NORMAL_CLOSE','PRE_OPEN_START','PRE_OPEN_END','CLOSING_START','CLOSING_END') else 'UNKNOWN'
            stage='authorization'
            r=await c.get(AUTH_URL,headers=headers)
            if r.status_code!=200:return out|dict(error=http_failure(r.status_code),failed_stage=stage,http_status=r.status_code)
            url=r.json()['data']['authorized_redirect_uri']
            if not trusted_socket(url):return out|dict(error='UNTRUSTED_ENDPOINT',failed_stage=stage)
            out['authorization']='SUCCESS'
            stage='websocket'
            async with connector(url,open_timeout=15,close_timeout=5,ping_interval=20,max_size=2_000_000,max_queue=8):
                out['websocket']='SUCCESS'
            out['clean_disconnect']=True
            if prepare:
                stage='instrument_master'
                r=await c.get(MASTER_URL)
                if r.status_code!=200:return out|dict(error=http_failure(r.status_code),failed_stage=stage)
                if len(r.content)>32_000_000:raise ValueError('oversize master')
                with gzip.GzipFile(fileobj=io.BytesIO(r.content)) as gz:
                    raw=gz.read(100_000_001)
                if len(raw)>100_000_000:raise ValueError('oversize expanded master')
                mapping=select_pilot(json.loads(raw))
                data=dict(schema_version='UPSTOX_PILOT_MAPPING_V1',source_url=MASTER_URL,
                          source_sha256=hashlib.sha256(r.content).hexdigest(),retrieved_at=out['checked_at'],mapping=mapping)
                # Acquisition output, never the original master or credentials.
                save_mapping(data)
                out['mapped_symbols']=[mapping[k]['symbol'] for k in sorted(mapping)]
    except Exception:
        return out|dict(error='NETWORK_OR_PROTOCOL_FAILURE',failed_stage=stage)
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--prepare',action='store_true');args=p.parse_args()
    result=asyncio.run(probe(load_settings(),prepare=args.prepare))
    print(json.dumps(result,indent=2))
    return 0 if 'error' not in result else 1

if __name__=='__main__':raise SystemExit(main())
