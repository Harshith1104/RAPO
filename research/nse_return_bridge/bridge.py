from dataclasses import dataclass
import json
import math
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd

from research.nse_recovery_stage25d.batch import read_source,provenance
from research.nse_provenance_stage25.controls import ProvenanceError
from research.nse_provenance_stage25.pipeline import sha
from research_pipeline.quality import _nse_sessions

KINDS=("split_bonus_adjusted_price_return","dividend_entitlement_total_return")
UNSUPPORTED={"rights","demerger","merger","capital_reduction","suspension","unresolved_identity"}


def pilot_sessions():
    return _nse_sessions("2023-06-08","2023-06-30")


def return_math(previous_close,current_close,*,share_multiplier=1.,dividend_per_old_share=0.,kind):
    """Numerical arithmetic only. Does not certify prices, events or availability."""
    values=(previous_close,current_close,share_multiplier,dividend_per_old_share)
    if kind not in KINDS or not all(math.isfinite(x) for x in values) or min(previous_close,current_close,share_multiplier)<=0 or dividend_per_old_share<0:
        raise ProvenanceError("invalid return type/price/share/dividend units")
    dividend=dividend_per_old_share if kind=="dividend_entitlement_total_return" else 0.
    return (share_multiplier*current_close+dividend)/previous_close-1


def validate_pair(previous,current,sessions):
    a,b=pd.Timestamp(previous["session"]),pd.Timestamp(current["session"])
    clock=pd.DatetimeIndex(sessions)
    if a not in clock or b not in clock or clock.get_loc(b)!=clock.get_loc(a)+1:
        raise ProvenanceError("both endpoints must be adjacent canonical trading sessions")
    if previous["symbol"]!=current["symbol"] or previous["series"]!="EQ" or current["series"]!="EQ":
        raise ProvenanceError("instrument/series mismatch")


def evaluate_review(review,previous,current,kind):
    """Review content must come from hash-bound independent source documents.

    This validates structure/arithmetic; truth/completeness of manually reviewed
    official evidence remains a documented human review responsibility.
    """
    a,b=previous["session"],current["session"]
    required={"split","bonus","rights","demerger","merger","capital_reduction","identity"}
    if kind=="dividend_entitlement_total_return":required.add("dividend")
    if review["symbol"]!=previous["symbol"] or review["interval_start"]>a or review["interval_end"]<b or not required.issubset(review["covered_event_types"]):
        raise ProvenanceError("action/identity evidence coverage incomplete")
    multiplier=1.;cash=0.
    identity_same=previous["isin"]==current["isin"]
    identity_resolved=identity_same
    for event in review["events"]:
        if "effective_session" not in event:raise ProvenanceError("record date alone cannot replace an effective/ex-date")
        if not a<event["effective_session"]<=b:continue
        if event["kind"] in UNSUPPORTED:
            raise ProvenanceError("complex action requires separate reviewed methodology")
        if event["kind"] in ("split","bonus"):
            m=float(event["share_multiplier"])
            if not math.isfinite(m) or m<=0:raise ProvenanceError("invalid share multiplier")
            multiplier*=m
        elif event["kind"]=="dividend":
            if kind=="dividend_entitlement_total_return":
                if event.get("basis")!="INR_per_pre_interval_share" or "entitlement_reference" not in event:
                    raise ProvenanceError("dividend entitlement/basis not established")
                d=float(event["cash_per_old_share"])
                if not math.isfinite(d) or d<0:raise ProvenanceError("invalid dividend")
                cash+=d
        elif event["kind"]=="identity":
            if event.get("old_isin")==previous["isin"] and event.get("new_isin")==current["isin"]:
                identity_resolved=True
        else:
            raise ProvenanceError("unknown event cannot imply no action")
    if not identity_resolved:raise ProvenanceError("ISIN changed without evidenced identity mapping")
    return multiplier,cash


def reviewed_sources(path):
    """No `verified=true` shortcut: bind a structured human review to documents."""
    path=Path(path)
    review=json.loads(path.read_text())
    if review.get("schema_version")!="return-action-review-v1" or not review.get("reviewed_by") or not review.get("reviewed_on") or review.get("coverage_assertion")!="complete_official_event_review_for_interval":
        raise ProvenanceError("missing explicit dated completeness review")
    if not review.get("sources"):raise ProvenanceError("no independent action documents")
    allowed={"nsearchives.nseindia.com","archives.nseindia.com","www.nseindia.com","www.tcs.com","www.ril.com","www.hdfc.bank.in","www.icici.bank.in","www.infosys.com"}
    for source in review["sources"]:
        url=urlparse(source["source_url"])
        doc=Path(source["path"])
        if not doc.is_absolute():doc=path.parent/doc
        if url.scheme!="https" or url.hostname not in allowed or not doc.is_file() or sha(doc)!=source["sha256"]:
            raise ProvenanceError("action evidence source/hash unsupported or missing")
        if source.get("role") not in ("official_action_history","issuer_notice","identity_master"):
            raise ProvenanceError("vendor adjustment tables are not independent event evidence")
    return review


def certify_files(root,previous_path,current_path,symbol,review_path,kind,*,sessions=None):
    """Reparse original prices, bind provenance and derive exact one-day value."""
    if kind not in KINDS:raise ProvenanceError("unknown return capability")
    root=Path(root);clock=pd.DatetimeIndex(sessions if sessions is not None else _nse_sessions("2023-01-01","2023-12-31"))
    quotes=[];evidence=[]
    for file in (previous_path,current_path):
        parsed=read_source(file,clock)
        proof=provenance(file,parsed,root)
        if not proof["accepted"]:raise ProvenanceError("endpoint lacks source-bound provenance")
        selected=[q for q in parsed["pilot_rows"] if q["symbol"]==symbol]
        if len(selected)!=1:raise ProvenanceError("missing/ambiguous EQ endpoint")
        quotes.append(dict(selected[0],session=parsed["session"]))
        evidence.append({"path":str(file),"sha256":sha(file),"provenance":proof})
    validate_pair(*quotes,clock)
    review=reviewed_sources(review_path)
    m,d=evaluate_review(review,*quotes,kind)
    value=return_math(quotes[0]["close"],quotes[1]["close"],share_multiplier=m,dividend_per_old_share=d,kind=kind)
    session=pd.Timestamp(quotes[1]["session"]);pos=clock.get_loc(session)
    if pos+1>=len(clock):raise ProvenanceError("no later conservative availability session")
    return {"symbol":symbol,"date":quotes[1]["session"],"previous_session":quotes[0]["session"],"status":"VERIFIED_ANALYTICAL_RETURN","capability":kind,"daily_return":value,"units":"decimal_simple_return_per_session","share_multiplier":m,"dividend_per_old_share_used":d,"price_endpoints":quotes,"source_evidence":evidence,"action_review_path":str(review_path),"action_review_sha256":sha(review_path),"available_not_before_session_close":str(clock[pos+1].date()),"availability_scope":"conservative research convention, not certified historical release/revision vintage","certification_scope":"one pair, instrument and explicitly named return definition; independently derived from supplied references, not a verified trading fill or full series","independent_numeric_reference_crosscheck":"NOT_CLAIMED_UNLESS_SEPARATELY_SUPPLIED","payment_scope":"entitlement return, not cash receipt/reinvestment/tax accounting","historical_forecasting_authorized":False}


def require_historical_sample(frame,minimum=126):
    if frame.empty or "status" not in frame or not frame.status.eq("VERIFIED_ANALYTICAL_RETURN").all():
        raise ProvenanceError("no verified analytical return sample")
    if frame.groupby("symbol").size().min()<minimum:
        raise ProvenanceError("insufficient model-specific training sample")
    raise ProvenanceError("sample length alone is not authorization: universe, chronology, features and versioned gate review still required")
