from pathlib import Path

import pandas as pd
import pytest

from research.nse_price_stage25c.verification import FILES,archive_check,sampled_capabilities,load_reference
from research.nse_manual_bhavcopy.importer import vendor_comparison
from research.nse_provenance_stage25.controls import ProvenanceError

ROOT=Path(__file__).resolve().parents[3]


@pytest.mark.parametrize("filename",list(FILES))
def test_supplied_hash_crc_layout_dates(filename):
    date,expected=FILES[filename]
    parsed,info=archive_check(ROOT/filename,expected,date)
    assert info["zip_crc"]=="PASS"
    assert info["internal_filename"]==filename[:-4]
    assert info["trailing_empty_column"]
    assert parsed["schema"]=="NSE_CM_LEGACY_CSV_v1"
    assert len(parsed["pilot_rows"])==5
    assert all(r["series"]=="EQ" and r["isin"] for r in parsed["pilot_rows"])


@pytest.mark.parametrize("filename",list(FILES))
def test_wrong_user_hash_fails(filename):
    date,_=FILES[filename]
    with pytest.raises(ProvenanceError,match="SHA256"):
        archive_check(ROOT/filename,"0"*64,date)


@pytest.mark.parametrize("filename",list(FILES))
def test_wrong_session_fails(filename):
    _,h=FILES[filename]
    with pytest.raises(ProvenanceError):
        archive_check(ROOT/filename,h,"2023-01-17")


@pytest.mark.parametrize("filename",list(FILES))
def test_real_sample_match_scope(filename):
    date,h=FILES[filename];parsed,_=archive_check(ROOT/filename,h,date)
    for quote in parsed["pilot_rows"]:
        c=vendor_comparison(ROOT,quote["symbol"],date,quote)
        expected=quote["symbol"] in ("ICICIBANK","INFY","TCS")
        assert c["price_match"]==expected
        assert c["volume_match"]==expected
        capabilities=sampled_capabilities(c)
        assert "execution_price" not in capabilities
        assert "total_return" not in capabilities
        assert ("vendor_sampled_OHLC_matches_reference_within_0.011_INR" in capabilities)==expected
        if quote["symbol"]=="HDFCBANK":
            assert c["median_vendor_price_over_exchange"]==pytest.approx(.5,abs=1e-7)
            assert c["volume_vendor_over_exchange"]==2
        if quote["symbol"]=="RELIANCE":
            assert .46<c["median_vendor_price_over_exchange"]<.47
            assert c["volume_vendor_over_exchange"]>2


@pytest.mark.parametrize("capability",["execution_price","total_return","analytical_return","whole_2017_2023"])
def test_no_unsupported_certification(capability):
    with pytest.raises(ProvenanceError,match="unsupported"):
        load_reference(ROOT,"TCS","2023-01-16",capability)


def test_raw_alias_is_not_unadjusted():
    from research_pipeline.loader import ResearchDataStore
    s=ResearchDataStore(ROOT/"FREE_NSE_DATA_MANIFEST.json")
    row=s.load_bars("HDFCBANK",start="2023-01-16",end="2023-01-16",as_of="2023-01-16").iloc[0]
    assert row.raw_close==row.close
    assert abs(row.raw_close-1585.30)>700


def test_reference_loader_is_date_scoped():
    # Explicit capability error precedes metadata/files: no unchecked fallback.
    with pytest.raises(ProvenanceError):
        load_reference(ROOT,"TCS","2017-01-02","execution_price")
