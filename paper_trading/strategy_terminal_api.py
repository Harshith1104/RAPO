"""Native React terminal over the existing read-only strategy/account bridge."""
import csv,math
from datetime import datetime,timezone,timedelta
from fastapi.responses import FileResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from .operational_readiness_api import create_app as existing,OUT as VERIFIED,VERIFY_SHA,MANIFEST_SHA
from .paper_strategy_bridge import ROOT,bindings,strategy_window
from .strategy_completion import LEGACY_IDENTITY,quote_reasons
from .strategy_completion_api import install,projection
from research.rama_live_paper_strategy_bridge.v1.preserve import read,sha
WEB=ROOT/'outputs/rama_live_completion/v1/web'

def archive():
    from .rama_x_api import evidence
    hm=read(ROOT/'outputs/rama_live_hmm_qualification/v1/input_manifest.json')['sha256']
    path=ROOT/'outputs/b4_3/v2/hmm2_2023_filtered.csv'
    if sha(path)!=hm[str(path.relative_to(ROOT))]:raise ValueError('HMM_ARCHIVE_CHANGED')
    rows=list(csv.DictReader(path.open()))[-60:]
    history=[]
    for r in rows:
        p=[float(r['filtered_0']),float(r['filtered_1'])]
        if any(not math.isfinite(x) or not 0<=x<=1 for x in p) or abs(sum(p)-1)>1e-7:raise ValueError('HMM_ARCHIVE_INVALID')
        history.append(dict(date=r['session'],p0=p[0],p1=p[1]))
    x=evidence()
    return dict(hmm=history,rama={k:x[k] for k in ['label','comparisons','research_points','allocation_comparisons','forward_observations','forward_state','warnings','execution_blocker']})

def snapshot(app):
    b=bindings();at=app.state.engine.clock()
    if sha(VERIFIED/'actual_provider_verification.json')!=VERIFY_SHA or sha(VERIFIED/'operational_evidence_manifest.json')!=MANIFEST_SHA:raise ValueError('VERIFICATION_CHANGED')
    for name,h in read(VERIFIED/'operational_evidence_manifest.json')['sha256'].items():
        if sha(ROOT/name)!=h:raise ValueError('VERIFICATION_INPUT_CHANGED')
    with app.state.provider.lock:
        _,status,observations,_=app.state.shadow.snapshot();a=app.state.authorized_engine.account()
        obs={o.symbol:o for o in observations};positions=[];valid=bool(a.get('initialized'));total=0;expiries=[]
        historical=read(VERIFIED/'actual_account_snapshot.json')
        for p in a.get('positions',[]):
            q=obs.get(p['symbol']);eligible=bool(q and q.eligible and q.price_paise and q.provider=='Upstox' and q.source_type=='LIVE_OR_DELAYED_AUTHORIZED')
            eligible=bool(eligible and status.get('authentication_verified') and status.get('live_connection_verified') and status.get('market_state')=='MARKET_OPEN')
            if eligible:
                try:eligible=all(0<=(at-datetime.fromisoformat(x)).total_seconds()<=30 for x in [q.market_timestamp,q.provider_timestamp,q.receive_timestamp])
                except (ValueError,TypeError):eligible=False
            inside=p['symbol'] in b['strategies']['S2']['identities']
            if inside and q:
                identity=b['strategies']['S2']['identities'][p['symbol']]
                eligible=eligible and q.isin==identity['isin'] and q.instrument_key==identity['instrument_key']
            expected=b['strategies']['S2']['identities'].get(p['symbol'],LEGACY_IDENTITY.get(p['symbol']))
            rejection=quote_reasons(q,expected,status,at)
            eligible=eligible and not rejection
            mark=q.price_paise if eligible else None;value=mark*p['quantity'] if mark is not None else None
            if eligible:expiries.append(min(datetime.fromisoformat(x) for x in [q.market_timestamp,q.provider_timestamp,q.receive_timestamp])+timedelta(seconds=30))
            if value is None:valid=False
            else:total+=value
            identity=next((r for r in historical.get('holding_identity_checks',[]) if r['symbol']==p['symbol']),{})
            identity_confirmed=bool(q and expected and q.isin==expected['isin'] and q.instrument_key==expected['instrument_key'])
            positions.append(dict(symbol=p['symbol'],quantity=p['quantity'],cost_paise=p['cost_paise'],
                average_cost_paise=p['cost_paise']/p['quantity'] if p['quantity'] else None,
                isin=q.isin if identity_confirmed else identity.get('current_master_isin'),identity_scope='CURRENT_PROVIDER_MAPPING' if identity_confirmed else 'SAVED_MASTER_2026_10_31',
                mark_paise=mark,market_value_paise=value,unrealized_paise=value-p['cost_paise'] if value is not None else None,
                current_weight=None,outside_target=not inside,quote_eligible=eligible,quote_reasons=rejection))
        nav=a.get('cash_paise',0)+total if valid else None
        for p in positions:p['current_weight']=p['market_value_paise']/nav if nav and p['market_value_paise'] is not None else None
        account=dict(initialized=a.get('initialized',False),account_id='AUTHORIZED_LIVE',epoch=a.get('epoch'),revision=a.get('revision'),
            initial_paise=a.get('initial_paise'),reserved_paise=a.get('reserved_paise'),
            cash_paise=a.get('cash_paise'),available_paise=a.get('available_paise'),fee_bps=a.get('fee_bps'),positions=positions,
            equity_paise=total if valid else None,valuation_paise=nav,valuation_qualified=valid,holdings_count=len(positions),
            valuation_valid_until=min(expiries).isoformat() if valid and expiries else None)
    rank=read(ROOT/'outputs/rama_live_cutoff_extension/v1/current_ridge_result.json')
    data=dict(served_at=at.isoformat(),account=account,strategies=b['strategies'],comparison=b['comparison'],scores=rank['scores'],
        provider=status,observations=[o.model_dump() for o in observations],saved_verification=read(VERIFIED/'actual_provider_verification.json'),
        session_reasons={sid:strategy_window(b['strategies'][sid],at) for sid in ['S1','S2']},research=archive(),
        execution_enabled=False,recorder='OFF',ledger_events=47,candidate9='INACTIVE',mode='PREVIEW_ONLY')
    data['completion']=projection(app,data)
    return data

def create_app(*args,**kwargs):
    app=existing(*args,**kwargs);before={id(r) for r in app.router.routes}
    install(app)
    @app.get('/api/v2/strategy-terminal')
    def data():
        try:return snapshot(app)
        except (ValueError,OSError,KeyError):return JSONResponse({'error':{'code':'STRATEGY_EVIDENCE_INVALID','message':'Source evidence unavailable or changed. No target or valuation emitted.'}},503)
    @app.middleware('http')
    async def readonly(request,call_next):
        if request.url.path.startswith('/api/v2/strategy-terminal') and request.method not in ['GET','HEAD','OPTIONS']:
            return JSONResponse({'error':{'code':'PREVIEW_ONLY'}},403)
        return await call_next(request)
    app.mount('/terminal-assets',StaticFiles(directory=WEB,check_dir=False),name='native-strategy-terminal')
    def page():return FileResponse(WEB/'index.html')
    for p in ['/','/live-strategies','/markets','/watchlist','/portfolio','/orders','/quant','/strategy','/settings','/stocks/{symbol}']:
        app.add_api_route(p,page,methods=['GET'],include_in_schema=False)
    added=[r for r in app.router.routes if id(r) not in before];app.router.routes[:]=added+[r for r in app.router.routes if id(r) in before]
    return app
