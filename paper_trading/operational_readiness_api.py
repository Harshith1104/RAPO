"""Read-only actual verification evidence over the existing five-panel workspace."""
from fastapi.responses import FileResponse,HTMLResponse,JSONResponse
from .paper_strategy_bridge_api import create_app as existing
from .paper_strategy_bridge import bindings,ROOT
from research.rama_live_paper_operational_readiness.v1.probe import OUT
from research.rama_live_paper_strategy_bridge.v1.preserve import read,sha
VERIFY_SHA='e7a73c18ef3095d651e913a7ec10495268398cd449d7dffd5bb00cdc694d808c'
MANIFEST_SHA='dac42d55658dc4bbbe36fedb7ac806a78f595bd41270bcd646cdbdfd735911ec'
def create_app(*args,**kwargs):
    app=existing(*args,**kwargs);before={id(r) for r in app.router.routes}
    @app.get('/api/v2/paper-operational-readiness')
    def status():
        try:
            bindings()
            if sha(OUT/'actual_provider_verification.json')!=VERIFY_SHA:raise ValueError('verification drift')
            if sha(OUT/'operational_evidence_manifest.json')!=MANIFEST_SHA:raise ValueError('manifest drift')
            for name,h in read(OUT/'operational_evidence_manifest.json')['sha256'].items():
                p=(ROOT/name).resolve()
                if not p.is_relative_to(ROOT) or sha(p)!=h:raise ValueError('operational evidence drift')
            return dict(verification=read(OUT/'actual_provider_verification.json'),
                account_audit=read(OUT/'actual_account_snapshot.json'),
                preview_verdict=read(OUT/'actual_preview_verdicts.json'),session=read(OUT/'session_audit.json'),
                snapshot_only=True,live_connection=False,execution_enabled=False,
                refresh_note='Reading saved evidence does not acquire quotes or make the verification current')
        except (OSError,ValueError,KeyError):return JSONResponse({'error':{'code':'OPERATIONAL_EVIDENCE_INVALID'}},503)
    @app.middleware('http')
    async def readonly(request,call_next):
        if request.url.path.startswith('/api/v2/paper-operational-readiness') and request.method not in ['GET','HEAD','OPTIONS']:
            return JSONResponse({'error':{'code':'READ_ONLY_VERIFICATION'}},403)
        return await call_next(request)
    @app.get('/operational-assets/operational-readiness.js',include_in_schema=False)
    def addon():return FileResponse(ROOT/'paper_trading/frontend/src/operational-readiness.js',media_type='text/javascript')
    def page():
        html=(ROOT/'outputs/rama_live_markowitz_qualification/v1/web/live-markowitz.html').read_text()
        return HTMLResponse(html.replace('</body>','<script type="module" src="/operational-assets/operational-readiness.js"></script></body>'))
    for p in ['/','/live-strategies','/markets','/watchlist','/portfolio','/orders','/quant','/strategy','/settings','/stocks/{symbol}']:
        app.add_api_route(p,page,methods=['GET'],include_in_schema=False)
    added=[r for r in app.router.routes if id(r) not in before];app.router.routes[:]=added+[r for r in app.router.routes if id(r) in before]
    return app
