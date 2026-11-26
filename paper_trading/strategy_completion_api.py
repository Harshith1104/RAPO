"""Explicit local-only acquisition and safe preview over existing account/bridge."""
import asyncio,json,uuid
import hashlib
from datetime import datetime
from fastapi.responses import FileResponse
from fastapi.responses import JSONResponse
from pydantic import BaseModel,ConfigDict,Field
from .b3_config import ROOT,load_settings
from .paper_strategy_bridge import bindings,PreviewRequest
from .strategy_completion import LEGACY_IDENTITY,legacy_review,value_account,safe_preview
from .strategy_quote_check import bounded

OUT=ROOT/'outputs/rama_live_completion/v1'
MANIFEST_SHA='2266ec285a0324ce62218194f740404fd437754e4a3237aa0ec670b1116d150b'

def read(name):return json.loads((OUT/name).read_text())

def projection(app,data):
    path=OUT/'input_manifest.json'
    if hashlib.sha256(path.read_bytes()).hexdigest()!=MANIFEST_SHA:raise ValueError('COMPLETION_MANIFEST_CHANGED')
    for name,h in json.loads(path.read_text())['sha256'].items():
        if hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=h:raise ValueError('COMPLETION_EVIDENCE_CHANGED')
    raw=app.state.authorized_engine.account();a=data['account'];target=data['strategies']['S2']
    valuation={k:a[k] for k in ['positions','valuation_paise','valuation_qualified']}
    latest=getattr(app.state,'last_strategy_quote_check',None)
    sample=read('hmm_source_capability_sample.json');master=sample.get('master_source',{})
    verified_at=master.get('received_at');current_identities={}
    try:
        age=(datetime.fromisoformat(data['served_at'])-datetime.fromisoformat(verified_at)).total_seconds()
        if not 0<=age<=86400 or hashlib.sha256((OUT/'acquisition'/master['file']).read_bytes()).hexdigest()!=master['sha256']:raise ValueError('MASTER_EXPIRED_OR_CHANGED')
        expected=dict(target['identities'])|LEGACY_IDENTITY
        for symbol,row in sample['current_identities'].items():
            cur=row['current_identity'];identity=expected.get(symbol)
            if identity and cur and all(cur[k]==identity[k] for k in ['isin','instrument_key']):current_identities[symbol]=cur
        for p in a['positions']:
            if p['symbol'] in current_identities:
                p.update(isin=current_identities[p['symbol']]['isin'],identity_scope='HASH_VERIFIED_CURRENT_MASTER',identity_verified_at=verified_at)
    except (KeyError,ValueError,TypeError,OSError):current_identities={}
    reviews={s:legacy_review(raw,valuation,data['strategies'][s]) for s in ['S1','S2']}
    return dict(legacy_review=reviews['S2'],legacy_reviews=reviews,
        current_master=dict(verified_at=verified_at,valid=bool(current_identities),identities=current_identities,source_sha256=master.get('sha256')),
        required_quote_symbols=sorted(set(target['weights'])|{p['symbol'] for p in a['positions']}),
        latest_explicit_check=latest,last_mission_check=read('actual_provider_verification.json'),
        hmm=read('hmm_resolution.json'),rama_x=read('rama_x_resolution.json'),mse=read('rama_x_metric_validation.json'),
        readiness={s:[
            dict(name='Frozen target binding',status='RESOLVED_BY_ADMISSIBLE_EVIDENCE',detail='Exact saved weights, model and 30 October source cutoff verified.'),
            dict(name='Current instrument master',status='RESOLVED_BY_ADMISSIBLE_EVIDENCE' if all(symbol in current_identities for symbol in set(target['weights'])|{p['symbol'] for p in a['positions']}) else 'BLOCKED_PENDING_EXTERNAL_SOURCE',detail='Bounded 1 November public Upstox master; exact instrument keys and ISINs checked, valid for at most 24 hours. It does not prove historical action or share-unit continuity.'),
            dict(name='Intended decision session',status='BLOCKED_PENDING_SESSION' if data['session_reasons'][s] else 'RESOLVED_BY_ADMISSIBLE_EVIDENCE',detail=', '.join(data['session_reasons'][s]) or 'Within intended 2 November window; independent exchange check still required.'),
            dict(name='Current eligible source quotes',status='RESOLVED_BY_ADMISSIBLE_EVIDENCE' if all(any(q['symbol']==symbol and q['eligible'] for q in data['observations']) for symbol in target['weights']) else 'BLOCKED_PENDING_EXTERNAL_SOURCE',detail='Explicit check only; saved historical quotes cannot qualify this gate.'),
            dict(name='All held positions valued',status='RESOLVED_BY_ADMISSIBLE_EVIDENCE' if a['valuation_qualified'] else 'BLOCKED_PENDING_EXTERNAL_SOURCE',detail='Every holding requires a fresh authenticated identity-matched quote, including APOLLOHOSP.'),
            dict(name='Legacy position policy',status='BLOCKED_PENDING_HUMAN_AUTHORIZATION' if any(p['outside_target'] for p in a['positions']) else 'RESOLVED_BY_ADMISSIBLE_EVIDENCE',detail='Compare the three options. No policy selected and no holding changed.'),
            dict(name='Actual account distance ≤20%',status='BLOCKED_PENDING_EXTERNAL_SOURCE' if reviews[s]['account_target_distance'] is None else 'RESOLVED_BY_ADMISSIBLE_EVIDENCE' if reviews[s]['account_target_distance']<=.2 else 'BLOCKED_PENDING_HUMAN_AUTHORIZATION',detail='Await eligible NAV.' if reviews[s]['account_target_distance'] is None else f"Actual full-account target distance {reviews[s]['account_target_distance']:.8%}, including legacy exposure and cash. Limit stays 20%."),
            dict(name='Supervised execution',status='BLOCKED_PENDING_HUMAN_AUTHORIZATION',detail='DISABLED. No order or settlement capability is enabled by a prediction, quote or preview.')
        ] for s in ['S1','S2']})

class CheckRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    request_id:str=Field(pattern=r'^[A-Za-z0-9_-]{8,64}$')
    account_id:str=Field(pattern='^AUTHORIZED_LIVE$')
    epoch:int=Field(ge=1)
    revision:int=Field(ge=0)

def install(app):
    lock=asyncio.Lock();cache={}
    @app.get('/api/v2/strategy-readiness/evidence/{name}')
    def evidence_file(name:str):
        if name not in ['HMM_30_STOCK_ELIGIBILITY.csv','HMM_UNRESOLVED_STOCK_DATES.csv','HMM_DATE_DEFICITS.csv']:
            return JSONResponse({'error':{'code':'NOT_FOUND'}},404)
        return FileResponse(OUT/name,filename=name,media_type='text/csv')
    @app.middleware('http')
    async def boundary(request,call_next):
        if request.url.path.startswith('/api/v2/strategy-readiness') and request.method not in ['GET','HEAD','OPTIONS']:
            if request.method!='POST' or request.url.path not in ['/api/v2/strategy-readiness/check','/api/v2/strategy-readiness/preview']:
                return JSONResponse({'error':{'code':'PREVIEW_ONLY'}},403)
            origin=request.headers.get('origin')
            if request.client.host not in ['127.0.0.1','::1','testclient'] or request.headers.get('X-B0-Local')!='1' or origin and origin not in ['http://127.0.0.1:8000','http://localhost:8000']:
                return JSONResponse({'error':{'code':'LOCAL_EXPLICIT_ACTION_REQUIRED'}},403)
            raw=await request.body()
            if len(raw)>2048:return JSONResponse({'error':{'code':'REQUEST_TOO_LARGE'}},413)
        return await call_next(request)
    @app.post('/api/v2/strategy-readiness/check')
    async def quote_check(body:CheckRequest):
        a=app.state.authorized_engine.account()
        if (a.get('epoch'),a.get('revision'))!=(body.epoch,body.revision):return JSONResponse({'error':{'code':'ACCOUNT_EPOCH_OR_REVISION_CHANGED'}},409)
        if body.request_id in cache:
            old=cache[body.request_id]
            if old['request']!=body.model_dump():return JSONResponse({'error':{'code':'IDEMPOTENCY_CONFLICT_REFRESH_REQUIRED'}},409)
            return old['result']
        if lock.locked():return JSONResponse({'error':{'code':'BOUNDED_CHECK_ALREADY_RUNNING'}},409)
        async with lock:
            # No credentials on GET/startup and no provider run() or on_quote port.
            settings=load_settings()
            result=await bounded(settings,app.state.authorized_engine,OUT/'explicit_checks'/str(uuid.uuid4()))
            app.state.last_strategy_quote_check=result
            cache[body.request_id]=dict(request=body.model_dump(),result=result)
            while len(cache)>50:cache.pop(next(iter(cache)))
            return result
    @app.post('/api/v2/strategy-readiness/preview')
    def preview(body:PreviewRequest):
        with app.state.provider.lock:
            at,status,quotes,a=app.state.shadow.snapshot();raw=app.state.authorized_engine.account();a['fee_bps']=raw.get('fee_bps')
            if (body.epoch,body.revision)!=(a.get('epoch'),a.get('revision')):return JSONResponse({'error':{'code':'ACCOUNT_EPOCH_OR_REVISION_CHANGED'}},409)
            try:p=safe_preview(bindings()['strategies'][body.strategy],{q.symbol:q for q in quotes},a,status,at)
            except (ValueError,KeyError,OSError):return JSONResponse({'error':{'code':'QUALIFIED_EVIDENCE_INVALID'}},503)
        return dict(calculated_at=at.isoformat(),preview=p,mode='PREVIEW_ONLY',execution_enabled=False,virtual_orders_executed=0)
