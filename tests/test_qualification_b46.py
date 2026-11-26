import copy,json
from pathlib import Path
import numpy as np,pandas as pd,pytest
from fastapi.testclient import TestClient
from research.qualification_b46.audit import schedule,action_events,longest_run,classify_reasons
from research.qualification_b46.supplement import return_intervals
from research.qualification_b46.prepare import OUT
from research.prospective_b45.ledger import sha
from research.rama_rank.core import inputs,FEATURES
from paper_trading.coverage_api import evidence,create_app
from paper_trading.b3_config import Settings

def test_official_calendar_facts():
    cal=schedule();assert '2026-01-15' not in cal and '2026-02-01' in cal
    assert '2026-10-20' not in cal and '2026-10-22' in cal
    for number,date in [('72260','2026-01-12'),('72349','2026-01-16')]:
        r=json.loads((OUT/'official'/f'CMTR{number}.json').read_text());assert r['publication_date']==date and r['segment']=='CAPITAL_MARKET'
        assert r['sha256'] is None and sha(r['facts'])==r['facts_sha256'] # fact hash, NEVER a made-up PDF hash
    facts=json.loads((OUT/'calendar.json').read_text());s=next(r for r in facts['sessions'] if r['session_date']=='2026-02-01');assert s['type']=='SPECIAL' and s['end'].endswith('15:30:00+05:30')

@pytest.mark.parametrize('missing',[None,50,126])
def test_consecutive_returns_do_not_bridge_missing_closes(missing):
    dates=schedule()[:127];bars={d:dict(close=100) for d in dates}
    if missing is not None:bars.pop(dates[missing])
    trailing,segments=return_intervals(dates,bars)
    assert (trailing==126) if missing is None else trailing<126
    for r in segments:assert r['closes']==r['returns']+1

@pytest.mark.parametrize('event_type',['Dividend','Split','Bonus','Rights','Demerger'])
def test_action_window_is_interval_local(event_type):
    dates=schedule()[:160];bars={d:dict(close=100) for d in dates}
    # An old excluded pair need not taint a later126-return interval.
    trailing,runs=return_intervals(dates,bars,{dates[1],dates[2]});assert trailing==157
    trailing,_=return_intervals(dates,bars,{dates[-2],dates[-1]});assert trailing==0
    receipt=dict(url='https://api.upstox.com/fixture',sha256='fixture',retrieved_at='2030-01-01T12:00:00+00:00')
    body=dict(status='success',data=[dict(name=event_type,event_details=[dict(name='Ex date',value='14 Jan 2026')],amount=1,ratio='1:5')])
    event=action_events(body,receipt)[0];assert event['ex_date']=='2026-01-14' and not event['adjustment_applied'] and event['effective_date'] is None

def test_unknown_action_date_not_inferred_from_expiry():
    e=action_events(dict(status='success',data=[dict(name='Split',expiry_date='14 Jan 2026')]),dict(url='fixture',sha256='fixture',retrieved_at='2030-01-01T12:00:00+00:00'))[0]
    assert e['ex_date'] is None

def test_exact_frozen_feature_schema_on127_fixture_closes():
    dates=pd.bdate_range('2030-01-01',periods=128);i=np.arange(127)
    close=pd.DataFrame({f'S{j}':100*np.exp(.0001*j*i+.01*np.sin(i*.2+j*.1)) for j in range(15)},index=dates[:127])
    r=close.pct_change(fill_method=None).reindex(dates);x,eligible=inputs(r)
    assert list(x)==FEATURES and eligible.iloc[-1].all()
    assert all(np.isfinite(v.iloc[-1]).all() for v in x.values())
    changed=r.copy();changed.iloc[-1]=99;xx,_=inputs(changed)
    for k in FEATURES:assert x[k].iloc[-1].equals(xx[k].iloc[-1])

def test_constant_price_scale_cancels_but_transition_does_not():
    p=pd.Series([100.,101,102,103]);assert np.allclose(p.pct_change().dropna(),(p*.5).pct_change().dropna())
    mixed=p.copy();mixed.iloc[2:]*=.5;assert not np.allclose(p.pct_change().dropna(),mixed.pct_change().dropna())

def test_actual_funnel_and_independent_checks():
    d=evidence();assert d['candles']==7920 and len(d['rows'])==40
    assert d['counts']['calendar127']==40 and d['counts']['consecutive126']==40
    assert d['counts']['numerical_features']==36 and d['counts']['fully_qualified']==0
    assert all(r['events_in_candidate127'] for r in d['rows'])
    assert all(r['after_missing']==['2026-10-23'] and r['after_unexpected']==[] for r in d['rows'])
    assert all(r['overlap']['overlap_sessions']>126 for r in d['rows'])
    assert d['preview']['prediction'] is None and d['recorder']=='OFF'

@pytest.mark.parametrize('fault',['projection','source','capability','schema'])
def test_readonly_projection_fails_closed(tmp_path,fault):
    d=evidence();m=json.loads((OUT/'qualified_manifest.json').read_text())
    if fault=='source':d['source_hashes']={str(OUT/'not-present'):'0'*64}
    if fault=='capability':d['genuine_predictions']=1
    if fault=='schema':d['schema_version']='BAD'
    # Temporary fixture mutations only; real evidence is never edited.
    raw=json.dumps(d).encode();(tmp_path/'qualified_evidence.json').write_bytes(raw)
    m['sha256']=__import__('hashlib').sha256(raw).hexdigest() if fault!='projection' else '0'*64
    (tmp_path/'qualified_manifest.json').write_text(json.dumps(m))
    with pytest.raises(__import__('fastapi').HTTPException):evidence(tmp_path)

def test_new_endpoints_readonly_and_account_isolation(tmp_path):
    with TestClient(create_app(tmp_path/'isolated.sqlite3',provider_settings=Settings())) as c:
        assert c.get('/api/v1/research/coverage').status_code==200
        assert c.post('/api/v1/research/coverage',json={}).status_code in (403,405)
        assert c.get('/api/v2/activity').json()['orders']==[]

def test_frozen_ledger_unchanged_and_model_hash_bound():
    d=evidence();m=json.loads((OUT/'model_hashes.json').read_text());assert m['code_verified'] and d['model']['artifact_hash']==m['model_artifact_hash']
    state=json.loads((OUT/'recorder_state.json').read_text());assert state['mode']=='OFF' and state['genuine_predictions']==0 and state['scored']==0
