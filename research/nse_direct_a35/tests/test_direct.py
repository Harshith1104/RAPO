import json
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
from research.nse_data_recovery.controls import digest,json_new
from research.nse_provenance_stage25.pipeline import clock
from research.nse_forecast_a35.return_forecasts import forecast
from research.nse_direct_a35.data import screen_symbol,FreeSourceStore
from research.nse_direct_a35.numerics import estimate,target_weights,validate_covariance
from research.nse_direct_a35 import CAPABILITY
from research.nse_direct_a35.experiment import evaluate_predictions

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/"outputs/nse_a3_5_direct/v1"


def sample(n=160):
    dates=clock()[:n]
    p=100*np.cumprod(1+np.random.default_rng(4).normal(0,.002,n))
    return pd.DataFrame(dict(open=p,high=p*1.01,low=p*.99,close=p,volume=100,
        isin="INE002A01018",prev_close=pd.Series(p,index=dates).shift()),index=dates)


def actions(dates=()):return pd.DataFrame({"ex_date":pd.to_datetime(list(dates))})


def test_actual_download_and_pilot():
    receipt=json.loads((OUT/"pilot_downloads.json").read_text())["files"][0]
    assert receipt["status"]=="DOWNLOADED"
    assert digest(receipt["path"])==receipt["expected_lfs_sha256"]
    r=pd.read_csv(OUT/"official_price_comparison.csv")
    assert len(r)==15 and r["match"].all() and r.isin_match.all()
    assert r[r.symbol.eq("HDFCBANK") & r.session.eq("2023-06-15")].tejhq_close.iloc[0]==1582.05
    assert r[r.symbol.eq("RELIANCE") & r.session.eq("2023-06-15")].tejhq_close.iloc[0]==2552.55


def test_original_hashes_and_budget():
    files=[]
    for n in ("pilot_downloads.json","development_downloads.json"):
        files+=json.loads((OUT/n).read_text())["files"]
    assert len(files)==22 and len({x["filename"] for x in files})==22
    assert sum(x["bytes"] for x in files)<2_000_000_000
    for f in files:
        assert digest(f["path"])==f["sha256"]==f["expected_lfs_sha256"]


@pytest.mark.parametrize("capability",["VERIFIED_ANALYTICAL_RETURN","execution","realistic_fills","certified_performance","official_reference_price"])
def test_capability_separation(capability):
    with pytest.raises(PermissionError):FreeSourceStore().load_returns(capability=capability,as_of="2023-12-31")


def test_working_existing_bar_loader_and_exposed_period_block():
    s=FreeSourceStore()
    with pytest.raises(ValueError):s.load_returns(capability=CAPABILITY,as_of="2024-01-01")
    d=s.load_bars("TCS",capability=CAPABILITY,as_of="2023-06-15",start="2023-06-14",end="2023-06-15")
    assert len(d)==2 and d.close.iloc[-1]==3216.3


def test_ingress_tamper_detection_without_touching_real_files(tmp_path):
    q=tmp_path/"dummy";q.write_text("original")
    json_new(tmp_path/"ingress_receipt.json",dict(sha256={str(q):digest(q)},sources=[]))
    q.write_text("modified")
    with pytest.raises(ValueError,match="changed"):
        FreeSourceStore(tmp_path).load_returns(capability=CAPABILITY,as_of="2023-01-01")


def test_action_dates_and_next_excluded_not_total_return():
    d=sample();sessions=d.index;day=sessions[60]
    r,f=screen_symbol(d,actions([day]),sessions)
    assert pd.isna(r.iloc[60]) and pd.isna(r.iloc[61]) and pd.notna(r.iloc[62])
    assert f.action_effective_date.iloc[60]
    assert r.iloc[59]==pytest.approx(d.close.iloc[59]/d.close.iloc[58]-1)


def test_future_action_cannot_change_old_return_screen():
    d=sample();r,_=screen_symbol(d,actions(),d.index)
    other,_=screen_symbol(d,actions(["2025-08-27"]),d.index)
    pd.testing.assert_series_equal(r,other)


def test_gap_no_ffill_and_identity_transition():
    d=sample();sessions=d.index
    r,_=screen_symbol(d.drop(sessions[60]),actions(),sessions)
    assert r.iloc[60:63].isna().all()
    d.loc[sessions[80]:,"isin"]="INE467B01029"
    r,f=screen_symbol(d,actions(),sessions)
    assert f.identity_transition.iloc[80] and r.iloc[80:82].isna().all()


@pytest.mark.parametrize("field,value",[("volume",-1),("high",1),("close",np.nan),("isin","BAD")])
def test_invalid_observations_quarantined(field,value):
    d=sample();d.loc[d.index[70],field]=value
    r,f=screen_symbol(d,actions(),d.index)
    assert r.iloc[70:72].isna().all()


def test_split_not_mistaken_for_ordinary_return():
    d=sample();cols=["open","high","low","close"]
    d.loc[d.index[60]:,cols]/=2
    d["prev_close"]=d.close.shift()
    r,f=screen_symbol(d,actions([d.index[60]]),d.index)
    assert pd.isna(r.iloc[60]) and r.iloc[62]>-.1


def test_forecast_future_information_invariance_and_timing():
    dates=clock()[:180];r=pd.DataFrame(np.random.default_rng(7).normal(.0002,.01,(180,4)),index=dates,columns=list("ABCD"))
    decision=dates[160]
    a=forecast(r,decision,dates,"pooled_shrinkage")
    changed=r.copy();changed.loc[decision:]=.5
    b=forecast(changed,decision,dates,"pooled_shrinkage")
    np.testing.assert_allclose(a.expected_return,b.expected_return)
    assert a.information_through.eq(dates[159]).all() and a.forecast_session.eq(dates[161]).all()


@pytest.mark.parametrize("method",["diagonal","sample","ledoit_wolf","ewma"])
def test_covariance_numerical_contract(method):
    x=np.random.default_rng(8).normal(0,.01,(140,12));c,d=estimate(x,method)
    assert np.allclose(c,c.T) and np.linalg.eigvalsh(c).min()>=0 and np.isfinite(c).all()
    assert d["training_rows"]==140 and d["units"]=="daily_decimal_return_squared"


def test_covariance_small_nonfinite_singular_units():
    with pytest.raises(ValueError):estimate(np.ones((125,12)),"sample")
    x=np.ones((140,12));c,d=estimate(x,"sample")
    assert d["diagonal_ridge"]>0 and d["warning"]!="NONE"
    with pytest.raises(ValueError):estimate(x,"sample",units="annualized")
    x[0,0]=np.nan
    with pytest.raises(ValueError):estimate(x,"sample")
    with pytest.raises(ValueError):validate_covariance(np.array([[1,2],[0,1]]))
    with pytest.raises(ValueError):validate_covariance(np.diag([1,-1]))


@pytest.mark.parametrize("method",["equal_weight","minimum_variance","regularized_mvo"])
def test_theoretical_weights_cash_concentration_and_solver(method):
    c=np.diag(np.linspace(.0001,.0004,12));mu=np.linspace(-.0002,.0008,12)
    w,d=target_weights(mu,c,method)
    assert abs(w.sum()+d["cash_weight"]-1)<1e-9
    assert w.min()>=-1e-9 and w.max()<=.1+1e-9 and abs(d["cash_weight"]-.1)<1e-9
    assert d["success"] and d["maximum_constraint_violation"]<1e-7


def test_invalid_optimizer_inputs():
    with pytest.raises(ValueError):target_weights(np.ones(8)*.001,np.eye(8)*.0001,"minimum_variance")
    with pytest.raises(ValueError):target_weights(np.ones(12),np.eye(12),"regularized_mvo")
    with pytest.raises(ValueError):target_weights(np.zeros(12),np.eye(12),"regularized_mvo",expected_units="annual")
    with pytest.raises(ValueError):target_weights(np.zeros(12),np.diag([-1]*12),"regularized_mvo")


def test_real_tick_sample_classification_no_fake_order_ids():
    rec=json.loads((OUT/"tick_sample_receipt.json").read_text())
    assert rec["status"]=="DOWNLOADED" and rec["rows"]==50 and rec["mbo"] is False
    d=pd.read_csv(rec["path"])
    assert "bid_px_5" in d and not {"order_id","event_type","sequence"}.intersection(d.columns)
    assert digest(rec["path"])==rec["sha256"]


def test_old_independent_gate_remains_zero():
    old=json.loads((ROOT/"A3_5A_1_VERIFIED_RETURN_MANIFEST.json").read_text())
    assert old["verified_price_return_count"]==old["verified_total_return_count"]==0


def test_constant_forecast_ic_is_undefined_not_zero_or_inferred_skill():
    rows=[]
    for m in ("historical_mean","pooled_shrinkage","signal_reversal3"):
        for i in range(16):
            rows.append(dict(decision_session=pd.Timestamp("2023-01-12"),symbol=str(i),model=m,
                eligible=True,target=.001*i,expected_return=.001 if m=="pooled_shrinkage" else .0005*i))
    _,scores=evaluate_predictions(pd.DataFrame(rows))
    assert scores.loc[scores.model.eq("pooled_shrinkage"),"rank_ic"].isna().all()


def test_real_research_artifacts_are_predictions_and_targets_not_pnl():
    registry=json.loads((OUT/"experiment_registry.json").read_text())
    assert registry["covariance_forecasts"]==144 and registry["hmm_activated"] is False and registry["pnl"] is False
    d=pd.read_csv(OUT/"theoretical_target_weights.csv")
    assert d.groupby("method").weight.sum().between(1-1e-8,1+1e-8).all()
    assert d[d.symbol.eq("CASH")].weight.between(.1-1e-8,.1+1e-8).all()
    assert d[~d.symbol.eq("CASH")].weight.max()<=.1+1e-8
    assert d.decision_session.eq("2023-12-21").all()


def test_calendar_revision_rejects_gap_chains_and_superseded_ingress():
    from research.nse_direct_a35.calendar import clock as revised_clock
    c=revised_clock()
    assert pd.Timestamp("2020-02-01") in c and pd.Timestamp("2023-11-12") in c
    with pytest.raises(PermissionError,match="calendar"):
        FreeSourceStore(OUT).load_returns(capability=CAPABILITY,as_of="2023-12-31")
    r=FreeSourceStore().load_returns(capability=CAPABILITY,as_of="2023-12-31")
    assert r.loc["2020-02-01"].isna().all() and r.loc["2023-11-12"].isna().all()
    assert pd.isna(r.loc["2020-02-03","WIPRO"]) and pd.isna(r.loc["2020-02-04","WIPRO"])


def test_corrected_forecasts_use_latest_ingress_not_exposed_years():
    current=Path(json.loads((OUT.parent/"current.json").read_text())["run_dir"])
    reg=json.loads((current/"experiment_registry.json").read_text())
    assert reg["models_attempted"]==108 and reg["covariance_forecasts"]==144
    assert all(d[:4] in {"2021","2022","2023"} for d in reg["decision_grid"])
