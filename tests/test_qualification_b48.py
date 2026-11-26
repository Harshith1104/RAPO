import copy,json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from research.qualification_b48.core import PROCESSING,reconcile_events,stable_pair,available_before,interval_supported,source_basis,price_scale,frozen_preview
from research.qualification_b48.prepare import OUT,rank
from research.prospective_b45.ledger import sha
from research.nse_data_recovery.controls import digest
from paper_trading.b3_config import ROOT,Settings
from paper_trading.qualification_api import evidence,create_app

def event(ex='2030-06-19',record='2030-06-19',amount=5.):return dict(event_type='Dividend',ex_date=ex,record_date=record,amount=amount,ratio=None,terms={'dividend type':'Final'})
def fact(**changes):
    f=dict(symbol='S0',event_type='Dividend',ex_date='2030-06-19',record_date='2030-06-19',amount=5.,source_url='https://www.nseindia.com/fixture',evidence_sha256='SYNTHETIC_FIXTURE');f.update(changes);return f

def test_official_action_terms_reconciliation():
    e=reconcile_events([event()],[fact()],'S0');assert e[0]['reconciliation']=='OFFICIAL_TERMS_CORROBORATED'

def test_wrong_dividend_ex_date_conflict_not_silent_repair():
    e=reconcile_events([event('2030-06-18')],[fact()],'S0');assert e[0]['reconciliation']=='EX_DATE_CONFLICT'

def test_missing_dividend_amount_does_not_invent_cash_or_date():
    e=reconcile_events([event(amount=None)],[],'S0');assert e[0]['amount'] is None and e[0]['ex_date']=='2030-06-19' and e[0]['reconciliation']=='PROVIDER_ONLY'

def test_duplicate_evidence_not_duplicate_events_or_cash():
    e=reconcile_events([event(),event()],[fact(),fact()],'S0');assert len(e)==1

@pytest.mark.parametrize('kind',['Rights','Split','Demerger','BuyBack'])
def test_independently_seen_structural_event_is_not_dropped(kind):
    e=reconcile_events([],[fact(event_type=kind,amount=None)],'S0');assert e[0]['event_type']==kind and e[0]['reconciliation']=='SUPPLEMENTED_OFFICIAL_EVENT'

def test_record_date_is_not_ex_date_and_conflict_preserved():
    e=reconcile_events([event(record='2030-06-20')],[fact()],'S0')[0]
    assert e['ex_date']=='2030-06-19' and e['provider_record_date']=='2030-06-20' and e['record_date']=='2030-06-19'

@pytest.mark.parametrize('change',[dict(kind='CURRENT_POINT'),dict(isin='DIFFERENT'),dict(start='2030-06-02'),dict(end='2030-06-28'),dict(source_refs=[])])
def test_identity_current_point_cannot_certify_historical_interval(change):
    d=dict(kind='SUPPORTED_EFFECTIVE_INTERVAL',isin='INE040A01034',start='2030-06-01',end='2030-06-30',source_refs=['SYNTHETIC_INDEPENDENT_FIXTURE']);d.update(change)
    assert not interval_supported(d,'INE040A01034','2030-06-01','2030-06-30')

def test_true_bounded_identity_interval_no_lifetime_requirement():
    d=dict(kind='SUPPORTED_EFFECTIVE_INTERVAL',isin='INE040A01034',start='2030-06-01',end='2030-06-30',source_refs=['SYNTHETIC_FIXTURE'])
    assert interval_supported(d,'INE040A01034','2030-06-02','2030-06-29')

@pytest.mark.parametrize('basis',['UNKNOWN','TOTAL_RETURN','DIVIDEND_BACK_ADJUSTED'])
def test_raw_versus_adjusted_incompatibility(basis):
    assert not source_basis([dict(independent_origin=True,kind='SUPPORTED_BASIS_INTERVAL',start='2030-01-01',end='2030-12-31',source_refs=['fixture'])],documented_basis=basis,window_start='2030-06-01',window_end='2030-06-30')

def test_single_matching_price_or_current_isin_not_interval_certificate():
    assert not source_basis([dict(independent_origin=True,kind='SAMPLED_CLOSE',date='2030-06-19')],documented_basis='UNADJUSTED_CONSISTENT_PRICE_RETURN',window_start='2030-06-01',window_end='2030-06-30')

def test_constant_scale_and_action_transition_are_distinct():
    a=[100,101,102];assert price_scale(a,[50,50.5,51])['constant_scale'];assert not price_scale(a,[100,50.5,51])['constant_scale'];assert not price_scale(a,[50,50.5,51])['unit_match']

@pytest.mark.parametrize('fault',['missing','revised','intraday','too_close'])
def test_current_completed_cutoff_requires_actual_pair(fault):
    a={'2030-06-19':{'close':100}};b=copy.deepcopy(a);m1={'retrieved_at':'2030-06-19T11:00:00Z'};m2={'retrieved_at':'2030-06-19T11:00:03Z'}
    if fault=='missing':b={}
    if fault=='revised':b['2030-06-19']['close']=101
    if fault=='intraday':m1['retrieved_at']='2030-06-19T10:00:00Z'
    if fault=='too_close':m2['retrieved_at']='2030-06-19T11:00:01Z'
    assert not stable_pair(a,b,m1,m2,'2030-06-19')

def test_prospective_availability_not_fake_original_publication():
    assert available_before(['2030-06-20T06:00:00Z'],'2030-06-20T06:01:00Z')
    assert not available_before(['2030-06-20T06:00:00Z'],'2030-06-19T06:01:00Z')

def preview_fixture():
    spec=json.loads((ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json').read_text())['payload'];spec=copy.deepcopy(spec)
    assets=list(spec['universe'])[:15];idx=pd.bdate_range(end='2030-06-19',periods=200);i=np.arange(200)
    returns=pd.DataFrame({s:.002*np.sin(i*.2+j*.13)+.0001*j for j,s in enumerate(assets)},index=idx)
    rows=[dict(symbol=s,data_qualified=True,current_completed_bar=True,cutoff='2030-06-19',blockers=[]) for s in assets]
    kwargs=dict(cutoff='2030-06-19',signal_session='2030-06-20',preview_at='2030-06-19T12:00:00Z',source_availability=['2030-06-19T11:00:05Z'])
    protocol=dict(processing_version=PROCESSING,status='REVIEWED_PREVIEW_ONLY')
    return returns,rows,spec,protocol,kwargs

def test_frozen_preview_deterministic_synthetic_only_no_recording():
    r,rows,s,p,k=preview_fixture();a=frozen_preview(r,rows,s,p,**k);b=frozen_preview(r,rows,s,p,**k)
    assert a==b and len(a['scores'])==15 and a['recorder']=='OFF' and not a['recorded'] and a['genuine_predictions']==0

@pytest.mark.parametrize('fault',['14stocks','mixed_cutoff','future_retrieval','wrong_model_hash','wrong_processing','unreviewed','missing_cutoff','event_mask_latest','nonfinite'])
def test_strict_preview_abstention(fault):
    r,rows,s,p,k=preview_fixture()
    if fault=='14stocks':rows=rows[:14]
    if fault=='mixed_cutoff':rows[0]['cutoff']='2030-06-18'
    if fault=='future_retrieval':k['source_availability']=['2030-06-20T11:00:00Z']
    if fault=='wrong_model_hash':s['artifact_hash']='0'*64
    if fault=='wrong_processing':p['processing_version']='B45_SILENTLY_REUSED'
    if fault=='unreviewed':p['status']='PREPARED_NOT_APPROVED_INPUT_GATES_FAILED'
    if fault=='missing_cutoff':r=r.iloc[:-1]
    if fault=='event_mask_latest':r.iloc[-2:]=np.nan
    if fault=='nonfinite':r.iloc[-1]=np.nan
    with pytest.raises(ValueError):frozen_preview(r,rows,s,p,**k)

def test_cohort_ranking_ignores_outcomes_and_deterministic():
    rows=json.loads((ROOT/'outputs/b4_7/v1/eligibility_matrix.json').read_text());events=json.loads((ROOT/'outputs/b4_7/v1/corporate_actions.json').read_text())
    a=[r['symbol'] for r in rank(rows,events)];b=copy.deepcopy(rows)
    for r in b:r['future_profit']=1e30;r['ridge_score']=-100
    assert a==[r['symbol'] for r in rank(b[::-1],events)]
    plan=json.loads((OUT/'evidence_plan.json').read_text());assert a[:24]==plan['primary_cohort']

def test_real_review_preserves_b47_and_no_inference_claim():
    d=evidence();assert d['counts']['current_completed']==36 and d['counts']['fully_qualified']==0
    assert d['counts']['official_full_new_dividends']==16 and d['counts']['official_missing_provider_events']==1
    assert d['counts']['numerical_frozen_features']==33 and d['recorder']=='OFF' and d['preview']['scores'] is None
    assert d['genuine_predictions']==d['genuine_outcomes']==0
    a=json.loads((OUT/'corporate_action_reconciliation.json').read_text());assert any(e['symbol']=='BAJAJ-AUTO' and e['event_type']=='BuyBack' for e in a)

@pytest.mark.parametrize('fault',['projection','processing','source','activation','prediction'])
def test_readonly_api_fails_closed(tmp_path,fault):
    d=evidence();m=json.loads((OUT/'public_manifest.json').read_text())
    if fault=='processing':d['processing_version']='BAD'
    if fault=='source':d['source_hashes']={'outputs/missing':'0'*64}
    if fault=='activation':d['recorder']='ON'
    if fault=='prediction':d['preview']['scores']={'S0':.5}
    p=tmp_path/'public_evidence.json';p.write_text(json.dumps(d));m['sha256']='0'*64 if fault=='projection' else digest(p);(tmp_path/'public_manifest.json').write_text(json.dumps(m))
    with pytest.raises(HTTPException):evidence(tmp_path)

def test_api_research_account_isolation_and_readonly(tmp_path):
    with TestClient(create_app(tmp_path/'fresh-test.sqlite3',provider_settings=Settings())) as c:
        assert c.get('/api/v1/research/qualification').status_code==200
        for method in ['post','put','patch','delete']:assert getattr(c,method)('/api/v1/research/qualification').status_code in (403,405)
        assert c.get('/api/v2/activity').json()['orders']==[]
