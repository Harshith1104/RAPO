"""Versioned local-only API. Do not bind to public interfaces."""
from pathlib import Path
from fastapi import FastAPI,Request,Query
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from .engine import Engine,DomainError
from .research_adapter import ResearchAdapter,ROOT
from .schemas import CreateAccount,SubmitOrder,ResetAccount,AccountView,OrderView,Quote,ResearchPayload

ORIGINS=['http://127.0.0.1:5173','http://localhost:5173','http://127.0.0.1:5174','http://localhost:5174','http://127.0.0.1:8000','http://localhost:8000']

def create_app(db_path=None,adapter=None,clock=None,provider_settings=None):
    app=FastAPI(title='BTP Quant Terminal — synthetic paper account',version='0.1.0')
    research=adapter or ResearchAdapter()
    engine=Engine(db_path or ROOT/'paper_trading/runtime/b0.sqlite3',research.instruments,**({'clock':clock} if clock else {}))
    app.state.engine=engine;app.state.research=research
    app.add_middleware(CORSMiddleware,allow_origins=ORIGINS,allow_methods=['GET','POST'],allow_headers=['Content-Type','X-B0-Local'])
    app.add_middleware(TrustedHostMiddleware,allowed_hosts=['localhost','127.0.0.1','testserver'])

    @app.middleware('http')
    async def local_boundary(request:Request,call_next):
        if request.client and request.client.host not in ('127.0.0.1','::1','localhost','testclient'):
            return JSONResponse({'error':{'code':'LOCAL_ONLY','message':'Local workstation use only'}},403)
        if request.method not in ('GET','HEAD','OPTIONS'):
            if request.headers.get('X-B0-Local')!='1' or (request.headers.get('origin') and request.headers['origin'] not in ORIGINS):
                return JSONResponse({'error':{'code':'LOCAL_WRITE_GUARD','message':'Explicit local application request required'}},403)
        response=await call_next(request)
        response.headers['Cache-Control']='no-store';response.headers['X-Content-Type-Options']='nosniff'
        return response

    @app.exception_handler(DomainError)
    async def domain_error(_,exc):return JSONResponse({'error':{'code':exc.code,'message':exc.message}},exc.status)

    @app.exception_handler(RequestValidationError)
    async def invalid(_,exc):
        return JSONResponse({'error':{'code':'INVALID_REQUEST','message':'Invalid request payload','fields':[{'location':list(x['loc']),'message':x['msg']} for x in exc.errors()]}},422)

    @app.get('/api/v1/health')
    def health():return dict(status='ok',mode='DEMO_SYNTHETIC',currency='INR',local_only=True,broker=False,automatic_orders=False,cpp_boundary='isolated CLI check; not B0 fill engine')

    @app.get('/api/v1/instruments')
    def instruments():return list(research.instruments.values())

    @app.get('/api/v1/sources',response_model=ResearchPayload)
    def sources():return research.provenance()

    @app.get('/api/v1/history/{symbol}',response_model=ResearchPayload)
    def history(symbol:str,limit:int=Query(252,ge=2,le=1733)):return research.history(symbol,limit)

    @app.get('/api/v1/research/forecasts',response_model=ResearchPayload)
    def forecasts(symbol:str|None=None):return research.forecasts(symbol)

    @app.get('/api/v1/research/covariance',response_model=ResearchPayload)
    def covariance():return research.covariance()

    @app.get('/api/v1/research/regimes',response_model=ResearchPayload)
    def regimes():return research.regimes()

    @app.get('/api/v1/research/provenance',response_model=ResearchPayload)
    def provenance():return research.provenance()

    @app.get('/api/v1/allocations/preview',response_model=ResearchPayload)
    def preview(method:str='minimum_variance'):
        data=research.allocation(method)
        data['data']['current_virtual_account']=engine.account()
        return data

    @app.post('/api/v1/quotes/{symbol}',response_model=Quote)
    def quote(symbol:str):return engine.issue_quote(symbol)

    @app.get('/api/v1/account',response_model=AccountView)
    def account():return engine.account()

    @app.post('/api/v1/account',response_model=AccountView,status_code=201)
    def create(request:CreateAccount):return engine.create(request)

    @app.post('/api/v1/account/reset',response_model=AccountView)
    def reset(request:ResetAccount):return engine.reset(request)

    @app.get('/api/v1/positions')
    def positions():return engine.account().get('positions',[])

    @app.post('/api/v1/orders',response_model=OrderView)
    def submit(request:SubmitOrder):return engine.submit(request)

    @app.get('/api/v1/orders',response_model=list[OrderView])
    def orders():return engine.activity()['orders']

    @app.get('/api/v1/ledger')
    def ledger():return engine.activity()

    from .b2_api import register
    from .b3_config import load_settings,Settings
    # Explicit DB/clock callers are isolated tests/diagnostics. They must opt
    # in to credentials; a normal factory startup securely reads root .env.
    settings=provider_settings if provider_settings is not None else (load_settings() if db_path is None and clock is None else Settings())
    register(app,engine,research,ORIGINS,settings)
    return app
