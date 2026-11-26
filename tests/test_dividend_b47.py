"""Independent financial examples, frozen semantics, immutable real evidence."""
import copy,json
from decimal import Decimal
import numpy as np
import pandas as pd
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from research.dividend_b47.policy import scoped_reasons,interval_return,feature_basis_classification,RAW,TOTAL,ADJUSTED,UNKNOWN,INCOMPATIBLE,RECONCILE
from research.dividend_b47.checkpoint import OUT
from research.nse_direct_a35.data import screen_symbol
from research.rama_rank.core import inputs,FEATURES
from research.nse_data_recovery.controls import digest
from paper_trading.dividend_api import evidence,create_app
from paper_trading.b3_config import Settings

class Chain:
    def latest(self,kind,key,as_of):
        if kind=='IDENTITY':return {'payload':dict(compatible_history=True,reorganization=False,active=True,effective_from='2026-01-01',effective_to='2026-12-31')}
        return {'payload':dict(coverage_complete=True,coverage_evidence='synthetic independent fixture',coverage_start='2026-01-01',coverage_end='2026-12-31',price_basis='UNADJUSTED_CONSISTENT_PRICE_RETURN',events=[dict(event_type='Dividend',ex_date='2026-06-19',ordinary=True,verified_ex_date=True,amount=13.)])}

def test_ordinary_dividend_does_not_reject_entire_verified_raw_window():
    reasons=scoped_reasons(Chain(),'NSE_EQ|INE040A01034','2026-04-01','2026-10-22','2026-10-23T17:00:00Z')
    assert 'ACTION_INTERVAL_EXCLUDED' not in reasons

def example(**changes):
    value=dict(previous_date='2030-06-18',current_date='2030-06-19',basis=RAW,identity_verified=True,endpoints_verified=True,coverage_verified=True,
        events=[dict(event_type='Dividend',ordinary=True,verified_ex_date=True,ex_date='2030-06-19',amount=5,amount_verified=True,entitlement_verified=True,currency='INR',units='INR_PER_UNADJUSTED_SHARE',source_ref='SYNTHETIC_INDEPENDENT_FIXTURE')])
    value.update(changes);return value

def test_independent_cash_dividend_financial_math():
    # A price drop100->95 and dividend5 is -5% price return, 0% gross total.
    p=interval_return(100,95,**example());t=interval_return(100,95,total=True,**example())
    assert p['value']==Decimal('-.05') and p['classification']==RAW and p['cash_added']==0
    assert t['value']==0 and t['classification']==TOTAL and t['cash_added']==5

def test_missing_amount_does_not_invalidate_known_raw_price_return():
    args=example();args['events'][0]['amount']=None;args['events'][0]['amount_verified']=False
    assert interval_return(100,95,**args)['value']==Decimal('-.05')
    with pytest.raises(ValueError):interval_return(100,95,total=True,**args)

@pytest.mark.parametrize('change',[dict(ex_date=None),dict(ex_date='2030-06-18'),dict(verified_ex_date=False),dict(currency='USD'),dict(units='PERCENT_FACE_VALUE'),dict(entitlement_verified=False),dict(amount_verified=False),dict(source_ref=None)])
def test_wrong_ex_date_or_unsupported_cash_entitlement_rejected(change):
    a=example();a['events'][0].update(change)
    with pytest.raises(ValueError):interval_return(100,95,total=True,**a)

@pytest.mark.parametrize('basis',[ADJUSTED,TOTAL,UNKNOWN])
def test_already_adjusted_and_unknown_basis_never_double_adjusted(basis):
    with pytest.raises(ValueError):interval_return(100,100,total=True,**example(basis=basis))

@pytest.mark.parametrize('kind',['Split','Bonus','Rights','Demerger','Merger','SpecialDividend'])
def test_complex_event_with_dividend_not_simplified(kind):
    a=example();a['events'].append(dict(event_type=kind,ordinary=False,verified_ex_date=True,ex_date='2030-06-19'))
    with pytest.raises(ValueError):interval_return(100,95,**a)
    with pytest.raises(ValueError):interval_return(100,95,total=True,**a)

@pytest.mark.parametrize('missing',['identity_verified','endpoints_verified','coverage_verified'])
def test_unknown_identity_endpoints_and_empty_event_coverage_fail_closed(missing):
    with pytest.raises(ValueError):interval_return(100,101,**example(**{missing:False},events=[]))

@pytest.mark.parametrize('price',[0,-10,float('nan'),float('inf')])
def test_invalid_prices_rejected(price):
    with pytest.raises(ValueError):interval_return(price,95,**example())

def test_versioned_policy_keeps_identity_coverage_and_complex_gates():
    class Missing(Chain):
        def latest(self,kind,key,as_of):
            a=super().latest(kind,key,as_of)
            if kind=='IDENTITY':a['payload']['compatible_history']=False
            else:a['payload']['coverage_complete']=False;a['payload']['events'][0]['ordinary']=False
            return a
    r=scoped_reasons(Missing(),'key','2026-04-01','2026-10-22','2026-10-23T17:00:00Z')
    assert r==['ACTION_OR_UNIT_COVERAGE_UNSUPPORTED',RECONCILE,'IDENTITY_CHAIN_UNSUPPORTED']

def test_complex_invalidity_is_window_local_not_permanent():
    class Old(Chain):
        def latest(self,kind,key,as_of):
            a=super().latest(kind,key,as_of)
            if kind=='ACTIONS':a['payload']['events']=[dict(event_type='Split',ex_date='2026-01-14')]
            return a
    assert scoped_reasons(Old(),'key','2026-04-01','2026-10-22','2026-10-23T17:00:00Z')==[]

@pytest.mark.parametrize('basis,masked,expected',[(RAW,True,RAW),(RAW,False,INCOMPATIBLE),(ADJUSTED,True,INCOMPATIBLE),(TOTAL,True,INCOMPATIBLE),(UNKNOWN,True,UNKNOWN)])
def test_training_inference_semantic_mismatch(basis,masked,expected):
    assert feature_basis_classification(basis,event_screened=masked)==expected

def test_frozen126_valid_in189_not126_consecutive_and_causal_shift():
    idx=pd.bdate_range('2030-01-01',periods=191);i=np.arange(190)
    r=pd.DataFrame({f'S{j}':.003*np.sin(i*.3+j)+.0002 for j in range(15)},index=idx[:-1])
    # Old ordinary event breaks the clean tail but not126 observations in189.
    r.iloc[90:92]=np.nan;r=r.reindex(idx)
    x,e=inputs(r);assert e.iloc[-1].all() and all(v.iloc[-1].notna().all() for v in x.values())
    altered=r.copy();altered.iloc[-1]=.75;z,_=inputs(altered)
    for n in FEATURES:assert x[n].iloc[-1].equals(z[n].iloc[-1])

def test_exact_original_event_mask_not_total_return_conversion():
    idx=pd.bdate_range('2030-01-01',periods=190);p=100*np.exp(np.sin(np.arange(190))*.01)
    d=pd.DataFrame(dict(open=p,high=p+1,low=p-1,close=p,volume=100,isin='INE040A01034',prev_close=np.nan),index=idx)
    a=pd.DataFrame(dict(ex_date=[idx[80]]));r,f=screen_symbol(d,a,idx)
    assert pd.isna(r.iloc[80]) and pd.isna(r.iloc[81]) and pd.notna(r.iloc[82])
    assert r.iloc[82]==pytest.approx(p[82]/p[81]-1)

def test_actual40_audit_and_frozen_preservation():
    d=evidence();assert d['counts']['candles']==7920 and len(d['rows'])==40
    assert d['counts']['valid126_in189']==40 and d['counts']['numeric_screened_features']==34
    assert d['counts']['fully_qualified']==0 and d['counts']['current_cutoff']==0
    assert not any(r['dividend_amounts_missing'] for r in d['rows'])
    t=json.loads((OUT/'training_basis.json').read_text());assert t['saved36_exact_match'] and not t['independent_whole_training_basis_verified']
    assert all(r['mask_mismatches']==0 and r['max_abs_return_difference']<1e-12 for r in t['reconstruction'])
    assert d['recorder']=='OFF' and d['genuine_predictions']==0 and d['preview']['prediction'] is None

@pytest.mark.parametrize('fault',['schema','hash','source','recorder','qualified','pnl','prediction'])
def test_api_fails_closed_for_changed_evidence(tmp_path,fault):
    d=evidence();m=json.loads((OUT/'public_manifest.json').read_text())
    if fault=='schema':d['schema_version']='BAD'
    if fault=='source':d['source_hashes']={'outputs/nonexistent':'0'*64}
    if fault=='recorder':d['recorder']='ON'
    if fault=='qualified':d['rows'][0]['final_eligible']=True
    if fault=='pnl':d['pnl']=1
    if fault=='prediction':d['preview']['prediction']=[.5]
    p=tmp_path/'public_evidence.json';p.write_text(json.dumps(d));m['sha256']='0'*64 if fault=='hash' else digest(p);(tmp_path/'public_manifest.json').write_text(json.dumps(m))
    with pytest.raises(HTTPException):evidence(tmp_path)

def test_readonly_api_and_no_silent_orders(tmp_path):
    with TestClient(create_app(tmp_path/'b47-test.sqlite3',provider_settings=Settings())) as c:
        assert c.get('/api/v1/research/dividends').status_code==200
        for method in ('post','put','patch','delete'):assert getattr(c,method)('/api/v1/research/dividends').status_code in (403,405)
        assert c.get('/api/v2/activity').json()['orders']==[]
        a=c.options('/api/v1/research/dividends',headers={'Origin':'https://untrusted.invalid','Access-Control-Request-Method':'GET'})
        assert 'access-control-allow-origin' not in a.headers
