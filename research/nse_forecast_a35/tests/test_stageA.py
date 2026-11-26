import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from research.nse_forecast_a35.return_forecasts import forecast,MODELS,signal_definitions
from research.nse_forecast_a35.gates import historical_return_read,audit
from research.nse_provenance_stage25.controls import ProvenanceError

ROOT=Path(__file__).resolve().parents[3]


@pytest.fixture
def fixture():
    idx=pd.bdate_range("2019-01-01",periods=600)
    data=pd.DataFrame(np.random.default_rng(20261022).normal(.0002,.01,(600,8)),index=idx,columns=[f"SYNTHETIC_{i}" for i in range(8)])
    return idx,data


@pytest.mark.parametrize("model",MODELS)
def test_future_data_and_publication_delay(fixture,model):
    idx,data=fixture
    a=forecast(data,idx[520],idx,model)
    changed=data.copy();changed.loc[idx[520]:]=.25
    b=forecast(changed,idx[520],idx,model)
    pd.testing.assert_frame_equal(a,b)
    assert (a.information_through==idx[519]).all()
    assert (a.forecast_session==idx[521]).all()
    assert (a.latest_completed_calibration_label_end<=idx[519]).all()
    assert (a.information_through<a.decision_session).all()
    assert (a.decision_session<a.forecast_session).all()


@pytest.mark.parametrize("model",MODELS)
def test_reproducibility_units_and_bounds(fixture,model):
    idx,data=fixture
    a=forecast(data,idx[520],idx,model)
    pd.testing.assert_frame_equal(a,forecast(data,idx[520],idx,model))
    assert a.expected_return.notna().all()
    assert a.expected_return.abs().le(.02).all()
    assert a.mean_standard_error_IID_DIAGNOSTIC.ge(0).all()
    assert a.units.eq("decimal_simple_return_per_session").all()
    assert a.horizon_sessions.eq(1).all()


def test_exact_historical_mean_and_standard_error(fixture):
    idx,data=fixture
    out=forecast(data,idx[520],idx,"historical_mean").set_index("symbol")
    train=data.iloc[268:520]
    np.testing.assert_allclose(out.expected_return,train.mean())
    np.testing.assert_allclose(out.mean_standard_error_IID_DIAGNOSTIC,train.std()/np.sqrt(252))


def test_training_only_shrinkage_is_bounded(fixture):
    idx,data=fixture
    out=forecast(data,idx[520],idx,"pooled_shrinkage")
    assert out.training_shrinkage_weight.between(0,1).all()


def test_short_samples_and_missing_marks(fixture):
    idx,data=fixture
    with pytest.raises(ValueError,match="insufficient"):
        forecast(data,idx[20],idx,"historical_mean")
    data.loc[idx[300]:,"SYNTHETIC_0"]=np.nan
    out=forecast(data,idx[520],idx,"historical_mean").set_index("symbol")
    assert not out.loc["SYNTHETIC_0","eligible"]
    assert pd.isna(out.loc["SYNTHETIC_0","expected_return"])
    assert out.loc["SYNTHETIC_0","data_coverage"]<1


def test_missing_latest_signal_no_fill_forward(fixture):
    idx,data=fixture
    data.loc[idx[519],"SYNTHETIC_0"]=np.nan
    out=forecast(data,idx[520],idx,"signal_reversal3").set_index("symbol")
    assert not out.loc["SYNTHETIC_0","eligible"]


@pytest.mark.parametrize("unit",["annualized","percent","price_INR"])
def test_invalid_units_rejected(fixture,unit):
    idx,data=fixture
    with pytest.raises(ValueError,match="unit"):
        forecast(data,idx[520],idx,"historical_mean",units=unit)


def test_duplicate_dates_and_invalid_numeric(fixture):
    idx,data=fixture
    with pytest.raises(ValueError):forecast(pd.concat([data.iloc[:1],data]),idx[520],idx,"historical_mean")
    data.iloc[0,0]=np.inf
    with pytest.raises(ValueError):forecast(data,idx[520],idx,"historical_mean")


def test_signal_is_not_expected_monetary_return(fixture):
    idx,data=fixture
    out=forecast(data,idx[520],idx,"signal_reversal3")
    assert not np.allclose(out.expected_return,out.signal_rank_centered_NOT_RETURN)
    assert out.signal_provenance.str.contains("Stage1").all()


def test_registered_variants_only(fixture):
    idx,data=fixture
    config=json.loads((ROOT/"research/nse_forecast_a35/protocol.json").read_text())
    assert list(MODELS)==config["models"]
    with pytest.raises(ValueError):forecast(data,idx[520],idx,"posthoc_winner")


def test_independent_adjusted_return_gate_not_bypassed():
    result=audit(ROOT)
    assert result["stage_A_historical_input_gate"]=="BLOCKED"
    assert result["independently_verified_adjusted_return_rows"]==0
    with pytest.raises(ProvenanceError):historical_return_read(ROOT,"TCS","2023-01-16")


def test_raw_and_reference_price_do_not_grant_return_capability():
    from research.nse_price_stage25c.verification import load_reference
    with pytest.raises(ProvenanceError):load_reference(ROOT,"TCS","2023-01-16","analytical_return")


def test_no_fictitious_next_session(fixture):
    idx,data=fixture
    with pytest.raises(ValueError):forecast(data,idx[-1],idx,"historical_mean")
