"""Engineering tests. Only synthetic fixtures call model.fit()."""
import copy
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0,str(Path(__file__).parent))
import study as s


@pytest.fixture(scope='module')
def c():return s.config()


@pytest.fixture(scope='module')
def data():return pd.read_csv(s.SOURCE,keep_default_na=False)


@pytest.fixture(scope='module')
def events():return pd.read_csv(s.OUT/'event_unit_mapping.csv')


@pytest.fixture(scope='module')
def synthetic(c):
    rng=np.random.default_rng(409);idx=pd.bdate_range('2017-01-02',periods=1100)
    r=pd.DataFrame(rng.normal(.0001,.004,(len(idx),16)),index=idx,columns=c['pilot'])
    v=pd.DataFrame(rng.integers(100000,300000,(len(idx),16)),index=idx,columns=c['pilot'])
    return dict(returns=r,volume=v,compatible=pd.DataFrame(True,index=idx,columns=c['pilot']))


@pytest.fixture(scope='module')
def legacy():
    spec=importlib.util.spec_from_file_location('copied_recovery_tests',s.ROOT/'research/ax2_official_recovery/test_recovery.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    # Adapt only the test process to the intact main-repo v1 raw directory.
    # Do not repair or overwrite a sealed source/report path.
    m.m.DATA=s.ROOT/'research_data/rama_x_ax2_official_recovery/v1'
    return m


@pytest.mark.parametrize('day',s.import_recovery().GAPS)
def test_existing_recovery_archive_subset(legacy,day):
    legacy.test_all_real_archives_exact_keys_crc_values_and_identifiers(day)


@pytest.mark.parametrize('fault',('date','series','symbol','isin','negative_price','fractional_volume','header'))
def test_existing_recovery_rejects_corrupt_payload_subset(legacy,fault):
    legacy.test_valid_zip_with_invalid_pilot_payload_is_rejected(fault)


def test_exact_sessions_and_raw_integrity(data,c):
    idx=s.validate_panel(data,c)
    assert len(idx)==1733 and set(c['special_sessions'])<=set(data.session)


def test_duplicate_key_rejected(data,c):
    bad=data.copy();bad.iloc[1]=bad.iloc[0]
    with pytest.raises(ValueError,match='DUPLICATE'):s.validate_panel(bad,c)


def test_missing_actual_bar_rejected(data,c):
    with pytest.raises(ValueError,match='EXPECTED_ROWS'):s.validate_panel(data.iloc[1:].copy(),c)


def test_hdfc_provider_conflicts_are_not_nse_values():
    q=pd.read_csv(s.ROOT/'outputs/rama_x_ax2_official_recovery/v2/provider_reconciliation_18.csv')
    q=q[~q.exact_ohlcv_match]
    assert len(q)==6 and set(q.symbol)=={'HDFCBANK'}
    assert (q.provider_volume==2*q.official_volume).all()
    d=pd.read_csv(s.SOURCE)
    for r in q.itertuples():
        source=d[(d.symbol==r.symbol)&(d.session==r.session)].iloc[0]
        assert source.volume==r.official_volume and source.close==r.official_close


def test_dividend_not_implicitly_share_split_and_debentures_not_equity(events):
    assert not events[events.event_type=='dividend'].primary_exclude.any()
    deb=events[events.event_type=='debenture_distribution']
    assert len(deb)==2 and deb.documented_share_factor.isna().all() and deb.primary_exclude.all()
    assert not events.factor_applied.any()


def test_dated_split_boundaries_mask_exdate_and_next(data,events,c):
    m=s.masks(data,events,c)
    splits=pd.read_csv(s.ROOT/'outputs/rama_x_ax2_official_recovery/v2/split_identity_evidence.csv')
    for e in splits.itertuples():
        pos=m['returns'].index.get_loc(pd.Timestamp(e.ex_date))
        assert m['returns'].iloc[pos:pos+2][e.symbol].isna().all()
        assert not m['compatible'].iloc[pos:pos+2][e.symbol].any()


@pytest.mark.parametrize('lag',[1,2,5])
def test_exact_volume_lag_and_normalization(synthetic,c,lag):
    p=s.matrices(synthetic,c,lag);i=250;j=0
    expected=np.log(synthetic['volume'].iloc[i-lag,j])-np.median(np.log(synthetic['volume'].iloc[i-lag-20:i-lag,j]))
    assert p['volume'].iloc[i,j]==pytest.approx(expected)
    assert p['information_through'].iloc[i]==synthetic['returns'].index[i-lag]


def test_future_volume_and_returns_cannot_change_earlier_features(synthetic,c):
    p=s.matrices(synthetic,c,2);changed=copy.deepcopy(synthetic);cut=changed['returns'].index[800]
    changed['returns'].loc[cut:]=.05;changed['volume'].loc[cut:]=999999
    other=s.matrices(changed,c,2)
    for key in s.FEATURES:pd.testing.assert_frame_equal(p['base'][key].loc[:cut],other['base'][key].loc[:cut])
    pd.testing.assert_frame_equal(p['volume'].loc[:cut],other['volume'].loc[:cut])
    pd.testing.assert_frame_equal(p['eligible'].loc[:cut],other['eligible'].loc[:cut])


@pytest.mark.parametrize('fault',['missing','fractional','unit_break'])
def test_full21_volume_window_resets(synthetic,c,fault):
    a=copy.deepcopy(synthetic)
    if fault=='missing':a['volume']=a['volume'].astype(float);a['volume'].iloc[300,0]=np.nan
    elif fault=='fractional':a['volume']=a['volume'].astype(float);a['volume'].iloc[300,0]=1.5
    else:a['compatible'].iloc[300,0]=False
    p=s.matrices(a,c,2)
    assert p['volume'].iloc[302:323,0].isna().all()
    assert pd.notna(p['volume'].iloc[323,0])


def test_future_action_has_no_effect_on_prior_feature_intervals(data,events,c):
    baseline=s.masks(data,events,c);extra=events.iloc[0].copy();extra['symbol']=c['pilot'][0];extra['effective_session']='2023-09-01';extra['primary_exclude']=True
    changed=s.masks(data,pd.concat([events,pd.DataFrame([extra])],ignore_index=True),c)
    pd.testing.assert_frame_equal(baseline['returns'].loc[:'2023-08-31'],changed['returns'].loc[:'2023-08-31'])
    assert np.isnan(changed['returns'].loc['2023-09-01',c['pilot'][0]])


def test_missing_outcomes_do_not_change_past_eligibility(synthetic,c):
    p=s.matrices(synthetic,c,2);changed=copy.deepcopy(synthetic);changed['returns'].iloc[800,0]=np.nan
    q=s.matrices(changed,c,2)
    pd.testing.assert_frame_equal(p['eligible'].iloc[:800],q['eligible'].iloc[:800])
    assert q['target'].iloc[781:801,0].isna().all()
    assert q['target'].iloc[-19:].isna().all().all()


def test_synthetic_training_purge_identical_rows_and_training_only_preprocessing(synthetic,c):
    p=s.matrices(synthetic,c,2);_,original=s.fit_pair(p,c,2021)
    train,_,dates,ends=s.fold_masks(p,2021)
    assert dates[train].max()<pd.Timestamp('2019-01-01') and ends[train].max()<pd.Timestamp('2019-01-01')
    assert original[0]['train_sample_sha256']==original[1]['train_sample_sha256']
    altered=copy.deepcopy(p)
    for f in altered['base']:altered['base'][f].loc['2019-01-01':]=1e6
    altered['volume'].loc['2019-01-01':]=123.
    altered['rank'].loc['2019-01-01':]=.5
    _,other=s.fit_pair(altered,c,2021)
    assert original==other
    matrix=np.column_stack([p['base'][f].to_numpy().ravel() for f in s.FEATURES])
    assert np.allclose(original[0]['medians'],np.nanmedian(matrix[train],axis=0))


def test_paired_prediction_omission_cannot_select_basket(synthetic,c):
    p=s.matrices(synthetic,c,2);y=p['target'].iloc[400:430]
    a=y.rank(axis=1);b=a.copy();b.iloc[0,0]=np.nan
    with pytest.raises(ValueError,match='MATCHING_OMISSION'):s.NUM['paired_ic'](a,b,y)


def test_changed_source_hash_invalidates_frozen_run(monkeypatch):
    original=s.digest
    monkeypatch.setattr(s,'digest',lambda p:'0'*64 if Path(p)==s.SOURCE else original(p))
    with pytest.raises(ValueError,match='FROZEN_INPUT_CHANGED'):s.config()


def test_primary_coverage_gate_is_decided_before_metrics():
    m=s.read(s.OUT/'qualified_dataset_manifest.json')
    assert m['primary_coverage_gate']['passed'] and not m['performance_calculated'] and m['model_fits']==0
    assert m['strict_AX2_qualified_rows']==0


def test_frozen_protocol_does_not_promote_strict_AX2(c):
    assert not c['original_AX2_gates_changed'] and not c['strict_AX2_execution'] and not c['operational_authorization']
    assert c['hyperparameter_search_budget']==0 and c['evaluation_years']==[2021,2022,2023]


def test_prescheduled_proxy_never_replaces_missing_selected_outcome():
    idx=pd.bdate_range('2021-01-01',periods=40);cols=[str(i) for i in range(16)]
    pred=pd.DataFrame(np.tile(np.arange(16),(40,1)),index=idx,columns=cols)
    target=pred*0+.01;target.iloc[0,-1]=np.nan
    result=s.portfolio_proxy({'B2':pred,'V1':pred.copy()},target,{'horizon':20,'minimum_cross_section':15,'cost_one_way_bps':[0,10]})
    assert len(result)==1 and result.iloc[0].decision==str(idx[20].date())


def test_block_uncertainty_preserves_scheduled_gaps():
    x=np.sin(np.arange(300))*.1;x[20:40]=np.nan
    a=s.NUM['block_uncertainty'](x,repetitions=100,block=63,seed=49)
    b=s.NUM['block_uncertainty'](x,repetitions=100,block=63,seed=49)
    assert a==b and a['scheduled_dates']==300 and a['scored_dates']==280
