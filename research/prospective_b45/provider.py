"""Bounded, allowlisted GETs. Only the existing secure backend loader sees credentials."""
import json,time
from urllib.parse import quote
import httpx
from .ledger import clock

class SourceFailure(ValueError):pass

class HistoricalCandleSource:
    def __init__(self,settings,client=None):
        self.settings=settings;self.client=client;self.last=0
    def get(self,kind,key=None,start=None,end=None):
        if kind not in ('daily','actions','master'):raise ValueError('only allowlisted market-data GETs')
        if kind!='master' and (self.settings.error or not self.settings.enabled or not self.settings.token):raise SourceFailure('SOURCE_CONFIGURATION_UNAVAILABLE')
        if key is not None and not __import__('re').fullmatch(r'NSE_EQ\|IN[A-Z0-9]{9}[0-9]',key):raise ValueError('invalid instrument key')
        if kind=='daily':
            from datetime import date
            a,b=date.fromisoformat(start),date.fromisoformat(end)
            if a>b or (b-a).days>365:raise ValueError('bounded daily date range required')
            url=f'https://api.upstox.com/v3/historical-candle/{quote(key,safe="")}/days/1/{end}/{start}'
        elif kind=='actions':url='https://api.upstox.com/v2/fundamentals/'+key.split('|')[1]+'/corporate-actions'
        else:url='https://assets.upstox.com/market-quote/instruments/exchange/NSE.json.gz'
        headers={'Accept':'application/json'} if kind=='master' else {'Accept':'application/json','Authorization':'Bearer '+self.settings.token}
        owned=self.client is None;c=self.client or httpx.Client(timeout=12,follow_redirects=False)
        try:
            for attempt in range(2):
                delay=max(0,.5-(time.monotonic()-self.last))
                if delay:time.sleep(delay)
                self.last=time.monotonic()
                try:
                    with c.stream('GET',url,headers=headers) as response:
                        code=response.status_code
                        if code in (401,403,429):raise SourceFailure({401:'AUTHENTICATION_REJECTED',403:'ACCESS_DENIED',429:'RATE_LIMITED_STOP'}[code])
                        if code>=500 and attempt==0:continue
                        if code!=200:raise SourceFailure('PROVIDER_HTTP_'+str(code))
                        chunks=[];n=0;limit=32_000_000 if kind=='master' else 4_000_000
                        for chunk in response.iter_bytes():
                            n+=len(chunk)
                            if n>limit:raise SourceFailure('RESPONSE_SIZE_EXCEEDED')
                            chunks.append(chunk)
                    return b''.join(chunks),dict(provider='Upstox',url=url,retrieved_at=clock().isoformat(),http_status=code,attempts=attempt+1)
                except httpx.HTTPError:
                    if attempt==1:raise SourceFailure('PROVIDER_UNAVAILABLE') from None
            raise SourceFailure('TRANSIENT_FAILURE_BUDGET_EXHAUSTED')
        finally:
            if owned:c.close()
