import io
import json
import zipfile
from pathlib import Path

import pandas as pd
import pytest

from research.nse_manual_bhavcopy.parser import parse
from research.nse_manual_bhavcopy.importer import check_metadata,inspect_file,certify,ManualEvidenceStore,discover
from research.nse_provenance_stage25.controls import ProvenanceError,compare_units
from research.nse_provenance_stage25.pipeline import sha,save

LEGACY="cm18SEP2019bhav.csv.zip"
MODERN="BhavCopy_NSE_CM_0_0_0_20241008_F_0000.csv.zip"


def csvdata(modern=False):
    if modern:
        return "TradDt,BizDt,Sgmt,Src,FinInstrmTp,FinInstrmId,ISIN,TckrSymb,SctySrs,OpnPric,HghPric,LwPric,ClsPric,TtlTradgVol,SsnId\n2024-10-08,2024-10-08,CM,NSE,STK,1333,INE040A01018,HDFCBANK,EQ,100,110,90,105,100,F1\n"
    return "SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY,TIMESTAMP,ISIN,\nHDFCBANK,EQ,100,110,90,105,100,18-Sep-2019,INE040A01018,\n"


def zipped(text,filename=LEGACY,member=None):
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as archive:
        archive.writestr(member or filename[:-4],text)
    return out.getvalue()


@pytest.mark.parametrize("modern",[False,True])
def test_supported_synthetic_formats(modern):
    name=MODERN if modern else LEGACY
    f=parse(zipped(csvdata(modern),name),name)
    assert f["pilot_rows"][0]["close"]==105
    assert f["missing_pilots"]==["ICICIBANK","INFY","RELIANCE","TCS"]


@pytest.mark.parametrize("change",[
    lambda t:t.replace("18-Sep-2019","19-Sep-2019"),
    lambda t:t.replace("100,110,90,105,100","50,55,45,nan,100"),
    lambda t:t.replace("100,110,90,105,100","0,110,90,105,100"),
    lambda t:t.replace("105,100,18","105,-1,18"),
    lambda t:t.replace("INE040A01018",""),
    lambda t:t.replace("OPEN,HIGH","OPEN,OPEN"),
    lambda t:t+t.splitlines()[1]+"\n"
])
def test_reject_invalid_legacy(change):
    with pytest.raises((ProvenanceError,ValueError)):
        parse(zipped(change(csvdata())),LEGACY)


@pytest.mark.parametrize("old,new",[("CM","FO"),("NSE","BSE"),("F1","T0"),("STK","FUT"),("100,F1","100.5,F1"),("BizDt","WrongDate")])
def test_reject_invalid_udiff(old,new):
    with pytest.raises(ProvenanceError):
        parse(zipped(csvdata(True).replace(old,new),MODERN),MODERN)


@pytest.mark.parametrize("member",["../cash.csv","folder/cash.csv","/cash.csv","folder\\cash.csv"])
def test_path_traversal_no_extraction(member):
    with pytest.raises(ProvenanceError):
        parse(zipped(csvdata(),member=member),LEGACY)


def test_wrong_calendar_session():
    with pytest.raises(ProvenanceError):
        parse(zipped(csvdata()),LEGACY,sessions=pd.to_datetime(["2019-09-19"]))


def test_no_filename_or_provisional_bypass():
    with pytest.raises(ProvenanceError):
        parse(zipped(csvdata(True),MODERN),MODERN.replace("_F_","_P_"))


def test_adjusted_raw_label_is_not_match():
    actual=dict(open=100,high=110,low=90,close=105,volume=100)
    vendor={k:(v/2 if k!="volume" else v*2) for k,v in actual.items()}
    vendor["raw_close"]=vendor["close"]
    c=compare_units(vendor,actual)
    assert not c["price_match"] and not c["volume_match"]


def make_file(tmp_path):
    p=tmp_path/LEGACY;p.write_bytes(zipped(csvdata()))
    m={"source_url":"https://nsearchives.nseindia.com/content/historical/EQUITIES/2019/SEP/"+LEGACY,"download_date":"2026-10-21","trading_session":"2019-09-18","sha256":sha(p),"attestation":"downloaded_unmodified_from_official_nse","attested_by":"SYNTHETIC_TEST_ONLY"}
    return p,m


def test_missing_provenance_does_not_certify(tmp_path):
    p,_=make_file(tmp_path)
    f=inspect_file(p,sessions=pd.to_datetime(["2019-09-18"]))
    f["verified"]=True
    assert not certify([f],True)[0]["capabilities"]


@pytest.mark.parametrize("key,value",[("sha256","bad"),("source_url","https://evil.example/file.zip"),("download_date","2018-01-01"),("download_date","2099-01-01"),("trading_session","2019-09-19")])
def test_invalid_sidecar(tmp_path,key,value):
    p,m=make_file(tmp_path);m[key]=value
    with pytest.raises(ProvenanceError):
        check_metadata(m,p,"2019-09-18")


def test_spec_must_be_reviewed_even_with_attestation(tmp_path):
    p,m=make_file(tmp_path)
    Path(str(p)+".provenance.json").write_text(json.dumps(m))
    f=inspect_file(p,sessions=pd.to_datetime(["2019-09-18"]))
    assert not certify([f],False)[0]["capabilities"]
    assert certify([f],True)[0]["capabilities"]==["official_daily_price_record"]


def test_loader_reparse_and_tampering(tmp_path):
    p,m=make_file(tmp_path)
    side=Path(str(p)+".provenance.json");side.write_text(json.dumps(m))
    f=inspect_file(p,sessions=pd.to_datetime(["2019-09-18"]))
    out=tmp_path/"run";out.mkdir()
    save(out/"imports.json",[f]);save(out/"specification_review.json",{"field_semantics_verified":True})
    save(out/"certification_manifest.json",{"records":certify([f],True)})
    save(out/"completion_receipt.json",{"output_sha256":{n:sha(out/n) for n in ("imports.json","specification_review.json","certification_manifest.json")}})
    store=ManualEvidenceStore(tmp_path,out)
    assert store.load("HDFCBANK","2019-09-18","official_daily_price_record")["close"]==105
    with pytest.raises(ProvenanceError):
        store.load("HDFCBANK","2019-09-18","execution_price")
    p.write_bytes(b"changed")
    with pytest.raises(ProvenanceError):
        store.load("HDFCBANK","2019-09-18","official_daily_price_record")


def test_missing_input_does_not_create_data(tmp_path):
    assert discover(tmp_path)==[]
    assert certify([],True)==[]


def test_empty_and_multi_member_rejected():
    with pytest.raises(ProvenanceError):
        parse(zipped(csvdata().splitlines()[0]+"\n"),LEGACY)
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as z:
        z.writestr("a.csv",csvdata());z.writestr("b.csv",csvdata())
    with pytest.raises(ProvenanceError):
        parse(out.getvalue(),LEGACY)
