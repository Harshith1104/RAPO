"""AX1 math/qualification tests;synthetic fits only,no account or recorder calls."""
import copy
import json
from dataclasses import replace
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from research.rama_x_ax1.integrity import ROOT,OUT,digest,read,canonical,preservation,write_json
from research.rama_x_ax1.qualification import available_before,sector_at,require_inputs,verify_sources
from research.rama_x_ax1.research import (sector_block,volume_block,ablation_columns,baseline_panel,fit_linear,
    frozen_predict,compact_nonlinear,chronological_oof,OOFResult,fit_reliability,reliability_weights,
    expert_interactions,filter_gaussian,paired_ic,block_uncertainty,holm,scenario_cost)
from research.rama_x_ax1.run import validate_spec,execution_gate
from research.rama_rank.core import FEATURES


def evidence():
    return dict(scope='SYNTHETIC_TEST_ONLY',**{k:True for k in [
        'source_hashes_verified','price_basis_supported','identity_scope_supported','actions_complete',
        'action_publication_supported','bar_availability_supported','calendar_completion_supported',
        'historical_sector_supported','volume_units_supported','volume_availability_supported']})


def panel(n=280,assets=16):
    rng=np.random.default_rng(13)
    return pd.DataFrame(rng.normal(.0002,.005,(n,assets)),index=pd.bdate_range('2020-01-01',periods=n),columns=[f'S{i:02}' for i in range(assets)])


@pytest.mark.parametrize('field',['source_hashes_verified','price_basis_supported','identity_scope_supported','actions_complete','action_publication_supported','bar_availability_supported','calendar_completion_supported','historical_sector_supported','volume_units_supported','volume_availability_supported'])
def test_missing_evidence_cannot_be_overridden_by_structural_prices(field):
    e=evidence();e[field]=False
    with pytest.raises(PermissionError):require_inputs(e,sector=True,volume=True)


@pytest.mark.parametrize('observed,completed,cutoff,expected',[
    ('2023-06-15T16:50:00+05:30','2023-06-15T16:45:00+05:30','2023-06-16T09:15:00+05:30',True),
    ('2023-06-15T11:20:00Z','2023-06-15T16:45:00+05:30','2023-06-16T09:15:00+05:30',True),
    ('2023-06-16T09:15:00+05:30','2023-06-15T16:45:00+05:30','2023-06-16T09:15:00+05:30',False),
    ('2023-06-15T16:40:00+05:30','2023-06-15T16:45:00+05:30','2023-06-16T09:15:00+05:30',False),
    (None,'2023-06-15T16:45:00+05:30','2023-06-16T09:15:00+05:30',False)])
def test_exact_publication_and_completed_session_cutoff(observed,completed,cutoff,expected):
    assert available_before(observed,completed,cutoff)==expected


def test_naive_timestamp_is_not_a_publication_evidence_convention():
    with pytest.raises(ValueError):available_before('2023-06-15T16:50:00','2023-06-15T16:45:00+05:30','2023-06-16T09:15:00+05:30')


def sector_records():
    return pd.DataFrame([dict(symbol='S00',sector='A',effective_from='2023-01-01',effective_to='2023-12-31',
        available_at='2022-12-30T10:00:00+05:30',source_sha256='a'*64)])


def test_sector_assignment_effective_and_publication_dates():
    r=sector_records();assert sector_at(r,'S00','2023-06-15','2023-06-16T09:00:00+05:30')=='A'
    assert sector_at(r,'S00','2021-06-15','2021-06-16T09:00:00+05:30') is None
    r.loc[0,'available_at']='2026-01-01T00:00:00Z'
    assert sector_at(r,'S00','2023-06-15','2023-06-16T09:00:00+05:30') is None


def test_conflicting_sector_versions_and_unbound_current_labels_reject():
    r=sector_records();assert sector_at(pd.concat([r,r]),'S00','2023-06-15','2023-06-16T09:00:00+05:30') is None
    r.loc[0,'source_sha256']='z'*64
    assert sector_at(r,'S00','2023-06-15','2023-06-16T09:00:00+05:30') is None
    with pytest.raises(ValueError):sector_at(pd.DataFrame([dict(symbol='S00',sector='CURRENT_A')]),'S00','2023-06-15','2023-06-16T09:00:00+05:30')


def test_sector_features_use_own_group_and_only_prior_completed_data():
    r=panel();groups=pd.DataFrame('A',index=r.index,columns=r.columns);groups.iloc[:,8:]='B'
    original=sector_block(r,groups);changed=r.copy();changed.iloc[201:]=.2;after=sector_block(changed,groups)
    for k in original:pd.testing.assert_frame_equal(original[k].iloc[:202],after[k].iloc[:202])
    other=r.copy();other.iloc[:,8:]=.1;b=sector_block(other,groups)
    pd.testing.assert_frame_equal(original['sector_relative_momentum20'].iloc[:,:8],b['sector_relative_momentum20'].iloc[:,:8])


def test_missing_sector_or_insufficient_peers_never_filled_with_market():
    r=panel(80,4);groups=pd.DataFrame('A',index=r.index,columns=r.columns);groups.iloc[:,:2]='B'
    assert sector_block(r,groups)['sector_relative_momentum20'].isna().all().all()
    groups.iloc[0,0]=None
    with pytest.raises(PermissionError):sector_block(r,groups)


def test_volume_baseline_excludes_current_and_future_values():
    r=panel(80);v=pd.DataFrame(100,index=r.index,columns=r.columns);ok=v.notna()
    v.iloc[40,0]=10000;f=volume_block(v,r,ok)
    assert f['volume_surprise20'].iloc[41,0]==pytest.approx(np.log(100))
    assert f['volume_surprise20'].iloc[40,0]==pytest.approx(0)
    changed=v.copy();changed.iloc[50:]=999999;future=volume_block(changed,r,ok)
    pd.testing.assert_frame_equal(f['volume_surprise20'].iloc[:51],future['volume_surprise20'].iloc[:51])


@pytest.mark.parametrize('bad',[0,-1,100.5,np.nan])
def test_volume_missing_or_bad_units_invalidate_complete_window(bad):
    r=panel(80);v=pd.DataFrame(100.,index=r.index,columns=r.columns);ok=v.notna();v.iloc[40,0]=bad
    f=volume_block(v,r,ok)['volume_surprise20']
    assert f.iloc[41:62,0].isna().all() and pd.notna(f.iloc[62,0])


def test_dividend_or_split_unit_transition_resets_volume_normalization():
    r=panel(80);v=pd.DataFrame(100,index=r.index,columns=r.columns);ok=v.notna();ok.iloc[40:42,0]=False
    f=volume_block(v,r,ok)['volume_surprise20'];assert f.iloc[41:63,0].isna().all()
    assert pd.notna(f.iloc[63,0])
    ok=ok.astype(object);ok.iloc[40,0]=None
    with pytest.raises(PermissionError):volume_block(v,r,ok)


@pytest.mark.parametrize('value',['False','UNKNOWN',1,0])
def test_string_or_integer_compatibility_flags_cannot_authorize_volume(value):
    r=panel(40);v=pd.DataFrame(100,index=r.index,columns=r.columns)
    compatible=pd.DataFrame(value,index=r.index,columns=r.columns)
    with pytest.raises(PermissionError,match='BOOLEAN'):volume_block(v,r,compatible)


def test_corporate_action_correction_changes_source_binding_not_old_knowledge(tmp_path):
    p=tmp_path/'actions.json';p.write_text(json.dumps(dict(events=[dict(type='Dividend',ex_date='2023-06-01')])))
    binding={str(p):digest(p)};assert verify_sources(binding)
    p.write_text(json.dumps(dict(events=[],coverage_complete=False)))
    with pytest.raises(ValueError,match='NEW_VERSION'):verify_sources(binding)


def test_all_real_data_gates_block_before_any_fit(monkeypatch):
    import research.rama_x_ax1.research as module
    monkeypatch.setattr(module,'Ridge',lambda *a,**k:(_ for _ in ()).throw(AssertionError('UNQUALIFIED_FIT_REACHED')))
    audit=read(OUT/'data_audit.json');assert all(not q['fit_allowed'] for q in execution_gate(audit).values())
    r=panel()
    with pytest.raises(PermissionError):baseline_panel(r,audit['evidence'])
    with pytest.raises(PermissionError):fit_linear(r.to_numpy(),np.zeros(len(r)),r.index,r.index,before='2030-01-01',evidence=audit['evidence'])


def test_training_label_purge_and_future_preprocessing_invariance():
    rng=np.random.default_rng(5);n=230;dates=pd.bdate_range('2020-01-01',periods=n+20);x=rng.normal(size=(n,3));x[:10,1]=np.nan
    y=rng.normal(size=n);end=dates[19:n+19];before=dates[180]
    a,diag=fit_linear(x,y,dates[:n],end,before=before,evidence=evidence())
    changed=x.copy();changed[161:]=np.inf;yy=y.copy();yy[161:]=100000
    b,_=fit_linear(changed,yy,dates[:n],end,before=before,evidence=evidence())
    np.testing.assert_allclose(a.predict(x[:150]),b.predict(x[:150]));assert diag['maximum_label_end']<str(before.date())
    assert diag['training_dates']==161 and diag['intercept_penalized'] is False


def test_stock_rows_do_not_substitute_for126distinct_training_dates():
    dates=pd.DatetimeIndex(np.repeat(pd.date_range('2020-01-01',periods=100),20))
    with pytest.raises(ValueError,match='DISTINCT'):fit_linear(np.ones((2000,2)),np.ones(2000),dates,dates,before='2021-01-01',evidence=evidence())


def test_eligible_features_do_not_depend_on_future_label_presence():
    r=panel();a=baseline_panel(r,evidence());altered=r.copy();altered.iloc[220:230,0]=np.nan;b=baseline_panel(altered,evidence())
    pd.testing.assert_series_equal(a['eligible'].iloc[210],b['eligible'].iloc[210])
    for k in a['features']:pd.testing.assert_series_equal(a['features'][k].iloc[210],b['features'][k].iloc[210])


def test_AX1_declared190close_warmup_is_not_silently_replaced_by126rows():
    r=panel();value=baseline_panel(r,evidence())
    assert not value['eligible'].iloc[:190].any().any() and value['eligible'].iloc[190].all()
    assert all(frame.iloc[:190].isna().all().all() for frame in value['features'].values())


def test_feature_ablations_change_only_declared_information_blocks():
    r=panel();b=baseline_panel(r,evidence());sectors=pd.DataFrame('A',index=r.index,columns=r.columns)
    s=sector_block(r,sectors);v=volume_block(pd.DataFrame(100,index=r.index,columns=r.columns),r,r.notna())
    cols=ablation_columns(b['features'],s,v)
    assert len(cols['B2'])==15 and len(cols['C1'])==18 and len(cols['C_VOLUME_ONLY'])==17 and len(cols['C2'])==20
    assert cols['C2'][:15]==FEATURES and set(cols['C2'])==set(cols['C1'])|set(cols['C_VOLUME_ONLY'])


def test_frozen_reference_no_refit_and_exact_repeatability():
    spec=read(ROOT/'outputs/b4_5/v1/snapshots/final-v1/frozen_experiment_manifest_v2.json')['payload'];h=digest(ROOT/'outputs/b4_3/v2/models/ridge_2023.json')
    x=np.zeros((16,15));x[0,1]=np.nan
    a=frozen_predict(x,spec,spec['artifact_hash']);b=frozen_predict(x,spec,spec['artifact_hash'])
    np.testing.assert_array_equal(a,b);assert digest(ROOT/'outputs/b4_3/v2/models/ridge_2023.json')==h
    with pytest.raises(ValueError):frozen_predict(x,spec,'0'*64)


def test_nonlinear_model_is_not_trained_when_effective_sample_is_small():
    with pytest.raises(PermissionError,match='SAMPLE_GATE'):compact_nonlinear(np.ones((10000,2)),np.ones(10000),qualified_dates=100,nonoverlap_dates=5,evidence=evidence())


@pytest.fixture(scope='module')
def oof_case():
    rng=np.random.default_rng(44);n=420;dates=pd.bdate_range('2020-01-01',periods=n+20)
    x=rng.normal(size=(n,2));y=.2*x[:,0]+rng.normal(scale=.05,size=n);end=dates[19:n+19]
    items=[chronological_oof(x[:,[j]],y,dates[:n],end,evidence()) for j in range(2)]
    return x,y,dates,end,items


def test_chronological_OOF_errors_have_purged_training_proofs(oof_case):
    x,y,dates,end,items=oof_case
    for item in items:
        valid=np.isfinite(item.predictions)
        assert valid.any() and (item.training_label_end[valid]<dates[:len(y)][valid]).all()
        assert all(q['maximum_label_end']<q['first_forecast'] for q in item.folds)


def test_reliability_uses_proven_OOF_errors_and_unpenalized_intercept(oof_case):
    x,y,dates,end,items=oof_case;models,diag=fit_reliability(items,y,x,dates[:len(y)],end,before=dates[400],evidence=evidence())
    weights=reliability_weights(models,x[-10:]);assert np.isfinite(weights).all() and (weights>=0).all()
    np.testing.assert_allclose(weights.sum(axis=1),1);assert diag['intercept_penalized'] is False and diag['error_dates']>=126
    with pytest.raises(ValueError,match='PROOF_REQUIRED'):fit_reliability(np.zeros((len(y),2)),y,x,dates[:len(y)],end,before=dates[400],evidence=evidence())
    bad=replace(items[0],training_label_end=dates[:len(y)])
    with pytest.raises(ValueError,match='IN_SAMPLE'):fit_reliability([bad,items[1]],y,x,dates[:len(y)],end,before=dates[400],evidence=evidence())


def test_reliability_parameter_fit_does_not_use_future_errors(oof_case):
    x,y,dates,end,items=oof_case
    a,_=fit_reliability(items,y,x,dates[:len(y)],end,before=dates[400],evidence=evidence())
    yy=y.copy();yy[381:]=99999;b,_=fit_reliability(items,yy,x,dates[:len(y)],end,before=dates[400],evidence=evidence())
    np.testing.assert_allclose(reliability_weights(a,x[:5]),reliability_weights(b,x[:5]))


def test_causal_hmm_filter_ignores_future_and_marginalizes_missing_emissions():
    rng=np.random.default_rng(2);x=rng.normal(size=(80,3));x[10]=np.nan
    means=np.array([[-1.,0,0],[1.,0,0]]);v=np.ones((2,3));a=np.array([[.9,.1],[.2,.8]])
    p=filter_gaussian(x,means,v,a,[.5,.5]);changed=x.copy();changed[50:]=1000;q=filter_gaussian(changed,means,v,a,[.5,.5])
    np.testing.assert_allclose(p[:50],q[:50]);np.testing.assert_allclose(p.sum(axis=1),1)
    np.testing.assert_allclose(p[10],p[9]@a)


@pytest.mark.parametrize('probabilities',[np.array([[.5,.6]]*10),np.array([[-.1,1.1]]*10),np.array([[np.nan,np.nan]]*10)])
def test_invalid_regime_probabilities_rejected(probabilities):
    with pytest.raises(ValueError):expert_interactions(np.ones((10,16,2)),np.ones((10,2)),probabilities)


def test_smoothed_states_forbidden_and_stock_specific_interactions_present():
    s=np.arange(10*16*2,dtype=float).reshape(10,16,2);c=np.ones((10,2));p=np.tile([.3,.7],(10,1))
    with pytest.raises(PermissionError):expert_interactions(s,c,p,state_kind='SMOOTHED')
    result=expert_interactions(s,c,p);assert result.shape==(10,16,8)
    assert not np.array_equal(result[0,0,-2:],result[0,1,-2:])


def test_common_positive_gate_cannot_manufacture_ranking_improvement():
    r=panel(10);p=r.mul(pd.Series(np.linspace(.1,1,10),index=r.index),axis=0)
    pd.testing.assert_frame_equal(r.rank(axis=1),p.rank(axis=1))


def test_matched_benchmark_predictions_and_missing_outcomes():
    r=panel(150);a=r.rank(axis=1);b=-a;y=r.copy();y.iloc[0,:2]=np.nan
    q=paired_ic(a,b,y);assert pd.isna(q.iloc[0].delta_ic) and q.iloc[1].delta_ic<0
    b.iloc[1,0]=np.nan
    with pytest.raises(ValueError,match='OMISSION'):paired_ic(a,b,y)
    with pytest.raises(ValueError):paired_ic(a,a,y.iloc[:,1:])


def test_block_uncertainty_retains_calendar_gaps_and_repeats_exactly():
    x=np.random.default_rng(20).normal(.001,.01,260);x[::17]=np.nan
    a=block_uncertainty(x,repetitions=100);b=block_uncertainty(x,repetitions=100)
    assert a==b and a['scheduled_dates']==260 and a['scored_dates']==np.isfinite(x).sum()
    assert a['nonoverlap_prescheduled_dates']==np.isfinite(x[::20]).sum()
    assert 0<a['p_two_sided']<=1
    with pytest.raises(ValueError):block_uncertainty(x[:100],repetitions=100)


def test_holm_corrects_the_whole_registered_family():
    np.testing.assert_allclose(holm([.01,.04,.03]),[.03,.06,.06])
    with pytest.raises(ValueError):holm([.01,np.nan])


def test_transaction_cost_arithmetic_counts_actual_traded_notional_once():
    assert scenario_cost(.2,1,1,1)==pytest.approx(.00006)
    assert scenario_cost(0,100,100,100)==0
    with pytest.raises(ValueError):scenario_cost(.1,-1,2,3)


def test_registry_input_hashes_and_namespace_isolation(tmp_path):
    spec=validate_spec();registry=read(OUT/'experiment_registry.json');freeze=read(OUT/'protocol_freeze_receipt.json')
    assert canonical(spec)==freeze['protocol_hash'] and all(q['fit_count']==0 for q in registry['entries'])
    with pytest.raises(PermissionError):write_json(tmp_path/'not_ax1.json',dict(approval=True))
    with pytest.raises(FileExistsError):write_json(OUT/'research_protocol.json',spec)


def test_all_protected_research_models_accounts_and_ledger_preserved():
    result=preservation();assert result['ledger_unchanged'] and not result['protected']['mismatches']
    assert result['ledger']['predictions']==result['ledger']['outcomes']==0
