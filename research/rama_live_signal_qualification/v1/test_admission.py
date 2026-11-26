"""Synthetic admission tests; positive fixture scores are not market signals."""
import copy,hashlib,json
from dataclasses import replace
from datetime import datetime,timezone,timedelta
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from paper_trading.qualified_rank_history import *
from paper_trading.b3_config import ROOT

AT=datetime(2026,10,31,8,tzinfo=timezone.utc)
@pytest.fixture
def fixture(tmp_path):
    raw=(ROOT/'outputs/b4_3/v2/models/ridge_2023.json').read_bytes()
    frozen=json.loads((ROOT/'outputs/b4_5/v1/frozen_experiment_manifest_v2.json').read_text())
    spec=copy.deepcopy(frozen['payload']);pins={}
    def ref(name,body,observed='2026-10-31T06:00:00+00:00'):
        path=tmp_path/name;path.write_bytes(body);h=hashlib.sha256(body).hexdigest();pins[name]=h
        return EvidenceRef(name,h,observed)
    model=ref('ridge.json',raw,'2026-10-01T00:00:00+00:00')
    code=ref('processing.txt',b'SYNTHETIC SOFTWARE FIXTURE ONLY','2026-10-01T00:00:00+00:00')
    spec['code_hashes']={str(tmp_path/'processing.txt'):code.sha256}
    freeze=ref('freeze.json',json.dumps(dict(payload=spec)).encode(),'2026-10-01T00:00:00+00:00')
    evidence=ref('source.txt',b'SYNTHETIC BAR/IDENTITY/ACTION/BASIS/PERMISSION TEST EVIDENCE')
    calendar=ref('calendar.txt',b'SYNTHETIC ADMITTED SESSION CLOCK')
    dates=list(pd.bdate_range(end='2026-10-30',periods=190).strftime('%Y-%m-%d'))+['2026-11-02']
    ctx=AdmissionContext(AT,'2026-10-30','2026-11-02',tuple(dates),'2026-10-30T15:30:00+05:30',
        '2026-11-02T09:15:00+05:30',calendar,spec,model,freeze,(code,))
    histories=[];rng=np.random.default_rng(711)
    for symbol,key in list(spec['universe'].items())[:15]:
        prices=100*np.exp(np.cumsum(rng.normal(0,.01,190)))
        idx=pd.to_datetime(dates[:-1]);r=pd.Series(prices,index=idx).pct_change(fill_method=None)
        closes=tuple(DailyObservation(d,key,float(price),'2026-10-31T06:00:00+00:00','a'*64) for d,price in zip(dates,prices))
        first=closes[-1];second=replace(first,available_at='2026-10-31T06:00:03+00:00')
        isin=key.split('|')[1]
        identity=ScopeReview(dates[0],ctx.cutoff,True,(evidence,),isin=isin)
        basis=ScopeReview(dates[0],ctx.cutoff,True,(evidence,),basis='UNADJUSTED_CONSISTENT_PRICE_RETURN')
        actions=ScopeReview(dates[0],ctx.cutoff,True,(evidence,))
        histories.append(StockHistory(symbol,isin,key,r,closes,evidence.observed_at,evidence,identity,basis,actions,
            (evidence,),True,evidence,first,second))
    return ctx,histories,EvidenceStore(tmp_path,pins),tmp_path

def test_qualified_synthetic_path_uses_exact_frozen_model_without_fitting(fixture,monkeypatch):
    ctx,h,store,_=fixture
    def prohibited(*a,**k):raise AssertionError('NO_FIT_ALLOWED')
    monkeypatch.setattr('sklearn.linear_model.Ridge.fit',prohibited)
    monkeypatch.setattr('sklearn.preprocessing.StandardScaler.fit',prohibited)
    result=QualifiedRankHistory(store).attempt(ctx,h)
    assert result['status']=='SHADOW_READY' and len(result['scores'])==15
    assert result['orders_executed']==0 and not result['genuine_ledger_written']
    assert result==QualifiedRankHistory(store).attempt(ctx,h)

@pytest.mark.parametrize('kind',['identity','price_basis','actions'])
def test_old_preview_scope_cannot_qualify_current_window(fixture,kind):
    ctx,h,store,_=fixture
    h=[replace(x,**{kind:replace(getattr(x,kind),end='2026-10-23')}) for x in h]
    result=QualifiedRankHistory(store).attempt(ctx,h)
    assert result['status']=='BLOCKED' and result['eligible_count']==0 and result['scores'] is None

def test_fourteen_names_never_produce_a_signal(fixture):
    ctx,h,s,_=fixture;r=QualifiedRankHistory(s).attempt(ctx,h[:14])
    assert r['status']=='BLOCKED' and r['eligible_count']==14
    assert len(r['rows'])==36

@pytest.mark.parametrize('case',['identity_key','identity_age','permission','unstable','not_twice','future_bar',
    'unit_conflict','action_unknown','removed_mask','fake_return','few_returns','stale_cutoff_bar','future_availability','basis'])
def test_stock_level_refusals(fixture,case):
    ctx,h,s,_=fixture;x=h[0]
    if case=='identity_key':x=replace(x,instrument_key='NSE_EQ|WRONG')
    if case=='identity_age':x=replace(x,current_identity_at='2026-10-29T00:00:00+00:00')
    if case=='permission':x=replace(x,permission=False)
    if case=='unstable':x=replace(x,stable_second=replace(x.stable_second,content_sha256='b'*64))
    if case=='not_twice':x=replace(x,stable_second=None)
    if case=='future_bar':x=replace(x,closes=x.closes+(replace(x.closes[-1],session_date='2026-11-02'),))
    if case=='unit_conflict':x=replace(x,source_conflicts=('DIFFERING_OHLC',))
    if case=='action_unknown':x=replace(x,unresolved_actions=('UNKNOWN_EX_DATE',))
    if case=='removed_mask':x=replace(x,known_event_dates=(str(x.returns.index[-5].date()),))
    if case=='fake_return':
        r=x.returns.copy();r.iloc[-5]+=.001;x=replace(x,returns=r)
    if case=='few_returns':
        r=x.returns.copy();r.iloc[:70]=np.nan;x=replace(x,returns=r)
    if case=='stale_cutoff_bar':
        r=x.returns.copy();r.iloc[-1]=np.nan;x=replace(x,returns=r,closes=x.closes[:-1])
    if case=='future_availability':x=replace(x,closes=x.closes[:-1]+(replace(x.closes[-1],available_at='2026-11-01T00:00:00+00:00'),))
    if case=='basis':x=replace(x,price_basis=replace(x.price_basis,basis='ADJUSTED_UNKNOWN'))
    if case=='future_bar':
        with pytest.raises(ValueError,match='FUTURE'):QualifiedRankHistory(s).attempt(ctx,[x]+h[1:])
    else:
        result=QualifiedRankHistory(s).attempt(ctx,[x]+h[1:]);assert result['status']=='BLOCKED'
        assert result['rows'][0]['reasons']

def test_masked_nonconsecutive_history_allowed_without_future_filling(fixture):
    ctx,h,s,_=fixture
    x=h[0];r=x.returns.copy();date=str(r.index[50].date());r.iloc[50:52]=np.nan
    h[0]=replace(x,returns=r,known_event_dates=(date,))
    result=QualifiedRankHistory(s).attempt(ctx,h)
    assert result['status']=='SHADOW_READY' and result['rows'][0]['valid_returns']==187
    assert pd.isna(h[0].returns.iloc[50])

@pytest.mark.parametrize('case',['after_open','bad_adjacency','model_change','code_refs','calendar_future','content_tamper','duplicate_symbol'])
def test_global_admission_fail_closed(fixture,case):
    ctx,h,s,tmp=fixture
    if case=='after_open':ctx=replace(ctx,evaluated_at=datetime(2026,11,2,5,tzinfo=timezone.utc))
    if case=='bad_adjacency':ctx=replace(ctx,cutoff='2026-10-29')
    if case=='model_change':
        spec=copy.deepcopy(ctx.spec);spec['artifact']['coef'][0]+=.1;ctx=replace(ctx,spec=spec)
    if case=='code_refs':ctx=replace(ctx,code_refs=())
    if case=='calendar_future':ctx=replace(ctx,calendar_ref=replace(ctx.calendar_ref,observed_at='2026-11-01T00:00:00+00:00'))
    if case=='content_tamper':(tmp/'source.txt').write_bytes(b'CHANGED')
    if case=='duplicate_symbol':h=h+[h[0]]
    with pytest.raises(ValueError):QualifiedRankHistory(s).attempt(ctx,h)

def test_real_current_attempt_stays_blocked_and_never_runs_inference(monkeypatch):
    from research.rama_live_signal_qualification.v1.audit import build_context
    def prohibited(*a,**k):raise AssertionError('UNQUALIFIED_REAL_INFERENCE')
    monkeypatch.setattr('research.qualification_b48.core.frozen_preview',prohibited)
    ctx,h,s=build_context();result=QualifiedRankHistory(s).attempt(ctx,h)
    assert result['status']=='BLOCKED' and result['eligible_count']==0 and result['scores'] is None
    assert any('IDENTITY_INTERVAL_NOT_CURRENT' in r['reasons'] for r in result['rows'])

def test_actual_acquisition_scope_and_no_credential_values_logged():
    from research.rama_live_signal_qualification.v1.acquire import OUT
    a=json.loads((OUT/'acquisition_summary.json').read_text())
    assert a['logical_authenticated_requests']==3 and a['new_daily_candles_received']==390
    assert a['new_LTPC_observations']==0
    for p in (OUT/'requests').glob('*.json'):
        assert not any(s in p.read_text().lower() for s in ['authorization','bearer ','access_token'])
