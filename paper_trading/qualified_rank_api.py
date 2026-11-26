"""Optional actual-app composition for explicit read-only Rank admission.

The sealed v1 page remains unchanged. No source request or model inference is
performed by GET; the sole new POST conditionally attempts a shadow ranking.
"""
from collections import OrderedDict
from threading import RLock
from fastapi import Request
from fastapi.responses import JSONResponse
from .live_strategy_api import create_app as existing_app
from .live_strategies import EvaluateRequest,catalog
from .qualified_rank_history import QualifiedRankHistory

def create_app(*args,**kwargs):
    app=existing_app(*args,**kwargs);cache=OrderedDict();lock=RLock()
    def admission(attempt=False):
        # This also refuses drift in the protected genuine-ledger/control pins.
        catalog()
        from research.rama_live_signal_qualification.v1.audit import build_context
        ctx,histories,store=build_context()
        adapter=QualifiedRankHistory(store)
        return adapter.attempt(ctx,histories) if attempt else adapter.admit(ctx,histories)
    def failed():return JSONResponse({'status':'BLOCKED','scores':None,'reason':'QUALIFICATION_EVIDENCE_OR_CURRENT_WINDOW_INVALID','orders_executed':0},503)
    @app.get('/api/v2/qualified-rank')
    def status():
        try:return admission()
        except (ValueError,OSError,KeyError):return failed()
    @app.post('/api/v2/qualified-rank/evaluate')
    def evaluate(body:EvaluateRequest):
        with lock:
            if body.request_id in cache:return cache[body.request_id]
            try:result=admission(attempt=True)
            except (ValueError,OSError,KeyError):return failed()
            result=result|dict(request_id=body.request_id,mode='SHADOW_ONLY',execution_enabled=False)
            cache[body.request_id]=result
            while len(cache)>50:cache.popitem(last=False)
            return result
    @app.middleware('http')
    async def boundary(request:Request,call_next):
        if request.url.path.startswith('/api/v2/qualified-rank') and request.method not in ('GET','HEAD','OPTIONS'):
            if request.url.path!='/api/v2/qualified-rank/evaluate' or request.method!='POST':
                return JSONResponse({'error':{'code':'SHADOW_ONLY'}},403)
            data=b''
            async for chunk in request.stream():
                data+=chunk
                if len(data)>2048:return JSONResponse({'error':{'code':'REQUEST_TOO_LARGE'}},413)
            request._body=data
        return await call_next(request)
    # The existing composition serves its SPA through a final GET catch-all.
    # Register the additive API reads before that fallback without editing it.
    routes=app.router.routes
    additions=[r for r in routes if getattr(r,'path','').startswith('/api/v2/qualified-rank')]
    routes[:]=additions+[r for r in routes if r not in additions]
    return app
