"""Synthetic software fixtures ONLY. No fixture is provider/model evidence."""
import copy,json,threading
from datetime import datetime,timedelta,timezone
from types import SimpleNamespace
import numpy as np
import pandas as pd
import pytest
from paper_trading.live_strategies import (ROOT,OUT,catalog,Observation,EvaluateRequest,ShadowEvaluator,
    validate_history,rank_inference,filtered_regime,constrained_target,preview_orders)
NOW=datetime(2026,10,30,7,tzinfo=timezone.utc)
class FixtureProvider:
    def __init__(self):
        self.lock=threading.RLock();self.latest={};self.mapping={};self.state='CONNECTED';self.auth=True;self.market='MARKET_OPEN'
    def public_status(self):return dict(status=self.state,configured=True,authentication_verified=self.auth,
        live_connection_verified=self.state=='CONNECTED',market_state=self.market,observations=len(self.latest),connection_generation='SYNTHETIC_FIXTURE')
    def mapping_expired(self,symbol):return False
    def eligible(self,q):return self.state=='CONNECTED' and self.auth and self.market=='MARKET_OPEN'
def fixture_engine():
    p=FixtureProvider();p.mapping={'NSE_EQ|INE000A01018':dict(symbol='FIXTURE',isin='INE000A01018')}
    p.latest={'FIXTURE':dict(id='SYNTHETIC_FIXTURE',symbol='FIXTURE',isin='INE000A01018',instrument_key='NSE_EQ|INE000A01018',
        provider='Upstox',source_type='LIVE_OR_DELAYED_AUTHORIZED',quality='AUTHORIZED_PRIVATE_LTPC',series='EQ',price_paise=10000,
        market_timestamp=NOW.isoformat(),provider_timestamp=NOW.isoformat(),receive_timestamp=NOW.isoformat())}
    account=SimpleNamespace(account=lambda:dict(initialized=True,epoch=1,revision=0,cash_paise=1000000,available_paise=1000000,reserved_paise=0,positions=[]))
    return ShadowEvaluator(p,account,{'FIXTURE':{}},lambda:NOW)
def synthetic_history(n=150,stocks=15):
    rng=np.random.default_rng(812);dates=pd.bdate_range(end='2026-10-29',periods=n)
    r=pd.DataFrame(rng.normal(.0001,.01,(n,stocks)),index=dates,columns=[f'FIXTURE{i}' for i in range(stocks)])
    return r,[(d.tz_localize('UTC')+pd.Timedelta(hours=15)).isoformat() for d in dates]
def test_catalog_hashes_and_exact_lookbacks():
    c=catalog();assert len(c['artifacts'])==7
    assert c['strategies']['RAMA_RANK']['history']['minimum_return_observations']==126
    assert c['strategies']['RAMA_RANK_MARKOWITZ']['history']['risk']['minimum_per_stock_observations']==600
    assert c['strategies']['HMM_MARKOWITZ']['history']['hmm']['minimum_original_training_rows']==500
def test_missing_history_stays_blocked_with_fresh_accepted_quote():
    s=fixture_engine();d=s.evaluate(EvaluateRequest(request_id='fixture_001'))
    assert d.actual_provider_observations_read==1 and len(d.strategies)==4
    assert all(x.status=='BLOCKED_MISSING_FEATURE_HISTORY' for x in d.strategies)
    assert all(x.forecast is x.hmm_probabilities is x.covariance is x.target_weights is None and not x.proposed_orders for x in d.strategies)
    assert not d.genuine_evidence and d.virtual_orders_executed==0
@pytest.mark.parametrize('patch,reason',[
    ({'source_type':'DEMO_SYNTHETIC'},'QUOTE_SOURCE_PROVENANCE'),
    ({'isin':'INE999A01018'},'QUOTE_IDENTITY_MISMATCH'),
    ({'instrument_key':'NSE_EQ|WRONG'},'QUOTE_IDENTITY_MISMATCH'),
    ({'market_timestamp':(NOW-timedelta(seconds=31)).isoformat()},'STALE_OR_FUTURE_QUOTE'),
    ({'provider_timestamp':(NOW+timedelta(seconds=1)).isoformat()},'STALE_OR_FUTURE_QUOTE'),
    ({'receive_timestamp':'invalid'},'QUOTE_TIMESTAMPS_INVALID'),
    ({'quality':'SYNTHETIC_TEST_ONLY'},'QUOTE_SOURCE_PROVENANCE')])
def test_bad_quote_is_never_source_ready(patch,reason):
    s=fixture_engine();s.provider.latest['FIXTURE'].update(patch)
    assert reason in s.snapshot()[2][0].reasons
@pytest.mark.parametrize('state,auth,market,expected',[
    ('DISCONNECTED',True,'MARKET_OPEN','BLOCKED_SOURCE_PROVENANCE'),
    ('CONNECTED',False,'MARKET_OPEN','BLOCKED_SOURCE_PROVENANCE'),
    ('CONNECTED',True,'MARKET_CLOSED','MARKET_CLOSED')])
def test_connection_and_session_states(state,auth,market,expected):
    s=fixture_engine();s.provider.state=state;s.provider.auth=auth;s.provider.market=market
    assert s.evaluate(EvaluateRequest(request_id='fixture_002')).strategies[0].status==expected
def test_incomplete_universe_explicit_per_stock_and_no_fallback():
    s=fixture_engine();s.universe['MISSING']={};d=s.evaluate(EvaluateRequest(request_id='fixture_003'))
    missing=next(x for x in d.observations if x.symbol=='MISSING')
    assert not missing.eligible and missing.quote_id is None and 'MISSING_AUTHORIZED_QUOTE' in missing.reasons
def test_idempotency_determinism_retention_and_no_monitor_evaluation():
    s=fixture_engine();a=s.evaluate(EvaluateRequest(request_id='fixture_004'))
    assert a==s.evaluate(EvaluateRequest(request_id='fixture_004')) and s.evaluations==1
    assert a==fixture_engine().evaluate(EvaluateRequest(request_id='fixture_004'))
    s.monitor();assert s.evaluations==1
    for i in range(55):s.evaluate(EvaluateRequest(request_id=f'fixture_{i:04}'))
    assert len(s.history)==50
@pytest.mark.parametrize('case', ['short','few_stocks','future_availability','future_row','nan','unit_jump','duplicate','unordered','missing_availability'])
def test_history_refusals(case):
    r,a=synthetic_history()
    if case=='short':r=r.tail(125);a=a[-125:]
    if case=='few_stocks':r=r.iloc[:,:14]
    if case=='future_availability':a[-1]=(NOW+timedelta(seconds=1)).isoformat()
    if case=='future_row':r.index=list(r.index[:-1])+[pd.Timestamp('2026-10-30')]
    if case=='nan':r.iloc[0,0]=np.nan
    if case=='unit_jump':r.iloc[1,0]=.5
    if case=='duplicate':r.index=list(r.index[:-1])+[r.index[-2]]
    if case=='unordered':r=r.iloc[::-1]
    if case=='missing_availability':a=a[:-1]
    with pytest.raises(ValueError):validate_history(r,a,NOW)
def test_actual_frozen_ridge_arithmetic_on_synthetic_features_only():
    r,a=synthetic_history();artifact=json.loads((ROOT/'outputs/b4_3/v2/models/ridge_2023.json').read_text())
    value=rank_inference(r,a,NOW,artifact,set(r.columns));assert value==rank_inference(r,a,NOW,artifact,set(r.columns))
    from research.rama_rank.core import FEATURES,inputs
    frame=r.reindex(r.index.append(pd.DatetimeIndex(['2026-10-30'])))
    x,_=inputs(frame);matrix=np.array([[x[n].iloc[-1][s] for n in FEATURES] for s in r])
    expected=((matrix-artifact['scale_mean'])/artifact['scale'])@np.array(artifact['coef'])+artifact['intercept']
    np.testing.assert_allclose(list(value['scores'].values()),expected);assert value['feature_count']==15
    with pytest.raises(ValueError,match='UNIVERSE'):rank_inference(r,a,NOW,artifact,set(r.columns[:-1]))
def test_hmm_uses_forward_bayes_not_future_smoothing():
    from research.nse_alpha_repair.filtering import SessionClock
    model=SimpleNamespace(startprob_=np.array([.4,.6]),transmat_=np.array([[.9,.1],[.2,.8]]),
        means_=np.array([[-1.],[1.]]),covars_=np.array([[[1.]],[[1.]]]))
    x=pd.DataFrame({'x':[.1,-.3,.2]},index=pd.to_datetime(['2026-10-27','2026-10-28','2026-10-29']))
    clock=SessionClock(x.index,'SYNTHETIC_FIXTURE_ONLY')
    p=filtered_regime(model,None,x,clock,NOW,parameter_available_at='2026-10-01T00:00:00+00:00')
    y=x.copy();y.iloc[-1]=100;q=filtered_regime(model,None,y,clock,NOW,parameter_available_at='2026-10-01T00:00:00+00:00')
    pd.testing.assert_frame_equal(p.iloc[:-1],q.iloc[:-1]);np.testing.assert_allclose(p[['filtered_0','filtered_1']].sum(axis=1),1)
    with pytest.raises(ValueError):filtered_regime(model,None,x,clock,NOW,parameter_available_at=(NOW+timedelta(seconds=1)).isoformat())
def test_existing_markowitz_feasibility_and_no_infeasible_fallback():
    weights,diagnostics=constrained_target(np.zeros(15),np.eye(15)*.0001,np.full(15,.9/15))
    assert abs(weights.sum()-.9)<1e-7 and weights.min()>=0 and weights.max()<=.1000001
    assert diagnostics['turnover']<=.2000001
    with pytest.raises(ValueError):constrained_target(np.zeros(9),np.eye(9),np.zeros(9))
    with pytest.raises(ValueError):constrained_target(np.zeros(15),np.eye(15)*.0001,np.zeros(15))
def preview_fixture():
    symbols=[f'FIXTURE{i}' for i in range(15)]
    obs={s:Observation(symbol=s,isin='SYNTHETIC',instrument_key='SYNTHETIC|'+s,quote_id='FIXTURE',price_paise=10000,eligible=True) for s in symbols}
    portfolio=dict(initialized=True,cash_paise=2500000,holdings={s:50 for s in symbols},reserved_paise=0)
    weights=np.full(15,.05);weights[0]=.06;weights[1]=.04
    return symbols,obs,portfolio,weights
def test_preview_integer_orders_sell_first_fees_no_execution():
    s,o,p,w=preview_fixture();before=copy.deepcopy(p);orders=preview_orders(s,w,o,p)
    assert [x['side'] for x in orders]==['SELL','BUY']
    assert all(x['quantity']==10 and not x['executable'] and x['hypothetical'] for x in orders)
    assert orders==preview_orders(s,w,o,p) and p==before
@pytest.mark.parametrize('case',['cash','short','cap','nan','missing_quote','ineligible_quote','reserved','outside_holding','negative_fee','quantity_limit','turnover','threshold'])
def test_preview_refuses_unsafe_proposals(case):
    s,o,p,w=preview_fixture()
    if case=='cash':p['cash_paise']=-1
    if case=='short':p['holdings'][s[0]]=-1
    if case=='cap':w[0]=.2
    if case=='nan':w[0]=np.nan
    if case=='missing_quote':o.pop(s[0])
    if case=='ineligible_quote':o[s[0]]=o[s[0]].model_copy(update={'eligible':False})
    if case=='reserved':p['reserved_paise']=1
    if case=='outside_holding':p['holdings']['OUTSIDE']=1
    if case=='quantity_limit':p['cash_paise']=10**14
    if case=='turnover':p['holdings']={};p['cash_paise']=10000000;w=np.full(15,.06)
    if case=='threshold':o[s[0]]=o[s[0]].model_copy(update={'price_paise':1000});w[0]=.00535
    with pytest.raises(ValueError):preview_orders(s,w,o,p,fee_bps=-1 if case=='negative_fee' else 50)
def test_protected_files_credentials_and_prior_seal():
    from research.rama_live_paper_integration.v1.preservation import verify
    result=verify();assert result['status']=='PASS' and result['ledger']['events']==47
    assert result['ledger']['predictions']==result['ledger']['outcomes']==0 and result['recorder']=='OFF_PAUSED'
