"""Compose the actual QuantLab account/provider API with a shadow-only surface."""
from pathlib import Path
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from .live_strategies import ShadowEvaluator, EvaluateRequest, ShadowDecision, OUT

def create_app(db_path=None, adapter=None, clock=None, provider_settings=None):
    from .qualification_api import create_app as quantlab_app
    app = quantlab_app(db_path=db_path, adapter=adapter, clock=clock, provider_settings=provider_settings)
    shadow = ShadowEvaluator(app.state.provider, app.state.authorized_engine,
                             app.state.research.instruments, app.state.engine.clock)
    app.state.shadow = shadow

    def invalid_evidence():
        # Keep exception handling local; preserve the existing app's behavior.
        return JSONResponse({'error': {'code': 'SHADOW_EVIDENCE_INVALID',
                            'message': 'Pinned evidence validation failed; no target or order emitted.'}}, 503)

    @app.get('/api/v2/live-strategies')
    def monitor():
        try: return shadow.monitor()
        except (ValueError, OSError): return invalid_evidence()

    @app.post('/api/v2/live-strategies/evaluate', response_model=ShadowDecision)
    def evaluate(request: EvaluateRequest):
        try: return shadow.evaluate(request)
        except (ValueError, OSError): return invalid_evidence()

    @app.middleware('http')
    async def no_strategy_execution(request, call_next):
        path = request.url.path
        if path.startswith('/api/v2/live-strategies'):
            if (request.method not in ('GET', 'HEAD', 'OPTIONS') and
                (path != '/api/v2/live-strategies/evaluate' or request.method != 'POST')):
                return JSONResponse({'error': {'code': 'SHADOW_ONLY', 'message': 'Strategy execution is disabled.'}}, 403)
            if request.method == 'POST':
                # Consume bounded request bytes as well: chunked requests cannot
                # evade the guard by omitting Content-Length.
                body = b''
                async for chunk in request.stream():
                    body += chunk
                    if len(body) > 2048:
                        return JSONResponse({'error': {'code': 'SHADOW_REQUEST_TOO_LARGE'}}, 413)
                request._body = body
        return await call_next(request)

    web = OUT / 'web'
    if web.is_dir():
        app.mount('/live-assets', StaticFiles(directory=web), name='live-strategy-assets')

        @app.get('/{page:path}', include_in_schema=False)
        def workspace(page: str):
            if page.startswith('api/') or '.' in page:
                return JSONResponse({'error': {'code': 'NOT_FOUND'}}, 404)
            return FileResponse(web / 'live-strategies.html')
    return app
