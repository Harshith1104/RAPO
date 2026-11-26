import io
import json
import zipfile
from urllib.error import HTTPError

import pandas as pd
import pytest

from research.nse_acquisition_stage25e.acquire import fetch_small
from research.nse_provenance_stage25.pipeline import official_url,sha
from research.nse_recovery_stage25d.batch import merge,RecoveryStore
from research.nse_provenance_stage25.controls import ProvenanceError


def plan():
    return [{"session":d,"candidate_official_url":official_url(d),"local_path":None} for d in ("2017-06-19","2017-06-20","2017-09-06")]


def test_two_failures_and_pacing(tmp_path):
    calls=[];pauses=[]
    def opener(url,timeout):
        calls.append((url,timeout));raise TimeoutError("SYNTHETIC TEST TIMEOUT")
    result=fetch_small(plan(),tmp_path,pd.to_datetime(["2017-06-19"]),opener=opener,pause=pauses.append)
    assert len(calls)==2 and pauses==[2.]
    assert all(t==8 for _,t in calls)
    assert result[2]["acquisition_status"].startswith("NOT_ATTEMPTED")
    assert not list(tmp_path.glob("*.zip"))


@pytest.mark.parametrize("status",[401,403,429])
def test_access_failure_no_bypass_or_retry(tmp_path,status):
    calls=[]
    def opener(url,timeout):
        calls.append(url);raise HTTPError(url,status,"SYNTHETIC",{},None)
    fetch_small(plan(),tmp_path,[],opener=opener,pause=lambda _:None)
    assert len(calls)==1


def test_existing_file_not_counted_download(tmp_path):
    p=plan()[:1];p[0]["local_path"]="local.zip"
    def fail(*a,**k):
        raise AssertionError("must not fetch local")
    r=fetch_small(p,tmp_path,[],opener=fail)
    assert r[0]["acquisition_status"]=="EXISTING_LOCAL_NOT_NEW_ACQUISITION"


class Response:
    status=200;headers={}
    def __init__(self,payload,url):self.payload=payload;self.url=url
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def geturl(self):return self.url
    def read(self,n):return self.payload[:n]


def payload():
    text="SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY,TIMESTAMP,ISIN\n"
    for symbol in ("RELIANCE","HDFCBANK","ICICIBANK","INFY","TCS"):
        text+=f"{symbol},EQ,100,110,90,105,100,19-Jun-2017,INE040A01018\n"
    out=io.BytesIO()
    with zipfile.ZipFile(out,"w") as z:z.writestr("cm19JUN2017bhav.csv",text)
    return out.getvalue()


def test_success_means_real_bytes_parsed_and_hashed(tmp_path):
    def opener(url,timeout):return Response(payload(),url)
    r=fetch_small(plan()[:1],tmp_path,pd.to_datetime(["2017-06-19"]),opener=opener)[0]
    assert r["acquisition_status"]=="DOWNLOADED_PARSED_AND_HASH_VERIFIED"
    assert sha(r["saved_path"])==r["sha256"]
    assert json.loads(open(r["saved_path"]+".provenance.json").read())["sha256"]==r["sha256"]


@pytest.mark.parametrize("body",[b"<html>access denied</html>",b"not zip"])
def test_http_200_is_not_evidence_by_itself(tmp_path,body):
    def opener(url,timeout):return Response(body,url)
    r=fetch_small(plan()[:1],tmp_path,[],opener=opener)[0]
    assert r["acquisition_status"].startswith("ATTEMPT_FAILED")
    assert "saved_path" not in r


def test_bad_redirect_not_accepted(tmp_path):
    def opener(url,timeout):return Response(payload(),"https://mirror.example/fake.zip")
    assert fetch_small(plan()[:1],tmp_path,[],opener=opener)[0]["acquisition_status"].startswith("ATTEMPT_FAILED")


def test_wrong_source_url_never_requested(tmp_path):
    p=plan()[:1];p[0]["candidate_official_url"]="https://mirror.example/fake.zip"
    with pytest.raises(ProvenanceError):fetch_small(p,tmp_path,[])


def test_duplicate_conflict_gate_and_no_fill_capability(tmp_path):
    row=dict(symbol="TCS",date="2023-01-16",series="EQ",open=100,high=110,low=90,close=105,volume=100,isin="INE467B01029",source_sha256="a")
    with pytest.raises(ProvenanceError):merge([row],[dict(row,close=106)])
    with pytest.raises(ProvenanceError):RecoveryStore(tmp_path).read("TCS","2023-01-16","execution_price")


def test_wrong_session_never_certified(tmp_path):
    p=plan()[1:2]
    def opener(url,timeout):return Response(payload(),url)
    assert fetch_small(p,tmp_path,pd.to_datetime(["2017-06-19","2017-06-20"]),opener=opener)[0]["acquisition_status"].startswith("ATTEMPT_FAILED")
