import io
import json
import zipfile

import numpy as np
import pandas as pd
import pytest

from research.nse_provenance_stage25.controls import (Action, ProvenanceError, action_math, compare_units, permit_feature, require_order_after_decision, resolve_symbol, total_return, valid_bar)
from research.nse_provenance_stage25.pipeline import CertifiedStore, OUT, official_url, parse_bhavcopy, preserve, sha


def bar(scale=1,volume=100):
    return dict(open=100*scale,high=110*scale,low=90*scale,close=105*scale,volume=volume)


def archive(date="18-Sep-2019",symbol="HDFCBANK",duplicate=False):
    text="SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY,TIMESTAMP,ISIN\n"
    row=f"{symbol},EQ,100,110,90,105,100,{date},INE040A01018\n"
    text+=row*(2 if duplicate else 1)
    output=io.BytesIO()
    with zipfile.ZipFile(output,"w") as z:
        z.writestr("cash.csv",text)
    return output.getvalue()


def test_split_adjusted_named_raw_not_execution():
    vendor=bar(.5,200)
    vendor["raw_close"]=vendor["close"]
    result=compare_units(vendor,bar())
    assert not result["price_match"]
    assert result["median_vendor_price_over_exchange"]==.5
    assert not result["volume_match"]


def test_volume_adjustment_independent_of_price():
    result=compare_units(bar(volume=200),bar(volume=100))
    assert result["price_match"] and not result["volume_match"]


@pytest.mark.parametrize("bad",[0,-1,np.nan,np.inf])
def test_invalid_prices(bad):
    row=bar()
    row["close"]=bad
    assert not valid_bar(row)
    assert not compare_units(row,bar())["valid"]


def test_invalid_ohlc_order():
    row=bar();row["low"]=111
    assert not valid_bar(row)


def test_missing_marks_fail():
    assert not valid_bar({})


def test_split_share_price_unit_conservation():
    out=action_math(10,100,Action("split",2))
    assert out["shares"]==20
    assert out["theoretical_carry_mark_NOT_EXECUTABLE"]==50
    assert 20*50==10*100


def test_bonus_one_for_ten():
    out=action_math(100,110,Action("bonus",1.1))
    assert out["shares"]==pytest.approx(110)
    assert out["theoretical_carry_mark_NOT_EXECUTABLE"]==pytest.approx(100)


def test_dividend_total_return_distinct_from_price_return():
    assert total_return(100,98,1,2)==0
    assert 98/100-1<0
    out=action_math(10,100,Action("dividend",cash_per_old_share=2))
    assert out["dividend_receivable_NOT_CASH"]==20
    assert out["theoretical_carry_mark_NOT_EXECUTABLE"]==98


@pytest.mark.parametrize("kind",["rights","demerger","suspension","unknown"])
def test_unsupported_actions_fail_closed(kind):
    with pytest.raises(ProvenanceError):
        action_math(10,100,Action(kind))


def test_no_combined_silent_action_legs():
    with pytest.raises(ProvenanceError):
        action_math(10,100,Action("bonus",2,5))


def test_delayed_publication_and_no_future_access():
    c=pd.to_datetime(["2023-01-06","2023-01-09","2023-01-10","2023-01-11"])
    with pytest.raises(ProvenanceError):
        permit_feature(c[0],c[0],c)
    assert permit_feature(c[0],c[1],c)==c[1]
    with pytest.raises(ProvenanceError):
        permit_feature(c[0],c[1],c,ingestion_session=c[2])
    assert permit_feature(c[0],c[2],c,published_session=c[2])==c[2]
    with pytest.raises(ProvenanceError):
        permit_feature(c[2],c[1],c)


def test_missing_market_sessions_not_business_day_filled():
    c=pd.to_datetime(["2023-01-25","2023-01-27","2023-01-30"])
    assert permit_feature(c[0],c[1],c)==pd.Timestamp("2023-01-27")
    with pytest.raises(ProvenanceError):
        permit_feature(c[0],"2023-01-26",c)


def test_last_session_no_invented_availability():
    c=pd.bdate_range("2023-01-02",periods=3)
    with pytest.raises(ProvenanceError):
        permit_feature(c[-1],c[-1],c)


def test_no_premature_execution():
    c=pd.bdate_range("2023-01-02",periods=4)
    available=permit_feature(c[0],c[1],c)
    with pytest.raises(ProvenanceError):
        require_order_after_decision(available,c[1],c)
    require_order_after_decision(available,c[2],c)


def test_symbol_changes_require_identity_and_evidence():
    m=[{"old":"OLD","new":"NEW","start":"2020-01-01","end":"2020-12-31","isin":"ISIN","evidence":"official circular reference"}]
    assert resolve_symbol("OLD","2020-06-01",m)=="NEW"
    with pytest.raises(ProvenanceError):
        resolve_symbol("OLD","2019-06-01",m)
    with pytest.raises(ProvenanceError):
        resolve_symbol("OLD","2020-06-01",[dict(m[0],evidence="")])


def test_bhavcopy_metadata_and_wrong_dates():
    assert len(parse_bhavcopy(archive(),"2019-09-18"))==1
    with pytest.raises(ProvenanceError):
        parse_bhavcopy(archive(),"2019-09-19")
    with pytest.raises(ProvenanceError):
        parse_bhavcopy(archive(duplicate=True),"2019-09-18")


def fixture_store(tmp_path,receipt=True):
    out=tmp_path/OUT;out.mkdir(parents=True)
    path=out/"20190918_official.zip";path.write_bytes(archive())
    row={"symbol":"HDFCBANK","date":"2019-09-18","status":"VERIFIED_EXECUTABLE_PRICE","executable_price_verified":True,"capabilities":["execution_price","total_return"]}
    requests=[{"date":"2019-09-18","status":"PARSED_OFFICIAL_ARCHIVE","url":official_url("2019-09-18"),"path":str(path),"sha256":sha(path)}] if receipt else []
    (out/"certification_manifest.json").write_text(json.dumps({"records":[row]}))
    (out/"official_fetch_receipt.json").write_text(json.dumps({"requests":requests}))
    return CertifiedStore(tmp_path),path


def test_manual_flags_cannot_unblock(tmp_path):
    store,_=fixture_store(tmp_path,False)
    with pytest.raises(ProvenanceError,match="flags cannot bypass"):
        store.load("HDFCBANK","2019-09-18","execution_price")


def test_strict_loader_uses_original_exchange_not_vendor(tmp_path):
    store,_=fixture_store(tmp_path)
    assert store.load("HDFCBANK","2019-09-18","execution_price")["close"]==105
    with pytest.raises(ProvenanceError):
        store.load("HDFCBANK","2019-09-18","total_return")


def test_source_tampering_and_missing_quote(tmp_path):
    store,path=fixture_store(tmp_path)
    path.write_bytes(b"replaced")
    with pytest.raises(ProvenanceError,match="checksum"):
        store.load("HDFCBANK","2019-09-18","execution_price")
    with pytest.raises(ProvenanceError):
        store.load("HDFCBANK","2019-09-19","execution_price")


def test_immutable_prior_research(tmp_path):
    p=tmp_path/"old.md";p.write_text("Gate E failed")
    before={"old.md":sha(p)}
    assert preserve(tmp_path,before)==1
    p.write_text("changed")
    with pytest.raises(ProvenanceError):
        preserve(tmp_path,before)


def test_strict_feature_view_blocks_missing_and_future():
    from research.nse_provenance_stage25.publication import DailyFeatureView
    c=pd.bdate_range("2023-01-02",periods=5)
    view=DailyFeatureView(c)
    observations=pd.Series([10,np.nan,30],index=c[:3])
    with pytest.raises(ProvenanceError):
        view.read(observations,c[0],c[0])
    assert view.read(observations,c[0],c[1])==10
    with pytest.raises(ProvenanceError):
        view.read(observations,c[1],c[2])
    with pytest.raises(ProvenanceError):
        view.read(observations,c[3],c[4])


def test_action_exdate_is_not_announcement_vintage():
    from research.nse_provenance_stage25.publication import DailyFeatureView
    c=pd.bdate_range("2023-01-02",periods=5)
    view=DailyFeatureView(c)
    with pytest.raises(ProvenanceError):
        view.require_vintage_action(c[3],c[2])
    assert view.require_vintage_action(c[3],c[2],notice_published_session=c[0],ingestion_session=c[1])==c[3]
