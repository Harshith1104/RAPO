import io
import json
from pathlib import Path
import zipfile

import pandas as pd
import pytest

from research.nse_recovery_stage25d.batch import merge,read_source,provenance,RecoveryStore
from research.nse_recovery_stage25d.workflow import inventory,run
from research.nse_provenance_stage25.controls import ProvenanceError
from research.nse_provenance_stage25.pipeline import sha,save


def row(**changes):
    return dict(dict(symbol="TCS",date="2023-01-16",series="EQ",isin="INE467B01029",open=100.,high=110.,low=90.,close=105.,volume=100,source_sha256="a"),**changes)


def test_duplicates_coalesce_without_overwrite():
    original=row();same=row(source_sha256="b")
    result=merge([original],[same])
    assert len(result)==1 and result[0]["source_sha256"]=="a"
    assert result[0]["corroborating_sha256"]==["b"]
    assert "corroborating_sha256" not in original


@pytest.mark.parametrize("changes",[{"close":106.},{"volume":101},{"isin":"OTHER"}])
def test_source_conflicts_are_atomic(changes):
    original=row()
    with pytest.raises(ProvenanceError,match="conflicting"):
        merge([original],[row(**changes)])
    assert original==row()


def test_duplicate_existing_rejected():
    with pytest.raises(ProvenanceError):
        merge([row(),row()],[])


def test_incorrect_series_rejected():
    with pytest.raises(ProvenanceError):
        merge([],[row(series="BE")])


def make_csv(tmp_path):
    p=tmp_path/"cm16JAN2023bhav.csv"
    p.write_text("SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY,TIMESTAMP,ISIN\nTCS,EQ,100,110,90,105,100,16-Jan-2023,INE467B01029\n")
    return p


def test_plain_csv_reuses_parser_and_own_source_hash(tmp_path):
    p=make_csv(tmp_path)
    before=sha(p)
    parsed=read_source(p,pd.to_datetime(["2023-01-16"]))
    assert parsed["pilot_rows"][0]["close"]==105.
    assert sha(p)==before
    assert not provenance(p,parsed,tmp_path)["accepted"]


def test_corrupt_zip_fails(tmp_path):
    p=tmp_path/"cm16JAN2023bhav.csv.zip";p.write_bytes(b"not an archive")
    with pytest.raises(zipfile.BadZipFile):
        read_source(p,pd.to_datetime(["2023-01-16"]))


def test_missing_trading_session_rejected(tmp_path):
    p=make_csv(tmp_path)
    with pytest.raises(ProvenanceError):
        read_source(p,pd.to_datetime(["2023-01-17"]))


def test_adjustment_factors_not_shared_across_dates():
    from research.nse_provenance_stage25.controls import compare_units
    raw={k:row()[k] for k in ("open","high","low","close","volume")}
    adjusted={k:(v/2 if k!="volume" else 2*v) for k,v in raw.items()}
    assert not compare_units(adjusted,raw)["price_match"]
    assert compare_units(raw,raw)["price_match"]
    assert len(merge([],[row(date="2023-01-16"),row(date="2023-06-15",close=106.)]))==2


def test_no_unauthorized_fill_certification(tmp_path):
    store=RecoveryStore(tmp_path)
    with pytest.raises(ProvenanceError,match="no fill"):
        store.read("TCS","2023-01-16","execution_price")


def test_dataset_version_change_fails(tmp_path):
    panel=tmp_path/"exchange_reference_panel.parquet"
    pd.DataFrame([row(official_reference_price_verified=True)]).to_parquet(panel)
    save(tmp_path/"source_manifest.json",[])
    save(tmp_path/"completion_receipt.json",{"output_sha256":{p.name:sha(p) for p in (panel,tmp_path/"source_manifest.json")}})
    panel.write_bytes(b"changed dataset")
    with pytest.raises(ProvenanceError,match="version/hash"):
        RecoveryStore(tmp_path).read("TCS","2023-01-16")


def test_new_version_protects_old_outputs(tmp_path):
    d=tmp_path/"outputs/nse_a3_4_stage2_5d/v1";d.mkdir(parents=True)
    p=d/"panel.parquet";p.write_bytes(b"old")
    original=inventory(tmp_path,"v2")
    assert original[str(p.relative_to(tmp_path))]==sha(p)


@pytest.mark.parametrize("version",["../v1","v0","v1/../../src"])
def test_unsafe_version_rejected(tmp_path,version):
    with pytest.raises(ValueError):
        run(tmp_path,version)
