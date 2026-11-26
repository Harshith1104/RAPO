"""B491 production-path tests use isolated SYNTHETIC_QA,never user accounts."""
import copy
import json
import sqlite3
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import numpy as np
import pandas as pd
import pytest

from research.monthly_b491.fixtures import fixture,approved_adapter,reference
from research.monthly_b491.calendar import TABLE,closed_calendar,ready_after,stable_final_pair
from research.monthly_b491.registry import current_protocol,validate
from research.monthly_b491.adapter import MonthlyRecorder
from research.monthly_b491.ingress import load_snapshot
from research.monthly_b491.evaluation import evaluate
from research.monthly_b491.evidence import ROOT,OUT,B49,B48
from research.protocol_b49.core import decision_window,target_weights
from research.protocol_b49.registry import read
from research.prospective_b45.ledger import Ledger,instant,sha
from research.prospective_b45.operator import DB
from research.nse_data_recovery.controls import digest
from research.dividend_b47.checkpoint import compare,metadata


def rewrite(path,value):
    # ONLY pytest temporary fixture files;never immutable project products.
    path.write_text(json.dumps(value,allow_nan=False))


@pytest.fixture
def system(tmp_path):
    p,c,t,b=fixture(tmp_path/'input');a=approved_adapter(tmp_path/'operator',p=p,clock=t)
    return a,p,c,t,b,tmp_path


def record(sys):
    a,p,c,t,b,_=sys;return a.record(c,b,'2026-11-02')


def edit_review(sys,fn):
    a,p,c,t,b,_=sys;manifest=read(b);path=__import__('pathlib').Path(manifest['review']['file']);r=read(path)
    fn(r);rewrite(path,r);manifest['review']=reference(path);rewrite(b,manifest)


def edit_payload(bundle,symbol,fn):
    manifest=read(bundle);item=next(r for r in manifest['series'] if r['symbol']==symbol)
    meta_path=__import__('pathlib').Path(item['receipts'][0]['file']);meta=read(meta_path);body_path=__import__('pathlib').Path(meta['payload_file'])
    body=read(body_path);fn(body);rewrite(body_path,body)
    for ref in item['receipts']:
        path=__import__('pathlib').Path(ref['file']);m=read(path);m['payload_sha256']=digest(body_path);rewrite(path,m);ref.update(reference(path))
    rewrite(bundle,manifest)


def outbundle(sys):
    a,p,c,t,b,root=sys
    _,cal,_,bundle=fixture(root/'outcome',33,stage='outcome',p=p,calendar=c,clock=t)
    c['reviewed_at']=cal['reviewed_at']
    t.value=instant('2026-11-30T18:00:00+05:30')
    return bundle


def test_pdf_actual_reference_integrity_and_independent_official_bytes():
    r=read(OUT/'independent_browser_verification.json')
    assert r['exact_byte_match'] and r['source_url'].endswith('/CMTR76941.pdf')
    assert digest(ROOT/'CMTR76941.pdf')==r['sha256']=='ce94ee1c54d98eccdf3c30fa0673ae2b6a49ea4ed4a72fb83d826f4359f71d58'
    text=(OUT/'local_circular_text.txt').read_text()
    assert all(s in text for s in ['NSE/CMTR/76941','October 19, 2026','November 08, 2026','CAPITAL MARKET SEGMENT','16:15'])


def test_special_timing_table_matches_actual_stages_and_calendar():
    c=closed_calendar();r=next(r for r in c['sessions'] if r['date']=='2026-11-08')
    assert r['type']=='SPECIAL' and r['start'].endswith('14:20:00+05:30')
    assert ('CTS CAS securities','14:20','15:15') in TABLE
    assert ('CAS matching/confirmation','15:30','15:35') in TABLE
    assert ('Post close','15:50','16:00') in TABLE
    assert r['completion_barrier'].endswith('16:15:00+05:30')


@pytest.mark.parametrize('cls',['CAS','NON_CAS','SPECIAL_PREOPEN','UNKNOWN'])
def test_no_1530_special_bar_completion_for_any_security_class(cls):
    c=closed_calendar();bar=dict(session_date='2026-11-08',volume=100,close=100)
    a=dict(bar=bar,observed_at='2026-11-08T15:30:01+05:30');b=dict(bar=bar,observed_at='2026-11-08T15:30:04+05:30')
    assert not stable_final_pair(c,'2026-11-08',a,b,security_class=cls,final_review=True,now='2026-11-08T18:00:00+05:30')
    a['observed_at']='2026-11-08T16:45:01+05:30';b['observed_at']='2026-11-08T16:45:04+05:30'
    assert stable_final_pair(c,'2026-11-08',a,b,security_class=cls,final_review=True,now='2026-11-08T18:00:00+05:30')
    assert not stable_final_pair(c,'2026-11-08',a,b,security_class=cls,final_review=False,now='2026-11-08T18:00:00+05:30')


def test_calendar_closures_special_monthly_first_and20_session_off_by_one():
    c=closed_calendar();ds=[r['date'] for r in c['sessions']]
    assert '2026-01-15' not in ds and '2026-02-01' in ds and '2026-11-08' in ds and '2026-11-10' not in ds
    assert decision_window(c,'2026-02-01')[1]['date']=='2026-02-01'
    cut,first,slots=decision_window(c,'2026-11-02')
    assert cut['date']=='2026-10-30' and slots[0]['date']=='2026-11-02' and slots[-1]['date']=='2026-11-30' and len(slots)==20
    with pytest.raises(ValueError):decision_window(c,'2026-11-03')
    with pytest.raises(ValueError):decision_window(c,'2026-10-26')


def test_actual_NSE_top10_adaptation_differs_from_author_fully_invested_rule():
    cfg=read(ROOT/'research/rama_rank/protocol.json')
    assert cfg['allocation']['exposure']==.9 and cfg['allocation']['cash']==.1
    f=pd.read_csv(ROOT/'outputs/b4_3/v2/theoretical_weights.csv');q=f[f.model.eq('B_ridge')]
    assert len(q)>0
    for _,g in q.groupby('decision'):
        assert g.weight.sum()==pytest.approx(.9)
        assert np.allclose(g.loc[g.weight>0,'weight'],.09) and np.allclose(g.cash,.1)
    source=(ROOT/'outputs/b4_3/v1/source_review/code_baseline.py.txt').read_text()
    assert '"top10_return": top[f"future_return_{HORIZON}d"].mean()' in source
    assert current_protocol()['top10']==read(B49/'registered_protocol_v2.json')['top10']


@pytest.mark.parametrize('count',[31,33,36,40])
def test_dynamic_genuine_adapter_codepath_all_eligible_under_synthetic_namespace(tmp_path,count):
    p,c,t,b=fixture(tmp_path/'input',count);a=approved_adapter(tmp_path/'op',p=p,clock=t)
    e=a.record(c,b,'2026-11-02');assert e['payload']['eligible_count']==count
    assert not e['payload']['genuine'] and e['payload']['namespace']=='SYNTHETIC_QA'
    assert e['created_at']==e['payload']['append_requested_at'] and not e['payload']['trading']


def test_under15_abstain_no_partial_prediction(tmp_path):
    p,c,t,b=fixture(tmp_path/'input',14);a=approved_adapter(tmp_path/'op',p=p,clock=t)
    e=a.record(c,b,'2026-11-02');assert e['status']=='ABSTAIN' and 'TOO_FEW' in e['reason']
    assert a._events()==[]


@pytest.mark.parametrize('fault',['identity','actions','final_close','provenance','feature','source'])
def test_bad_security_excluded_without_relaxation(system,fault):
    a,p,c,t,b,_=system;name=p['population'][0]['symbol']
    if fault=='identity':edit_review(system,lambda r:r['rows'][0]['identity'].update(supported=False))
    if fault=='actions':edit_review(system,lambda r:r['rows'][0]['actions']['events'].append(dict(event_type='Split',ex_date='2026-09-01')))
    if fault=='final_close':edit_review(system,lambda r:r['rows'][0].update(final_daily_close_supported=False))
    if fault=='provenance':edit_review(system,lambda r:r['rows'][0].update(origin_verified=False))
    if fault=='feature':edit_payload(b,name,lambda body:body['data']['candles'].__setitem__(-1,body['data']['candles'][-2]))
    if fault=='source':
        manifest=read(b);manifest['series'][0]['receipts'][0]['sha256']='0'*64;rewrite(b,manifest)
    e=record(system);assert e['payload']['eligible_count']==32 and name not in e['payload']['eligible']


def test_stale_missing_mixed_cutoff_and_network_disconnection_fail_closed(system):
    a,p,c,t,b,_=system
    manifest=read(b)
    for item in manifest['series']:item['receipts']=[]
    rewrite(b,manifest)
    assert a.preflight(c,b,'2026-11-02')['status']=='ABSTAIN'
    b.unlink();assert a.preflight(c,b,'2026-11-02')['status']=='ABSTAIN'


@pytest.mark.parametrize('fault',['mode_off','only_design','wrong_scope','expired','same_approval','paused','generic_ON'])
def test_distinct_design_activation_boundary_no_old_ON_bypass(system,fault):
    a,p,c,t,b,_=system;cfg=read(a.path)
    if fault in ['mode_off','generic_ON']:cfg['mode']='OFF'
    if fault=='only_design':cfg['passive_approval']=None
    if fault=='wrong_scope':cfg['processing_hash']='0'*64
    if fault=='same_approval':cfg['passive_approval']=cfg['design_approval']
    if fault=='paused':cfg['paused']=True
    if fault=='expired':t.value=instant('2027-01-02T00:00:00Z')
    rewrite(a.path,cfg)
    with pytest.raises((PermissionError,ValueError)):record(system)
    assert a._events()==[]


def test_wrong_protocol_model_processing_and_QA_runtime_target_rejected(system):
    a,p,c,t,b,_=system;cfg=read(a.path);cfg['protocol_hash']='0'*64;rewrite(a.path,cfg)
    with pytest.raises(ValueError):record(system)
    cfg['protocol_hash']=sha(p);cfg['ledger']=str(DB);rewrite(a.path,cfg)
    with pytest.raises(PermissionError):MonthlyRecorder(a.path,qa=True,now=t)


@pytest.mark.parametrize('stamp',['2026-10-30T15:30:00+05:30','2026-11-02T09:15:00+05:30'])
def test_no_early_close_or_past_prediction_backfill(system,stamp):
    a,p,c,t,b,_=system;t.value=instant(stamp)
    e=record(system);assert e['status']=='ABSTAIN' and not a._events()


def test_duplicate_retry_restart_and_after_market_read_recovery(system):
    a,p,c,t,b,_=system;e=record(system)
    restart=MonthlyRecorder(a.path,qa=True,now=t)
    assert restart.record(c,b,'2026-11-02')['record_hash']==e['record_hash']
    t.value=instant('2026-11-02T10:00:00+05:30')
    assert restart.record(c,b,'2026-11-02')['record_hash']==e['record_hash']
    assert len(a._events())==1


def test_crash_before_during_after_append_and_concurrency(system,monkeypatch):
    a,p,c,t,b,_=system;original=a._append
    def before(*args,**kwargs):raise OSError('SYNTHETIC_BEFORE_APPEND_CRASH')
    monkeypatch.setattr(a,'_append',before)
    with pytest.raises(OSError):record(system)
    assert not a._events()
    monkeypatch.setattr(a,'_append',original)
    # SQLite's trigger abort simulates a failure within INSERT transaction.
    l=Ledger(a.config['ledger'],test=True,now=t)
    with l.connect() as conn:conn.execute("CREATE TRIGGER qa_abort BEFORE INSERT ON events BEGIN SELECT RAISE(ABORT,'QA_CRASH'); END")
    with pytest.raises(sqlite3.DatabaseError):record(system)
    assert not a._events()
    with l.connect() as conn:conn.execute('DROP TRIGGER qa_abort')
    def after(*args,**kwargs):
        result=original(*args,**kwargs);raise OSError('SYNTHETIC_AFTER_COMMIT_BEFORE_ACK')
    monkeypatch.setattr(a,'_append',after)
    with pytest.raises(OSError):record(system)
    assert len(a._events())==1
    monkeypatch.setattr(a,'_append',original)
    with ThreadPoolExecutor(2) as pool:values=list(pool.map(lambda _:a.record(c,b,'2026-11-02'),range(2)))
    assert values[0]['record_hash']==values[1]['record_hash'] and len(a._events())==1


def test_approval_revocation_during_candidate_build_prevents_append(system,monkeypatch):
    a,p,c,t,b,_=system;old=a.preflight
    def changed(*args,**kwargs):
        result=old(*args,**kwargs);cfg=read(a.path);cfg['paused']=True;rewrite(a.path,cfg);return result
    monkeypatch.setattr(a,'preflight',changed)
    with pytest.raises(PermissionError):record(system)
    assert not a._events()


def test_due_scheduler_and_evaluation_states_and_null_not_zero(system):
    a,p,c,t,b,_=system
    result=evaluate([],p,sha(p),now=t(),namespace='REAL_OBSERVATION')
    assert result['status']=='NO_GENUINE_PREDICTIONS' and result['mean_ridge_ic'] is None
    e=record(system)
    assert a.mature_due(c,b)[0]['status']=='PREDICTIONS_PENDING_MATURITY'
    result=evaluate(a._events(),p,sha(p),now=t(),namespace='SYNTHETIC_QA')
    assert result['status']=='PREDICTIONS_PENDING_MATURITY' and result['mean_delta_ic'] is None
    out=outbundle(system);assessed=a.outcome(e['record_hash'],c,out)
    assert assessed['payload']['metrics']['n']==33
    result=evaluate(a._events(),p,sha(p),now=t(),namespace='SYNTHETIC_QA')
    assert result['status']=='INSUFFICIENT_MATURED_OBSERVATIONS' and result['matched_months']==1 and result['formal_inference'] is None


@pytest.mark.parametrize('fault',['missing_special','premature_special_close','masked_action','input_revision','missing_bar','wrong_identity'])
def test_outcome_special_masks_revisions_censor_or_pending_no_fake_label(system,fault):
    a,p,c,t,b,_=system;e=record(system);out=outbundle(system);name=e['payload']['eligible'][0]
    if fault in ['missing_special','missing_bar']:
        d='2026-11-08' if fault=='missing_special' else '2026-11-30'
        edit_payload(out,name,lambda body:body['data'].update(candles=[v for v in body['data']['candles'] if not v[0].startswith(d)]))
    if fault=='input_revision':
        def change(body):
            row=next(v for v in body['data']['candles'] if v[0].startswith('2026-10-30'));row[4]*=1.0001
        edit_payload(out,name,change)
    if fault in ['masked_action','wrong_identity']:
        manifest=read(out);path=__import__('pathlib').Path(manifest['review']['file']);r=read(path)
        if fault=='masked_action':r['rows'][0]['actions']['events']=[dict(event_type='Dividend',ex_date='2026-11-08')]
        else:r['rows'][0]['identity']['supported']=False
        rewrite(path,r);manifest['review']=reference(path);rewrite(out,manifest)
    if fault=='premature_special_close':
        # Direct source-completion test:time alone never creates an outcome.
        assert ready_after(c,'2026-11-08')>instant('2026-11-08T15:30:00+05:30')
        t.value=instant('2026-11-08T15:30:00+05:30')
        c['reviewed_at']='2026-10-30T17:00:12+05:30'
        with pytest.raises(ValueError,match='NOT_MATURE'):a.outcome(e['record_hash'],c,out)
        return
    o=a.outcome(e['record_hash'],c,out)['payload']
    if fault=='input_revision':assert o['input_revision_invalidated'] and o['metrics'] is None
    elif fault in ['missing_special','missing_bar','wrong_identity']:assert name in o['pending'] and o['metrics'] is None
    else:assert name in o['censored'] and name not in o['returns'] and o['metrics']['n']==32


def test_append_only_outcome_revisions_no_promotion_and_mixed_calendar(system):
    a,p,c,t,b,_=system;e=record(system);out=outbundle(system);first=a.outcome(e['record_hash'],c,out)
    assert a.outcome(e['record_hash'],c,out)['record_hash']==first['record_hash']
    cal=copy.deepcopy(c);cal['sessions']=[r for r in cal['sessions'] if r['date']!='2026-11-08']
    with pytest.raises(ValueError):a.outcome(e['record_hash'],cal,out)
    with Ledger(a.config['ledger'],test=True,now=t).connect() as conn:
        with pytest.raises(sqlite3.DatabaseError):conn.execute('DELETE FROM events')
    assert Ledger.readonly(a.config['ledger']).events()==a._events()


@pytest.mark.parametrize('fault',['special_end','missing_sunday','unreviewed_month','source_missing','wrong_instrument','mixed_cutoff','late_provider_revision'])
def test_calendar_and_receipt_tampering_cannot_bypass_gates(system,fault):
    a,p,c,t,b,_=system
    if fault=='special_end':
        next(r for r in c['sessions'] if r['date']=='2026-11-08')['end']='2026-11-08T15:30:00+05:30'
    if fault=='missing_sunday':c['sessions']=[r for r in c['sessions'] if r['date']!='2026-11-08']
    if fault=='unreviewed_month':c['complete_months'].remove('2026-11')
    if fault=='source_missing':c['source_refs']=[]
    if fault in ['wrong_instrument','late_provider_revision']:
        manifest=read(b);ref=manifest['series'][0]['receipts'][1];path=__import__('pathlib').Path(ref['file']);meta=read(path)
        if fault=='wrong_instrument':meta['instrument_key']='NSE_EQ|INE000000000'
        else:meta['retrieved_at']='2026-11-02T10:00:00+05:30'
        rewrite(path,meta);ref.update(reference(path));rewrite(b,manifest)
    if fault=='mixed_cutoff':
        edit_review(system,lambda r:r['rows'][0].update(cutoff='2026-10-29'))
    e=record(system)
    if fault in ['wrong_instrument','mixed_cutoff','late_provider_revision']:
        assert e['payload']['eligible_count']==32 and p['population'][0]['symbol'] not in e['payload']['eligible']
    else:assert e['status']=='ABSTAIN' and not a._events()


def test_mature_evaluator_matched_comparator_omission_is_not_zero_IC(system):
    a,p,c,t,b,_=system;e=record(system);out=outbundle(system);a.outcome(e['record_hash'],c,out)
    records=copy.deepcopy(a._events());pred=next(e for e in records if e['kind']=='B491_PREDICTION')
    del pred['payload']['scores'][pred['payload']['eligible'][0]]['momentum']
    result=evaluate(records,p,sha(p),now=t(),namespace='SYNTHETIC_QA')
    assert result['mean_delta_ic'] is None and result['matched_months']==0
    assert result['dates'][0]['unscorable_reason']=='COMPARATOR_OMISSION_OR_NONFINITE_COMMITTED_SCORE'


def test_terminal126_month_evaluation_and_missing_calendar_grid_are_deterministic(system):
    a,p,c,t,b,_=system;pred=record(system);out=outbundle(system);outcome=a.outcome(pred['record_hash'],c,out)
    events=[]
    for i,month in enumerate(pd.period_range('2030-01',periods=126,freq='M')):
        # Pure synthetic event structures,NOT appended to genuine or QA ledger.
        pe=copy.deepcopy(pred);pe['record_hash']='SYNTHETIC_PRED_'+str(i)
        pe['created_at']=str(month.start_time.date())+'T00:00:00Z'
        q=pe['payload'];q['signal_session']=str(month.start_time.date());q['approved_first_signal']='2030-01-01'
        q['outcome_sessions']=[str(d.date()) for d in pd.bdate_range(month.start_time,periods=20)]
        oe=copy.deepcopy(outcome);oe['payload']['prediction_hash']=pe['record_hash']
        oe['payload']['outcome_endpoint']=q['outcome_sessions'][-1]
        ridge=float(.03+.08*np.sin(i*.27));momentum=float(.02*np.cos(i*.13))
        oe['payload']['metrics']=dict(ridge=ridge,momentum=momentum,delta_ic=ridge-momentum,n=33)
        events+=[pe,oe]
    assert evaluate(events[:-2],p,sha(p),now='2040-06-30T23:00:00Z',namespace='SYNTHETIC_QA')['formal_inference'] is None
    r=evaluate(events,p,sha(p),now='2040-06-30T23:00:00Z',namespace='SYNTHETIC_QA')
    assert r['status']=='EVALUATION_AVAILABLE' and r['matched_months']==126 and r['genuine_predictions']==0
    assert r==evaluate(events,p,sha(p),now='2040-06-30T23:00:00Z',namespace='SYNTHETIC_QA')
    assert r['formal_inference']['hac_lags_months']==2 and r['formal_inference']['block_months']==3


def test_current_decision_requires_calendar_review_after_actual_cutoff(system):
    a,p,c,t,b,_=system;c['reviewed_at']='2026-10-24T20:00:00Z'
    result=record(system)
    assert result.get('status')=='ABSTAIN' and 'STALE_CALENDAR' in result['reason']
    assert not a._events()


def test_maturity_requires_fresh_endpoint_calendar_review(system):
    a,p,c,t,b,_=system;e=record(system);out=outbundle(system)
    c['reviewed_at']='2026-10-31T00:00:00Z'
    with pytest.raises(ValueError,match='STALE_CALENDAR'):a.outcome(e['record_hash'],c,out)


def test_evaluation_fails_closed_if_committed_outcome_source_bytes_changed(system):
    a,p,c,t,b,_=system;e=record(system);out=outbundle(system);a.outcome(e['record_hash'],c,out)
    # A previously assessed immutable source was changed;do not keep reporting
    # its old metric as valid without a new reviewed lineage assessment.
    manifest=read(out);path=__import__('pathlib').Path(manifest['review']['file']);value=read(path)
    value['TEST_TAMPER']='SYNTHETIC';rewrite(path,value)
    result=evaluate(a._events(),p,sha(p),now=t(),namespace='SYNTHETIC_QA')
    assert result['mean_delta_ic'] is None and result['matched_months']==0


@pytest.mark.parametrize('fault',['open','revoked'])
def test_write_lock_wait_cannot_outlive_deadline_or_approval(system,monkeypatch,fault):
    a,p,c,t,b,_=system
    original=Ledger.connect
    def delayed(ledger):
        conn=original(ledger)
        # Simulate delay before the transactional writer acquires its lock.
        # Constructor is deliberately unaffected; only the append connection.
        if getattr(delayed,'calls',0)>=1:
            if fault=='open':t.value=instant('2026-11-02T09:15:00+05:30')
            else:
                cfg=read(a.path);cfg['paused']=True;rewrite(a.path,cfg)
        delayed.calls=getattr(delayed,'calls',0)+1
        return conn
    monkeypatch.setattr(Ledger,'connect',delayed)
    with pytest.raises((ValueError,PermissionError)):record(system)
    monkeypatch.setattr(Ledger,'connect',original)
    assert not a._events()


def test_real_source_dry_run_and_global_preservation():
    # One-shot receipt may not exist until QA generation;actual equality is
    # checked in that generator and again when the receipt has been created.
    f=OUT/'historical_real_input_dry_run.json'
    if f.exists():
        r=read(f);assert r['classification']=='HISTORICAL_REAL_INPUT_DRY_RUN' and r['two_equal'] and r['original_preview_equal']
        assert not r['prospective_statistical_sample_inclusion']
    b=read(OUT/'before.json');assert not compare(b['files'])['mismatches'] and not compare(b['runtime'])['mismatches']
    assert metadata()==b['env_metadata']
    e=Ledger.readonly(DB).events();assert e[-1]['record_hash']==b['ledger_head'] and len(e)==b['ledger_events']
    assert not any(e['kind'] in ['PREDICTION','SCORE','B491_PREDICTION','B491_OUTCOME'] for e in e)
