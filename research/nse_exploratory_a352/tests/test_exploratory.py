import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from research.nse_exploratory_a352.data import audit_symbol,ExploratoryStore
from research.nse_exploratory_a352.forecasts import forecast_grid
from research.nse_forecast_a35.return_forecasts import forecast,MODELS
from research.nse_forecast_a35.gates import historical_return_read

ROOT=Path(__file__).resolve().parents[3]
CONFIG=json.loads((ROOT/"research/nse_exploratory_a352/protocol.json").read_text())


def bars():
    idx=pd.bdate_range("2020-01-01",periods=12)
    close=100*(1.001**np.arange(12))
    return idx,pd.DataFrame(dict(open=close,high=close+1,low=close-1,close=close,adjusted_close=close,dividends=0.,stock_splits=0.),index=idx)


def empty_actions():return pd.DataFrame(columns=["Ex_Date"])


def test_structural_ohlc_pass_does_not_grant_transition_return():
    idx,d=bars();d.loc[idx[5]:,"adjusted_close"]*=1.1
    r,f=audit_symbol(d,empty_actions(),idx,CONFIG)
    assert pd.isna(r.iloc[5]) and pd.isna(r.iloc[6])
    assert f.unverified_factor_transition.iloc[5]


def test_all_event_types_rejected_and_no_future_event_backmask():
    idx,d=bars()
    events=pd.DataFrame({"Ex_Date":[idx[5]],"Action_Type":["UNKNOWN"]})
    r,_=audit_symbol(d,events,idx,CONFIG)
    assert r.iloc[4]==pytest.approx(.001)
    assert r.iloc[5:7].isna().all()


def test_missing_close_never_zero_return():
    idx,d=bars();d.loc[idx[5],"adjusted_close"]=np.nan
    r,_=audit_symbol(d,empty_actions(),idx,CONFIG)
    assert r.iloc[5:7].isna().all()


def test_constant_vendor_rescaling_is_not_exchange_certification():
    idx,d=bars();d.loc[:,["open","high","low","close","adjusted_close"]]*=.5
    r,_=audit_symbol(d,empty_actions(),idx,CONFIG)
    assert r.iloc[-1]==pytest.approx(.001)


@pytest.fixture
def fixture():
    idx=pd.bdate_range("2019-01-01",periods=600)
    r=pd.DataFrame(np.random.default_rng(22).normal(.0002,.01,(600,6)),index=idx,columns=list("ABCDEF"))
    r.iloc[400,0]=np.nan
    return idx,r


@pytest.mark.parametrize("model",MODELS)
def test_vectorization_matches_unchanged_stageA(fixture,model):
    idx,r=fixture
    grid,uncertainty,se,counts=forecast_grid(r,CONFIG)
    actual=forecast(r,idx[520],idx,model).set_index("symbol")
    np.testing.assert_allclose(grid[model].loc[idx[519]],actual.expected_return,rtol=1e-9,atol=1e-12,equal_nan=True)
    np.testing.assert_allclose(uncertainty[model].loc[idx[519]],actual.training_residual_sigma_DIAGNOSTIC,rtol=1e-8,atol=1e-12,equal_nan=True)


def test_future_mutation_no_prediction_prefix_change(fixture):
    idx,r=fixture
    a=forecast_grid(r,CONFIG)[0]
    altered=r.copy();altered.loc[idx[520]:]=.1
    b=forecast_grid(altered,CONFIG)[0]
    for m in MODELS:pd.testing.assert_frame_equal(a[m].iloc[:520],b[m].iloc[:520])


@pytest.mark.parametrize("capability",["VERIFIED_ANALYTICAL_RETURN","execution_price","simulated_fill","certified_performance","portfolio_allocation"])
def test_capability_never_promotes_other_permissions(tmp_path,capability):
    with pytest.raises(ValueError):ExploratoryStore(tmp_path).load(capability,"2023-01-01")


def test_strict_independent_gate_unchanged():
    with pytest.raises(ValueError):historical_return_read(ROOT,"TCS","2023-06-15")


def test_short_sample_not_relaxed(fixture):
    _,r=fixture
    preds=forecast_grid(r.iloc[:100],CONFIG)[0]
    assert all(p.isna().all().all() for p in preds.values())


def test_no_variant_or_minimum_tuning(fixture):
    _,r=fixture
    with pytest.raises(ValueError):forecast_grid(r,dict(CONFIG,minimum=50))


def test_pairwise_matching_does_not_let_sparse_variant_erase_other_comparisons():
    from research.nse_exploratory_a352.rescore import matched_scores,inference
    dates=pd.bdate_range("2021-01-01",periods=40)
    rows=[]
    for model in ("historical_mean","pooled_shrinkage","signal_volmom126"):
        for date in dates:
            for j in range(3):
                rows.append(dict(model=model,decision_session=date,symbol=str(j),expected_return=np.nan if model=="signal_volmom126" else .001*j,target=.002*j,training_residual_sigma_DIAGNOSTIC=.01))
    config=dict(CONFIG,models=["historical_mean","pooled_shrinkage","signal_volmom126"],minimum_scoring_cross_section=2)
    daily=matched_scores(pd.DataFrame(rows),config)
    assert daily[daily.model=="pooled_shrinkage"].mse.notna().sum()==40
    assert daily[daily.model=="signal_volmom126"].mse.isna().all()
    stat=inference(pd.Series(np.nan,index=dates),config)
    assert stat["paired_n"]==0 and np.isnan(stat["hac_two_sided_p"])


def test_pairwise_baseline_uses_identical_assets():
    from research.nse_exploratory_a352.rescore import matched_scores
    rows=[]
    for model in ("historical_mean","pooled_shrinkage"):
        for j in range(3):rows.append(dict(model=model,decision_session=pd.Timestamp("2021-01-04"),symbol=str(j),expected_return=np.nan if model=="pooled_shrinkage" and j==2 else 0.,target=100 if j==2 else .01,training_residual_sigma_DIAGNOSTIC=1.))
    config=dict(CONFIG,models=["historical_mean","pooled_shrinkage"],minimum_scoring_cross_section=2)
    daily=matched_scores(pd.DataFrame(rows),config)
    pair=daily[daily.model=="pooled_shrinkage"].iloc[0]
    assert pair.mse==pytest.approx(.0001)
    assert pair.baseline_mse_matched==pytest.approx(.0001)
