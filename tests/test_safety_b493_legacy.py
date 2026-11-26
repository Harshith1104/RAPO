"""Expected failures document sealed pre-repair defects; SYNTHETIC_QA only.

No old implementation or test is modified. strict=True prevents an unexpected
legacy pass being misreported as a reproduced defect.
"""
import copy
import json
from pathlib import Path
import pandas as pd
import pytest
from research.monthly_b491.fixtures import fixture,approved_adapter,reference
from research.monthly_b491.registry import current_protocol
from research.monthly_b491.calendar import closed_calendar
from research.monthly_b491.evaluation import evaluate
from research.protocol_b49.core import decision_window
from research.prospective_b45.ledger import instant,sha


def changed_review(bundle,change):
    m=json.loads(bundle.read_text());f=Path(m['review']['file']);r=json.loads(f.read_text())
    change(r);f.write_text(json.dumps(r));m['review']=reference(f);bundle.write_text(json.dumps(m))


def legacy_pair(tmp_path):
    p,c,t,b=fixture(tmp_path/'input');a=approved_adapter(tmp_path/'op',p=p,clock=t)
    pred=a.record(c,b,'2026-11-02')
    _,c,_,out=fixture(tmp_path/'outcome',stage='outcome',p=p,calendar=c,clock=t)
    t.value=instant('2026-11-30T18:00:00+05:30')
    return a,p,c,t,b,pred,out


@pytest.mark.xfail(strict=True,reason='B492-F01 sealed outcome drops provenance blocker')
def test_F01_legacy_rejected_outcome_must_not_score(tmp_path):
    a,p,c,t,b,pred,out=legacy_pair(tmp_path)
    changed_review(out,lambda r:[row.update(origin_verified=False) for row in r['rows']])
    result=a.outcome(pred['record_hash'],c,out)
    assert result['payload']['metrics'] is None


@pytest.mark.xfail(strict=True,reason='B492-F02 raw-identical action correction not propagated')
def test_F02_legacy_historical_action_correction_must_invalidate(tmp_path):
    a,p,c,t,b,pred,out=legacy_pair(tmp_path)
    changed_review(out,lambda r:r['rows'][0]['actions']['events'].append(dict(event_type='Dividend',ex_date='2026-09-01')))
    assert a.outcome(pred['record_hash'],c,out)['payload']['input_revision_invalidated']


@pytest.mark.xfail(strict=True,reason='B492-F03 actual December1 calendar lacks five-session deadline')
def test_F03_legacy_requires_deadline():
    c=closed_calendar();_,_,h=decision_window(c,'2026-12-01')
    dates=[r['date'] for r in c['sessions']]
    assert dates.index(h[-1]['date'])+5<len(dates)


@pytest.mark.xfail(strict=True,reason='B492-F04 abstention is stdout only')
def test_F04_legacy_abstention_must_be_durable(tmp_path):
    p,c,t,b=fixture(tmp_path/'input',14);a=approved_adapter(tmp_path/'op',p=p,clock=t)
    assert a.record(c,b,'2026-11-02')['status']=='ABSTAIN'
    assert any('ABSTENTION' in e['kind'] for e in a._events())


@pytest.mark.xfail(strict=True,reason='B492-F05 empty experiment has no cap accounting')
def test_F05_legacy_empty_cap_count():
    p=current_protocol();r=evaluate([],p,sha(p),now='2042-01-01T00:00:00Z',namespace='SYNTHETIC_QA')
    assert r['scheduled_month_slots']==180


@pytest.mark.xfail(strict=True,reason='B492-F06 terminal sample recalculates and can reopen')
def test_F06_legacy_terminal_must_survive_source_loss(tmp_path):
    a,p,c,t,b,pred,out=legacy_pair(tmp_path);o=a.outcome(pred['record_hash'],c,out);events=[]
    for i,m in enumerate(pd.period_range('2030-01',periods=126,freq='M')):
        pe=copy.deepcopy(pred);pe['record_hash']='SYNTHETIC_'+str(i);q=pe['payload']
        q['signal_session']=str(m.start_time.date());q['approved_first_signal']='2030-01-01'
        q['outcome_sessions']=[str(x.date()) for x in pd.bdate_range(m.start_time,periods=20)]
        oe=copy.deepcopy(o);oe['payload']['prediction_hash']=pe['record_hash'];oe['payload']['outcome_endpoint']=q['outcome_sessions'][-1]
        oe['payload']['metrics']=dict(ridge=.05+i*.0001,momentum=.01,delta_ic=.04+i*.0001,n=33)
        events += [pe,oe]
    first=evaluate(events,p,sha(p),now='2040-06-01T00:00:00Z',namespace='SYNTHETIC_QA');assert first['matched_months']==126
    b.unlink()  # isolated temporary source only; never an archived file
    second=evaluate(events,p,sha(p),now='2040-06-01T00:00:00Z',namespace='SYNTHETIC_QA')
    assert second['matched_months']==126


@pytest.mark.xfail(strict=True,reason='B492-F07 normalizer absent from runtime pins')
def test_F07_legacy_dependency_closure():
    p=current_protocol();pins=p['processing']['code_hashes']|p['processing']['base_code_hashes']
    assert str(Path('research/prospective_b45/data.py').resolve()) in pins
