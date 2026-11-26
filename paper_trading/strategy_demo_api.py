"""Opt-in QuantLab research factory:GET only,no engine,credentials or providers."""
import hashlib,json
from pathlib import Path
from fastapi import FastAPI,HTTPException,Query,Request
from fastapi.responses import FileResponse,JSONResponse,RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/btp_strategy_demo/v1'

class EvidenceReader:
 def __init__(self,directory=OUT,root=ROOT):self.directory=Path(directory);self.root=Path(root)
 def read(self):
  manifest=json.loads((self.directory/'strategy_manifest.json').read_bytes())
  if manifest.get('file')!='strategy_bundle.json' or manifest.get('schema')!='BTP_STRATEGY_DEMO_MANIFEST_V1':raise ValueError('INVALID_DEMO_MANIFEST')
  body=(self.directory/'strategy_bundle.json').read_bytes()
  if hashlib.sha256(body).hexdigest()!=manifest['sha256']:raise ValueError('DEMO_PAYLOAD_CHANGED')
  for name,expected in manifest['inputs_sha256'].items():
   p=self.root/name
   if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise ValueError('BOUND_RESEARCH_INPUT_CHANGED')
  data=json.loads(body)
  if data['boundaries']['genuine_predictions']!=0 or data['boundaries']['recorder']!='OFF':raise ValueError('UNSUPPORTED_DEMO_CAPABILITY')
  return data,manifest

def create_app(directory=OUT):
 directory=Path(directory);reader=EvidenceReader(directory)
 app=FastAPI(title='QuantLab · Offline Research / Strategies',version='1',docs_url=None,redoc_url=None)
 app.add_middleware(TrustedHostMiddleware,allowed_hosts=['127.0.0.1','localhost','testserver'])
 @app.middleware('http')
 async def readonly(request:Request,call_next):
  if request.method not in ['GET','HEAD','OPTIONS']:return JSONResponse(dict(error='READ_ONLY_RESEARCH_API'),405,headers={'Allow':'GET, HEAD, OPTIONS'})
  if request.client and request.client.host not in ['127.0.0.1','::1','testclient','localhost']:return JSONResponse(dict(error='LOCAL_ONLY'),403)
  response=await call_next(request);response.headers['Cache-Control']='no-store';response.headers['X-Content-Type-Options']='nosniff';return response
 @app.get('/api/v1/research/strategies')
 def strategies(date:str|None=Query(None,pattern=r'^\d{4}-\d{2}-\d{2}$'),strict:bool=False):
  try:data,manifest=reader.read()
  except (OSError,ValueError,KeyError,TypeError):raise HTTPException(503,dict(status='NOT_ESTIMABLE',reason='Research evidence unavailable or hash verification failed;no replacement data shown'))
  date=date or data['default_date']
  if date not in data['snapshots']:raise HTTPException(422,'Unsupported archived decision date;no current-date fallback')
  snapshot=data['snapshots'][date]
  if strict:snapshot=dict(date=date,status='NOT_ESTIMABLE',strategies=[],reason='Historical PIT availability,identity,unit and complete universe gates remain unqualified')
  return dict(schema=data['schema'],dates=data['dates'],snapshot=snapshot,evidence=data['evidence'],boundaries=data['boundaries'],
   limitations=data['limitations'],source_label=data['source_label'],payload_sha256=manifest['sha256'],source_hashes=manifest['inputs_sha256'])
 @app.get('/api/v1/health')
 def health():return dict(status='ok',mode='READ_ONLY_OFFLINE_RESEARCH',broker=False,recorder='OFF',credentials_loaded=False,scheduler=False)
 @app.get('/api/v1/research/strategies/report/{name}')
 def report(name:str):
  if name not in ['FACULTY_DEMO_GUIDE.md','SCIENTIFIC_LIMITATIONS.md','STRATEGY_COMPARISON.md','EXISTING_COMPONENT_AUDIT.md','VALIDATION_RESULTS.md','FINAL_STATUS.md']:raise HTTPException(404)
  p=directory/name
  if not p.is_file():raise HTTPException(404)
  return FileResponse(p,media_type='text/plain; charset=utf-8')
 @app.get('/')
 def index():return RedirectResponse('/research/strategies')
 @app.get('/research/strategies')
 def frontend():
  p=directory/'web/strategies.html'
  if not p.is_file():raise HTTPException(503,'Research frontend not built;see faculty guide')
  return FileResponse(p)
 if (directory/'web/assets').is_dir():app.mount('/assets',StaticFiles(directory=directory/'web/assets'),name='research-assets')
 return app
