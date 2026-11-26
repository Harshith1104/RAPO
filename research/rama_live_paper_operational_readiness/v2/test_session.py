"""Synthetic status responses; no live requests, orders or account changes."""
from datetime import datetime
import httpx,pytest
from paper_trading.b3_config import Settings
from paper_trading.paper_strategy_bridge import bindings
from .verify_session import session_status,admission

@pytest.mark.parametrize('status',['NORMAL_OPEN','NORMAL_CLOSE','PRE_OPEN_START','PRE_OPEN_END','CLOSING_START','CLOSING_END','UNRECOGNIZED'])
def test_status_is_not_quote_or_order_eligibility(status):
    requests=[]
    def handler(request):
        requests.append(request)
        return httpx.Response(200,json={'status':'success','data':{'status':status}})
    def factory(**kwargs):return httpx.Client(transport=httpx.MockTransport(handler),**kwargs)
    result=session_status(Settings(token='SYNTHETIC_SECRET',enabled=True),client_factory=factory)
    assert len(requests)==1 and requests[0].url.path=='/v2/market/status/NSE'
    assert result['session_independently_confirmed']==(status=='NORMAL_OPEN')
    assert result['quote_observations']==result['websocket_connections']==result['eligible_quotes']==0
    assert 'SYNTHETIC_SECRET' not in str(result)

@pytest.mark.parametrize('code',[401,403,429,500])
def test_status_failure_fails_closed(code):
    factory=lambda **kw:httpx.Client(transport=httpx.MockTransport(lambda _:httpx.Response(code)),**kw)
    r=session_status(Settings(token='SYNTHETIC_SECRET',enabled=True),client_factory=factory)
    assert not r['session_independently_confirmed'] and r['authentication']!='SUCCESS'
    assert r['http_requests']==1 and r['retries']==0

def test_disabled_settings_do_not_request():
    def fail(**kwargs):raise AssertionError('network attempted')
    assert session_status(Settings(),client_factory=fail)['http_requests']==0

@pytest.mark.parametrize('when,status,expected',[
 ('2026-11-01T13:42:00+00:00',True,'BEFORE_INTENDED_SESSION'),
 ('2026-11-02T03:30:00+00:00',True,'BEFORE_CONTINUOUS_SESSION'),
 ('2026-11-02T04:30:00+00:00',False,'NSE_CONTINUOUS_SESSION_NOT_CONFIRMED'),
 ('2026-11-03T04:30:00+00:00',True,'DATED_STRATEGY_SESSION_EXPIRED')])
def test_both_target_and_independent_session_required(when,status,expected):
    target=bindings()['strategies']['S1']
    receipt=dict(session_independently_confirmed=status,authentication='SUCCESS')
    assert expected in admission(target,receipt,datetime.fromisoformat(when))

def test_open_session_is_only_a_quote_acquisition_prerequisite():
    t=bindings()['strategies']['S2']
    assert admission(t,dict(session_independently_confirmed=True,authentication='SUCCESS'),datetime.fromisoformat('2026-11-02T04:30:00+00:00'))==[]
    # Existing quote/account/funds and execution guards remain separate.
