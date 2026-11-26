"""Production release boundary and dated evidence checks using disposable fixtures."""
from datetime import datetime,timedelta,timezone
from pathlib import Path

from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
import pytest

from paper_trading.strategy_completion_api import read
from paper_trading.strategy_terminal_api import snapshot
from paper_trading.live_strategies import Observation
from research.safety_control_capture.adapter import SafetyRecorder

ROOT=Path(__file__).resolve().parents[4]
CONTROL=ROOT/"outputs/rama_rank_control_capture_repair/v1/candidate_recorder_OFF.json"

@pytest.mark.parametrize("operation", ["record","outcome"])
def test_candidate9_real_controls_deny_append_before_ledger_io(monkeypatch,operation):
    def forbidden(*_args,**_kwargs):
        pytest.fail("Unauthorized recorder touched the ledger port")
    recorder=SafetyRecorder(CONTROL)
    monkeypatch.setattr(recorder,"_reader",forbidden)
    monkeypatch.setattr(recorder,"_own",forbidden)
    args=(None,None,"2026-11-26") if operation=="record" else ("0"*64,None,None)
    with pytest.raises(PermissionError,match="RECORDER_OFF_OR_PAUSED"):
        getattr(recorder,operation)(*args)

@pytest.fixture
def demo(monkeypatch):
    import demo_app
    def forbidden(*_args,**_kwargs):
        pytest.fail("The evaluation reached provider authentication or acquisition")
    monkeypatch.setattr("paper_trading.strategy_completion_api.load_settings",forbidden)
    return demo_app.create_app()

def test_market_master_valid_at_captured_instant_and_expired_today(demo,monkeypatch):
    captured=datetime.fromisoformat(read("hmm_source_capability_sample.json")["master_source"]["received_at"])
    assert datetime.now(timezone.utc)>captured+timedelta(days=1)
    monkeypatch.setattr(demo.state.engine,"clock",lambda:captured)
    assert snapshot(demo)["completion"]["current_master"]["valid"]
    monkeypatch.setattr(demo.state.engine,"clock",lambda:datetime.now(timezone.utc))
    state=snapshot(demo)
    assert not state["completion"]["current_master"]["valid"]
    assert state["account"]["valuation_paise"] is None

@pytest.mark.parametrize("missing", ["quote_id","instrument_key"])
def test_otherwise_eligible_quote_without_complete_identity_withholds_nav(demo,monkeypatch,missing):
    at=demo.state.engine.clock()
    data=dict(symbol="APOLLOHOSP",isin="INE437A01024",instrument_key="NSE_EQ|INE437A01024",
              quote_id="DRISHTIQ_FIXTURE_ONLY",price_paise=800000,eligible=True,provider="Upstox",
              source_type="LIVE_OR_DELAYED_AUTHORIZED",market_timestamp=at.isoformat(),
              provider_timestamp=at.isoformat(),receive_timestamp=at.isoformat())
    data.pop(missing)
    quote=Observation(**data)
    original=demo.state.shadow.snapshot
    def port():
        stamp,status,_,account=original()
        return stamp,dict(status,authentication_verified=True,live_connection_verified=True,market_state="MARKET_OPEN"),[quote],account
    monkeypatch.setattr(demo.state.shadow,"snapshot",port)
    assert snapshot(demo)["account"]["valuation_paise"] is None

@pytest.mark.parametrize("path", ["/api/v1/account/reset","/api/v2/account","/api/v1/orders",
                                  "/api/v2/orders?mode=AUTHORIZED_LIVE","/api/v2/strategy-readiness/check"])
def test_demo_blocks_mutation_without_touching_local_snapshot(demo,path):
    engine=demo.state.authorized_engine
    original=engine.activity()
    with TestClient(demo) as client:
        response=client.post(path,json={},headers={"X-B0-Local":"1"})
        assert response.status_code==403 and response.json()["error"]["code"]=="OFFLINE_EVALUATION_READ_ONLY"
    assert original==engine.activity()

def test_demo_does_not_expose_market_stream(demo):
    with TestClient(demo) as client:
        with pytest.raises(WebSocketDisconnect) as blocked:
            with client.websocket_connect("/api/v2/stream",headers={"origin":"http://127.0.0.1:8000"}):
                pytest.fail("The demo admitted a quote stream")
        assert blocked.value.code==1008
