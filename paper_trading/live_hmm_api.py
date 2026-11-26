"""Add current HMM qualification to the actual app, without rebuilding its UI."""
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
from fastapi.responses import HTMLResponse,FileResponse,JSONResponse
from .live_markowitz_api import create_app as existing_app
from .live_strategies import catalog

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/rama_live_hmm_qualification/v1'
PAYLOAD_SHA256='5630fd7bd14ecb73349c2b78fefa127f37dd24805c21727f5b046ec75eb5a9a1'
MANIFEST_SHA256='bfa24341f89a8caaa6f91c411203676c9e91be02228d87c0b211aabb0531072f'


def read_qualification():
    catalog()
    raw=(OUT/'qualification_payload.json').read_bytes();manifest=(OUT/'input_manifest.json').read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PAYLOAD_SHA256 or hashlib.sha256(manifest).hexdigest()!=MANIFEST_SHA256:
        raise ValueError('HMM_EVIDENCE_CHANGED')
    for name,h in json.loads(manifest)['sha256'].items():
        p=(ROOT/name).resolve()
        if not p.is_relative_to(ROOT)or hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError('INPUT_CHANGED')
    for seal in ['outputs/rama_live_s2_final_qualification/v1/completion_receipt.json',
                 'outputs/b4_8/provenance_closure_v3/completion_receipt.json']:
        for name,h in json.loads((ROOT/seal).read_text())['sha256'].items():
            p=(ROOT/name).resolve()
            if not p.is_relative_to(ROOT)or hashlib.sha256(p.read_bytes()).hexdigest()!=h:raise ValueError('SOURCE_SEAL_CHANGED')
    result=json.loads(raw)
    if result['s3']['weights']is not None or result['hmm']['filtered_probabilities']is not None:
        raise ValueError('UNEXPECTED_CURRENT_S3')
    return result


def create_app(*args,**kwargs):
    app=existing_app(*args,**kwargs);before={id(r)for r in app.router.routes}
    @app.get('/api/v2/live-hmm')
    def qualification():
        try:result=read_qualification()
        except(ValueError,OSError,KeyError):
            return JSONResponse({'error':{'code':'HMM_QUALIFICATION_EVIDENCE_INVALID','message':'Evidence unavailable or changed; no probabilities or S3target emitted.'}},503)
        result['served_at']=datetime.now(timezone.utc).isoformat()
        result['hmm']['last_supported_feature_input_cutoff']='2026-10-23'
        result['dated_snapshot_only']=datetime.now(timezone.utc)>=datetime.fromisoformat(result['signal_session']+'T09:15:00+05:30')
        return result
    @app.middleware('http')
    async def no_execution(request,call_next):
        if request.url.path.startswith('/api/v2/live-hmm')and request.method not in('GET','HEAD','OPTIONS'):
            return JSONResponse({'error':{'code':'SHADOW_ONLY','message':'Read-only sealed evidence; no evaluation or execution endpoint.'}},403)
        return await call_next(request)
    @app.get('/hmm-assets/current-hmm.js',include_in_schema=False)
    def addon():return FileResponse(ROOT/'paper_trading/frontend/src/current-hmm.js',media_type='text/javascript')
    def workspace():
        p=ROOT/'outputs/rama_live_markowitz_qualification/v1/web/live-markowitz.html'
        html=p.read_text().replace('</body>','<script type="module" src="/hmm-assets/current-hmm.js"></script></body>')
        return HTMLResponse(html)
    for path in ['/','/live-strategies','/markets','/watchlist','/portfolio','/orders','/quant','/strategy','/settings','/stocks/{symbol}']:
        app.add_api_route(path,workspace,methods=['GET'],include_in_schema=False)
    added=[r for r in app.router.routes if id(r)not in before]
    app.router.routes[:]=added+[r for r in app.router.routes if id(r)in before]
    return app
