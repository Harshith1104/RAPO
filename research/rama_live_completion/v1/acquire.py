"""Explicit single-run status check and one minimum-cohort history capability sample."""
import asyncio,gzip,io,json
from urllib.parse import quote
from types import SimpleNamespace
import httpx
from paper_trading.b3_config import ROOT,load_settings,silence_upstream_logs
from paper_trading.b3_connectivity import MASTER_URL,http_failure
from paper_trading.b3_universe import resolve
from paper_trading.strategy_quote_check import bounded,store,now
from research.rama_live_paper_operational_readiness.v1.audit import account_snapshot
from .evidence import OUT,save

async def pilot(settings,status):
    result=dict(status='BLOCKED_PENDING_EXTERNAL_SOURCE',purpose='Bounded feasibility sample for missing original-universe causal prefix',
        symbol='ADANIPORTS',from_date='2024-01-01',to_date='2024-05-01',requests=0,retries=0,
        maximum_requests=2,permission='Existing configured private Upstox read-only research history scope; no broader NSE automation right inferred',
        admission=False,original_publication_time=None,raw_candles_are_not_identity_action_or_basis_proof=True)
    if status.get('authentication')!='SUCCESS':return result|dict(error='CURRENT_AUTHENTICATION_REQUIRED')
    try:
        async with httpx.AsyncClient(timeout=8,follow_redirects=False) as c:
            result['requests']+=1
            async with c.stream('GET',MASTER_URL) as r:
                r.raise_for_status();parts=[];n=0
                async for chunk in r.aiter_bytes():
                    n+=len(chunk)
                    if n>32000000:raise ValueError('size')
                    parts.append(chunk)
            raw=b''.join(parts);result['master_source']=store(OUT/'acquisition','NSE.json.gz',raw)|dict(url=MASTER_URL)
            with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f:expanded=f.read(100000001)
            if len(expanded)>100000000:raise ValueError('size')
            req=json.loads((ROOT/'outputs/rama_live_hmm_qualification/v1/frozen_HMM_requirements.json').read_text())
            reviews={r['symbol']:r for r in json.loads((ROOT/'outputs/b4_8/provenance_closure_v3/forty_stock_evidence_matrix.json').read_text())}
            # Resolve all original names to inventory capability, acquire history for one only.
            mapping,report=resolve(json.loads(expanded),{s:dict(isin=reviews[s]['isin']) for s in req['original_universe']})
            result['current_identities']=report
            current=report['ADANIPORTS']['current_identity']
            if not current:result['error']='PILOT_CURRENT_IDENTITY_UNAVAILABLE';return result
            url='https://api.upstox.com/v3/historical-candle/'+quote(current['instrument_key'],safe='')+'/days/1/2024-05-01/2024-01-01'
            result['requests']+=1
            async with c.stream('GET',url,headers={'Authorization':'Bearer '+settings.token,'Accept':'application/json'}) as r:
                result['history_http']=r.status_code
                if r.status_code!=200:return result|dict(error=http_failure(r.status_code))
                parts=[];n=0
                async for chunk in r.aiter_bytes():
                    n+=len(chunk)
                    if n>3000000:raise ValueError('size')
                    parts.append(chunk)
            raw=b''.join(parts);body=json.loads(raw)
            if body.get('status')!='success':raise ValueError('history')
            result.update(source=store(OUT/'acquisition','ADANIPORTS_2024_prefix.json',raw)|dict(url=url),
                candle_rows=len(body['data']['candles']),result='SOURCE_CONTENT_RECEIVED_NOT_ADMITTED',
                exact_remaining_action='Provide complete dated action/identity and raw-versus-adjusted basis for 2024 prefix, realized trading calendar, source stability/completeness and remaining >=29 names. Current master does not certify 2024 identity.')
    except Exception:result['error']='BOUNDED_SOURCE_REQUEST_FAILED'
    return result

async def main():
    if (OUT/'actual_provider_verification.json').exists():raise ValueError('EXPLICIT_RUN_ALREADY_RECORDED')
    a=account_snapshot(ROOT/'paper_trading/runtime/b0-authorized.sqlite3')
    save('actual_account_snapshot.json',a)
    silence_upstream_logs();settings=load_settings()
    result=await bounded(settings,SimpleNamespace(account=lambda:a),OUT/'provider_check')
    save('actual_provider_verification.json',result)
    sample=await pilot(settings,result);save('hmm_source_capability_sample.json',sample)
    print(json.dumps(dict(authentication=result.get('authentication'),exchange_status=result.get('exchange_status'),
        quote_observations=result.get('observations_received',0),quote_check_http=result.get('http_requests',0),
        history_sample_requests=sample['requests'],history_sample_rows=sample.get('candle_rows'),history_sample_error=sample.get('error'),orders=0)))

if __name__=='__main__':asyncio.run(main())
