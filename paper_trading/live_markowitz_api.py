"""Actual QuantLab composition over sealed current Rank/S2/S3 admission facts."""
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from fastapi.responses import FileResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from .qualified_rank_api import create_app as existing_app
from .live_strategies import catalog

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/rama_live_markowitz_qualification/v1'
PAYLOAD_SHA256='b8abf7ef91273769529031db3d2f2ded0f8b27a41868d7469c655b4097ae51c6'
INPUT_MANIFEST_SHA256='09575a31ef3b63d05890c28ac1e3198fd60210a0e5e4a9e583ee708157a3ec68'

def read_qualification():
    catalog()  # Existing model/control/genuine-ledger drift refusal.
    raw=(OUT/'qualification_payload.json').read_bytes();manifest=(OUT/'input_manifest.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PAYLOAD_SHA256 or hashlib.sha256(manifest).hexdigest()!=INPUT_MANIFEST_SHA256:
        raise ValueError('QUALIFICATION_BINDING_CHANGED')
    for name,expected in json.loads(manifest)['sha256'].items():
        p=(ROOT/name).resolve()
        if not p.is_relative_to(ROOT) or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise ValueError('INPUT_CHANGED')
    predecessor=json.loads((ROOT/'outputs/rama_live_cutoff_extension/v1/completion_receipt.json').read_text())
    for name,expected in predecessor['sha256'].items():
        p=(ROOT/name).resolve()
        if not p.is_relative_to(ROOT) or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise ValueError('RANK_EVIDENCE_CHANGED')
    result=json.loads(raw)
    if result['s2']['weights'] is not None or result['s3']['weights'] is not None:raise ValueError('UNEXPECTED_CURRENT_PORTFOLIO')
    return result

def create_app(*args,**kwargs):
    app=existing_app(*args,**kwargs);before={id(r) for r in app.router.routes}
    @app.get('/api/v2/live-markowitz')
    def qualification():
        try:result=read_qualification()
        except (ValueError,OSError,KeyError):
            return JSONResponse({'error':{'code':'QUALIFICATION_EVIDENCE_INVALID','message':'Sealed inputs changed or unavailable; no portfolio emitted.'}},503)
        # Current account remains separate. No quote is invented and no account
        # position is assumed to equal the admitted Rank target.
        account=app.state.authorized_engine.account()
        result['portfolio_snapshot']=dict(mode='AUTHORIZED_LIVE',initialized=account.get('initialized',False),
            epoch=account.get('epoch'),revision=account.get('revision'),cash_paise=account.get('cash_paise'),
            holdings={r['symbol']:r['quantity'] for r in account.get('positions',[])},
            current_weights=None,reason='S2 target absent; no current source-qualified valuation/order preview computed')
        result['served_at']=datetime.now(timezone.utc).isoformat()
        result['dated_snapshot_only']=datetime.now(timezone.utc)>=datetime.fromisoformat(result['rank']['signal_session']+'T09:15:00+05:30')
        return result
    @app.middleware('http')
    async def no_execution(request,call_next):
        if request.url.path.startswith('/api/v2/live-markowitz') and request.method not in ('GET','HEAD','OPTIONS'):
            return JSONResponse({'error':{'code':'SHADOW_ONLY','message':'Qualification is read-only; no calculation or execution endpoint.'}},403)
        return await call_next(request)
    web=OUT/'web'
    if web.is_dir():
        app.mount('/markowitz-assets',StaticFiles(directory=web),name='markowitz-workspace-assets')
        def workspace():return FileResponse(web/'live-markowitz.html')
        for path in ['/','/live-strategies','/markets','/watchlist','/portfolio','/orders','/quant','/strategy','/settings','/stocks/{symbol}']:
            app.add_api_route(path,workspace,methods=['GET'],include_in_schema=False)
    additions=[r for r in app.router.routes if id(r) not in before]
    app.router.routes[:]=additions+[r for r in app.router.routes if id(r) in before]
    return app
