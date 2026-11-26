"""Native projection uses only the authorized account and fail-closed quote port."""
import shutil
from datetime import datetime,timezone,timedelta
from copy import deepcopy
import pytest
from fastapi.testclient import TestClient
from paper_trading.b3_config import ROOT,Settings
from paper_trading.strategy_terminal_api import create_app,snapshot
from paper_trading.live_strategies import Observation

@pytest.fixture
def app(tmp_path,monkeypatch):
    shutil.copy2(ROOT/'paper_trading/runtime/b0-authorized.sqlite3',tmp_path/'paper-authorized.sqlite3')
    def fail(*a,**k):raise AssertionError('credential, order or provider loop called')
    monkeypatch.setattr('paper_trading.b3_config.load_settings',fail)
    app=create_app(db_path=tmp_path/'paper.sqlite3',provider_settings=Settings())
    app.state.authorized_engine.submit=fail;app.state.provider.run=fail
    return app
def test_native_snapshot_exact_account_and_targets(app):
    with TestClient(app) as c:
        before=c.get('/api/v2/activity?mode=AUTHORIZED_LIVE').json()
        d=c.get('/api/v2/strategy-terminal').json()
        assert d['account']['available_paise']==61388927
        assert d['account']['positions'][0]['symbol']=='APOLLOHOSP'
        assert d['account']['positions'][0]['quantity']==50 and d['account']['positions'][0]['outside_target']
        assert d['account']['valuation_paise'] is None
        assert sum(d['strategies']['S1']['weights'].values())==pytest.approx(.9)
        assert sum(d['strategies']['S2']['weights'].values())==pytest.approx(.9)
        assert len([x for x in d['strategies']['S1']['weights'].values() if x>0])==10
        assert c.get('/api/v2/activity?mode=AUTHORIZED_LIVE').json()==before
        assert d['research']['hmm'][-1]['date'].startswith('2023')
        assert d['research']['rama']['research_points'][-1]['decision'].startswith('2023')
        assert not d['execution_enabled']

def test_stale_marks_do_not_value_actual_account(app,monkeypatch):
    at=app.state.engine.clock();q=Observation(symbol='APOLLOHOSP',isin='INE437A01024',provider='Upstox',
        instrument_key='NSE_EQ|INE437A01024',price_paise=700000,eligible=False,reasons=['STALE_OR_FUTURE_QUOTE'],
        market_timestamp=(at-timedelta(seconds=31)).isoformat())
    original=app.state.shadow.snapshot
    def port():
        n,p,_,a=original();return n,p,[q],a
    monkeypatch.setattr(app.state.shadow,'snapshot',port)
    d=snapshot(app)
    assert d['account']['valuation_paise'] is None and d['account']['positions'][0]['mark_paise'] is None

def test_synthetic_source_cannot_value_account_even_if_port_claims_eligible(app,monkeypatch):
    at=app.state.engine.clock();q=Observation(symbol='APOLLOHOSP',isin='INE437A01024',price_paise=100000,
        eligible=True,provider='Synthetic',source_type='DEMO_SYNTHETIC')
    original=app.state.shadow.snapshot
    def port():
        n,p,_,a=original();return n,p,[q],a
    monkeypatch.setattr(app.state.shadow,'snapshot',port)
    assert snapshot(app)['account']['equity_paise'] is None

def test_eligible_fixture_valuation_uses_exact_paise_and_expires(app,monkeypatch):
    at=app.state.engine.clock();q=Observation(symbol='APOLLOHOSP',isin='INE437A01024',price_paise=800000,
        eligible=True,provider='Upstox',source_type='LIVE_OR_DELAYED_AUTHORIZED',
        market_timestamp=at.isoformat(),provider_timestamp=at.isoformat(),receive_timestamp=at.isoformat())
    original=app.state.shadow.snapshot
    def port():
        n,p,_,a=original();p.update(authentication_verified=True,live_connection_verified=True,market_state='MARKET_OPEN');return n,p,[q],a
    monkeypatch.setattr(app.state.shadow,'snapshot',port)
    d=snapshot(app);a=d['account']
    assert a['equity_paise']==40000000 and a['valuation_paise']==101388927
    assert datetime.fromisoformat(a['valuation_valid_until'])==at+timedelta(seconds=30)
    assert a['positions'][0]['unrealized_paise']==1427500

@pytest.mark.parametrize('age',[31,-1])
def test_port_cannot_override_quote_age_admission(app,monkeypatch,age):
    at=app.state.engine.clock();q=Observation(symbol='APOLLOHOSP',isin='INE437A01024',price_paise=800000,
        eligible=True,provider='Upstox',source_type='LIVE_OR_DELAYED_AUTHORIZED',
        market_timestamp=(at-timedelta(seconds=age)).isoformat(),provider_timestamp=at.isoformat(),receive_timestamp=at.isoformat())
    original=app.state.shadow.snapshot
    def port():
        n,p,_,a=original();p.update(authentication_verified=True,live_connection_verified=True,market_state='MARKET_OPEN');return n,p,[q],a
    monkeypatch.setattr(app.state.shadow,'snapshot',port)
    assert snapshot(app)['account']['valuation_paise'] is None

@pytest.mark.parametrize('path',['/api/v1/orders','/api/v2/orders?mode=AUTHORIZED_LIVE','/api/v2/strategy-terminal','/api/v2/paper-strategy-bridge/execute'])
def test_no_execution_or_write(app,path):
    with TestClient(app) as c:assert c.post(path,json={},headers={'X-B0-Local':'1'}).status_code==403

def test_binding_drift_fails_closed(app,monkeypatch):
    import paper_trading.paper_strategy_bridge as b
    monkeypatch.setattr(b,'BINDING_SHA','bad')
    with TestClient(app) as c:assert c.get('/api/v2/strategy-terminal').status_code==503
