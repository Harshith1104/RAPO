"""Actual QuantLab composition: explicit previews; virtual execution disabled."""
from contextlib import asynccontextmanager
from datetime import datetime,timezone
from fastapi.responses import JSONResponse,HTMLResponse,FileResponse
from .live_hmm_api import create_app as existing
from .paper_strategy_bridge import Bridge,PreviewRequest,bindings,ROOT

def create_app(*args,**kwargs):
    app=existing(*args,**kwargs);before={id(r) for r in app.router.routes}
    bridge=Bridge(app.state.shadow,app.state.authorized_engine);app.state.paper_bridge=bridge
    # The inherited factory normally starts a provider loop at lifespan entry.
    # This preview composition explicitly does not start that unattended loop.
    # It can inspect an existing authenticated provider snapshot when supplied
    # by the host application; otherwise quotes honestly remain unavailable.
    @asynccontextmanager
    async def lifespan(_):yield
    app.router.lifespan_context=lifespan
    @app.get('/api/v2/paper-strategy-bridge')
    def status():
        try:
            b=bindings();a=app.state.authorized_engine.account()
            return b|dict(served_at=app.state.engine.clock().isoformat(),
                account=dict(account_id='AUTHORIZED_LIVE',initialized=a.get('initialized',False),
                    epoch=a.get('epoch'),revision=a.get('revision'),cash_paise=a.get('cash_paise'),
                    available_paise=a.get('available_paise'),fee_bps=a.get('fee_bps')),
                provider=app.state.provider.public_status(),execution_authority='DISABLED',
                execution_contract=dict(state='SUPERVISED_VIRTUAL_EXECUTION_DISABLED',
                    activation='Separate explicit user authorization and reviewed implementation required',
                    batch_confirmation_required=True,per_order_confirmation_required=True,
                    revalidate_quote_identity_age_price_generation=True,revalidate_epoch_revision_funds=True,
                    unchanged_guard=dict(max_target_distance=.2,max_stock_hhi=.09),
                    future_virtual_endpoint='/api/v2/orders?mode=AUTHORIZED_LIVE',
                    idempotency_scope='Account epoch and exact reviewed per-order payload',
                    live_broker_endpoint=None,automatic_collection=False))
        except (OSError,ValueError,KeyError):return JSONResponse({'error':{'code':'QUALIFIED_EVIDENCE_INVALID'}},503)
    @app.post('/api/v2/paper-strategy-bridge/preview')
    def preview(body:PreviewRequest):
        try:return bridge.preview(body)
        except (OSError,KeyError):return JSONResponse({'error':{'code':'QUALIFIED_EVIDENCE_INVALID'}},503)
        except ValueError as exc:
            code=str(exc)
            if code not in ['ACCOUNT_EPOCH_OR_REVISION_CHANGED','IDEMPOTENCY_CONFLICT_REFRESH_REQUIRED','QUOTE_OR_SESSION_CHANGED_REFRESH_REQUIRED']:code='QUALIFIED_EVIDENCE_INVALID'
            return JSONResponse({'error':{'code':code}},409 if code!='QUALIFIED_EVIDENCE_INVALID' else 503)
    @app.middleware('http')
    async def boundary(request,call_next):
        path=request.url.path;method=request.method
        # No manual legacy order route can bypass the disabled bridge boundary
        # in this application composition. Preserve the original endpoints/files.
        if method not in ('GET','HEAD','OPTIONS') and (path in ['/api/v1/orders','/api/v2/orders'] or 'execute' in path or 'activate' in path):
            return JSONResponse({'error':{'code':'VIRTUAL_EXECUTION_DISABLED'}},403)
        if path.startswith('/api/v2/paper-strategy-bridge') and method not in ('GET','HEAD','OPTIONS'):
            if path!='/api/v2/paper-strategy-bridge/preview' or method!='POST':return JSONResponse({'error':{'code':'PREVIEW_ONLY'}},403)
            origin=request.headers.get('origin')
            if request.client.host not in ['127.0.0.1','::1','testclient'] or (origin and origin not in ['http://127.0.0.1:8000','http://localhost:8000']):return JSONResponse({'error':{'code':'LOCAL_ORIGIN_REQUIRED'}},403)
            raw=b''
            async for chunk in request.stream():
                raw+=chunk
                if len(raw)>2048:return JSONResponse({'error':{'code':'REQUEST_TOO_LARGE'}},413)
            request._body=raw
        return await call_next(request)
    @app.get('/bridge-assets/paper-strategy-bridge.js',include_in_schema=False)
    def addon():return FileResponse(ROOT/'paper_trading/frontend/src/paper-strategy-bridge.js',media_type='text/javascript')
    def page():
        html=(ROOT/'outputs/rama_live_markowitz_qualification/v1/web/live-markowitz.html').read_text()
        return HTMLResponse(html.replace('</body>','<script type="module" src="/bridge-assets/paper-strategy-bridge.js"></script></body>'))
    for path in ['/','/live-strategies','/markets','/watchlist','/portfolio','/orders','/quant','/strategy','/settings','/stocks/{symbol}']:
        app.add_api_route(path,page,methods=['GET'],include_in_schema=False)
    added=[r for r in app.router.routes if id(r) not in before]
    app.router.routes[:]=added+[r for r in app.router.routes if id(r) in before]
    return app
