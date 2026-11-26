"""Scoped real-evidence replay and synthetic adversarial checks; no new signal."""
import copy,json
from dataclasses import replace
from datetime import datetime
import numpy as np
import pandas as pd
import pytest
from research.rama_live_cutoff_extension.v1.audit import (OUT,ROOT,BROWSER,extension_context,cohort_admission,
    infer_if_full,validate_action_scope,read)
from research.prospective_b45.ledger import sha
from research.rama_rank.core import inputs,FEATURES

@pytest.fixture(scope='module')
def real_context():
    ctx,histories,store,cohort=extension_context()
    ctx=replace(ctx,evaluated_at=datetime.fromisoformat(read(OUT/'current_ridge_result.json')['evaluated_at']))
    return ctx,histories,store,cohort

def test_all15_pass_admission_without_calling_inference(real_context,monkeypatch):
    def forbidden(*a,**k):raise AssertionError('REPLAY_MUST_NOT_GENERATE_A_NEW_SIGNAL')
    monkeypatch.setattr('research.qualification_b48.core.frozen_preview',forbidden)
    ctx,h,s,c=real_context;result=cohort_admission(ctx,h,s,c)
    assert result['eligible_count']==15 and set(result['eligible_symbols'])==set(c)
    assert result['current_signal_computed'] is False

@pytest.mark.parametrize('index',range(15))
def test_one_required_stock_failure_always_blocks_whole_cohort(real_context,monkeypatch,index):
    def forbidden(*a,**k):raise AssertionError('PARTIAL_COHORT_INFERENCE_FORBIDDEN')
    monkeypatch.setattr('research.qualification_b48.core.frozen_preview',forbidden)
    ctx,h,s,c=real_context;changed=list(h);changed[index]=replace(changed[index],identity=replace(changed[index].identity,end='2026-10-23'))
    result=infer_if_full(ctx,changed,s,c)
    assert result['status']=='BLOCKED_REQUIRED15_NOT_ALL_QUALIFIED' and result['scores'] is None

def test_score_replay_independent_saved_dot_product_and_feature_binding(real_context):
    ctx,h,s,c=real_context;result=read(OUT/'current_ridge_result.json');assets=result['eligible_symbols']
    pos=list(ctx.sessions).index(ctx.signal_session);window=ctx.sessions[pos-190:pos]
    by={x.symbol:x for x in h}
    returns=pd.DataFrame({name:by[name].returns for name in assets}).reindex(pd.to_datetime(list(window)+[ctx.signal_session]));returns.iloc[0]=np.nan
    x,_=inputs(returns);matrix=np.array([[x[n].iloc[-1][name] for n in FEATURES] for name in assets])
    assert sha(dict(assets=assets,matrix=matrix.tolist()))==result['feature_input_hash']
    stored=pd.read_csv(OUT/'ADMITTED_FEATURES.csv',index_col='symbol',float_precision='round_trip')
    np.testing.assert_array_equal(stored.loc[assets,FEATURES].to_numpy(),matrix)
    a=ctx.spec['artifact'];expected=((matrix-a['scale_mean'])/a['scale'])@np.array(a['coef'])+a['intercept']
    np.testing.assert_array_equal(expected,np.array([result['scores'][name] for name in assets]))

def test_source_histories_exact_stable_and_official_units():
    stable=read(OUT/'stable_history_cohort.json');assert len(stable)==15
    assert all(r['same_full_normalized_OHLCV'] and r['gap_seconds']>=2 and r['sessions']==195 and r['exact_session_coverage'] for r in stable)
    overlaps=read(OUT/'source_overlap_reconciliation.json')
    assert len(overlaps)==2850 and all(r['exact_match'] for r in overlaps)
    review=read(OUT/'scope_extension_review.json');assert all(r['supported'] and all(r['facts'].values()) for r in review['rows'])
    assert all(r['official_ohlcv']['volume']==r['provider_ohlcv']['volume'] for r in review['rows'])

@pytest.mark.parametrize('case',['range','company','purpose','truncated','origin'])
def test_official_scope_refuses_filter_or_truncation_changes(case):
    snapshot=copy.deepcopy(read(BROWSER/'actions_extension_scope.json'))
    rows=read(OUT/'official_parsed.json')['action_rows']
    if case=='range':
        next(x for x in snapshot['visible_controls'] if 'EQtoCA' in x['html'])['value']='23-10-2026'
    if case=='company':next(x for x in snapshot['visible_controls'] if 'EQcompanyWrap' in x['html'])['value']='INFY'
    if case=='purpose':next(x for x in snapshot['visible_controls'] if 'CorporateActionsEqtyPLbl' in x['html'])['value']='Dividend'
    if case=='truncated':rows=rows[:-1]
    if case=='origin':snapshot['url']='https://example.com/not-official'
    with pytest.raises(ValueError):validate_action_scope(snapshot,rows)

def test_raw_normalization_and_snapshot_content_bound(real_context):
    ctx,h,s,c=real_context
    path='outputs/rama_live_cutoff_extension/v1/cohort_snapshots.json'
    assert path in s.pins
    assert all(x.content_sha256 for history in h for x in history.closes)

def test_top10_is_ranked_shadow_target_with_cash_no_execution():
    result=read(OUT/'current_ridge_result.json');rank=read(OUT/'shadow_ranking.json');target=read(OUT/'top10_shadow_target.json')
    names=sorted(result['scores'],key=lambda s:(-result['scores'][s],s))
    assert [r['symbol'] for r in rank['rows']]==names
    assert all(target['weights'][s]==(.09 if i<10 else 0) for i,s in enumerate(names))
    assert abs(sum(target['weights'].values())-1)<1e-12 and target['weights']['CASH']==.1
    assert target['orders_enabled'] is target['executed'] is target['account_read'] is False
    assert result['genuine_ledger_written'] is False and result['orders_executed']==0

def test_no_unattended_collection_and_exact_bounded_requests():
    run=read(OUT/'provider_summary.json')
    assert run['requests']==42 and run['new_candle_observations']==5460 and run['stop_reason'] is None
    assert len(run['completed_symbols'])==14
    for p in (OUT/'requests').glob('*.json'):
        text=p.read_text().lower();assert not any(s in text for s in ['bearer ','access_token','authorization'])
