import pytest
from research.coverage_b46 import inspect,sessions
KEY='NSE_EQ|INE009A01021'
def test_base_calendar_holidays_not_weekdays():
    dates=sessions();assert '2026-10-20' not in dates and '2026-10-19' in dates and '2026-10-17' not in dates
def test_127_closes_not_qualification():
    dates=sessions()[:127];p=dict(status='success',data=dict(candles=[[d+'T00:00:00+05:30',100,102,99,101,1000,0] for d in dates]))
    b,errors=inspect(p,KEY);assert len(b)==127 and not errors
    p['data']['candles']*=2;assert len(inspect(p,KEY)[0])==127
def test_empty_and_bad_response():
    assert inspect(dict(status='success',data=dict(candles=[])),KEY)==({},[])
    with pytest.raises(ValueError):inspect(dict(status='error'),KEY)
