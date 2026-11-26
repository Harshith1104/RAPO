import json
from pathlib import Path

import pandas as pd
import pytest

from research.nse_return_bridge.bridge import return_math,validate_pair,evaluate_review,reviewed_sources,pilot_sessions,certify_files,require_historical_sample
from research.nse_provenance_stage25.controls import ProvenanceError
from research.nse_provenance_stage25.pipeline import sha


def quote(day,close=100,isin="INE467B01029"):
    return dict(session=day,symbol="TCS",series="EQ",isin=isin,close=close)


def review(events=None):
    return dict(symbol="TCS",interval_start="2023-06-08",interval_end="2023-06-30",covered_event_types=["split","bonus","rights","demerger","merger","capital_reduction","identity","dividend"],events=events or [])


def test_pilot_holiday_and_adjacency():
    c=pilot_sessions()
    assert len(c)==16
    assert pd.Timestamp("2023-06-29") not in c
    validate_pair(quote("2023-06-28"),quote("2023-06-30"),c)
    with pytest.raises(ProvenanceError):validate_pair(quote("2023-06-14"),quote("2023-06-16"),c)


def test_isolated_actual_dates_not_one_session():
    with pytest.raises(ProvenanceError):validate_pair(quote("2023-01-16"),quote("2023-06-15"),pd.bdate_range("2023-01-01","2023-06-30"))


def test_price_return_excludes_dividend_total_return_includes():
    assert return_math(100,98,dividend_per_old_share=2,kind="split_bonus_adjusted_price_return")==pytest.approx(-.02)
    assert return_math(100,98,dividend_per_old_share=2,kind="dividend_entitlement_total_return")==0


def test_split_and_bonus_unit_math():
    assert return_math(100,50,share_multiplier=2,kind="split_bonus_adjusted_price_return")==0
    assert return_math(110,100,share_multiplier=1.1,kind="split_bonus_adjusted_price_return")==pytest.approx(0)


@pytest.mark.parametrize("bad",[0,-1,float("nan"),float("inf")])
def test_invalid_prices_rejected(bad):
    with pytest.raises(ProvenanceError):return_math(bad,100,kind="split_bonus_adjusted_price_return")


def test_no_action_is_a_coverage_claim_not_empty_vendor_list():
    r=review();r["covered_event_types"]=["split"]
    with pytest.raises(ProvenanceError):evaluate_review(r,quote("2023-06-14"),quote("2023-06-15"),"split_bonus_adjusted_price_return")


def test_record_date_does_not_substitute_effective_date():
    r=review([dict(kind="dividend",record_date="2023-06-15",cash_per_old_share=24)])
    with pytest.raises(ProvenanceError):evaluate_review(r,quote("2023-06-14"),quote("2023-06-15"),"dividend_entitlement_total_return")


def test_dividend_price_capability_no_payment_date_required():
    r=review([dict(kind="dividend",effective_session="2023-06-15",cash_per_old_share=24,basis="INR_per_pre_interval_share",entitlement_reference="synthetic test only")])
    assert evaluate_review(r,quote("2023-06-14"),quote("2023-06-15"),"dividend_entitlement_total_return")== (1.,24.)
    assert evaluate_review(r,quote("2023-06-14"),quote("2023-06-15"),"split_bonus_adjusted_price_return")== (1.,0.)


def test_complex_actions_and_identity_require_evidence():
    with pytest.raises(ProvenanceError):evaluate_review(review([dict(kind="demerger",effective_session="2023-06-15")]),quote("2023-06-14"),quote("2023-06-15"),"split_bonus_adjusted_price_return")
    with pytest.raises(ProvenanceError):evaluate_review(review(),quote("2023-06-14"),quote("2023-06-15",isin="INE040A01034"),"split_bonus_adjusted_price_return")


def test_review_flags_cannot_replace_documents(tmp_path):
    p=tmp_path/"review.json";p.write_text(json.dumps({"verified":True}))
    with pytest.raises(ProvenanceError):reviewed_sources(p)


def test_review_hash_mutation_detected(tmp_path):
    doc=tmp_path/"notice.txt";doc.write_text("SYNTHETIC_TEST_DOCUMENT_NOT_OFFICIAL")
    r=review();r.update(schema_version="return-action-review-v1",reviewed_by="synthetic unit test",reviewed_on="2026-10-22",coverage_assertion="complete_official_event_review_for_interval",sources=[dict(source_url="https://www.tcs.com/test-fixture",path=str(doc),sha256=sha(doc),role="issuer_notice")])
    path=tmp_path/"review.json";path.write_text(json.dumps(r))
    assert reviewed_sources(path)["symbol"]=="TCS"
    doc.write_text("changed")
    with pytest.raises(ProvenanceError):reviewed_sources(path)


def test_historical_sample_gate_never_length_only_authorization():
    with pytest.raises(ProvenanceError):require_historical_sample(pd.DataFrame())
    with pytest.raises(ProvenanceError,match="insufficient"):require_historical_sample(pd.DataFrame([dict(symbol="TCS",status="VERIFIED_ANALYTICAL_RETURN")]*15))
    with pytest.raises(ProvenanceError,match="authorization"):require_historical_sample(pd.DataFrame([dict(symbol="TCS",status="VERIFIED_ANALYTICAL_RETURN")]*126))


def test_historical_engine_still_blocks():
    from research.nse_forecast_a35.gates import historical_return_read
    root=Path(__file__).resolve().parents[3]
    with pytest.raises(ProvenanceError):historical_return_read(root,"TCS","2023-06-15")
