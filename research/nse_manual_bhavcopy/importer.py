from datetime import datetime,timezone
import json
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd

from research.nse_provenance_stage25.controls import ProvenanceError,compare_units
from research.nse_provenance_stage25.pipeline import sha,save
from research_pipeline.loader import ResearchDataStore
from .parser import parse,PILOTS


def discover(root):
    """Only explicit intake locations, not checkpoints or arbitrary ZIP contents."""
    root=Path(root)
    paths=list(root.glob("*bhav.csv.zip"))+list(root.glob("BhavCopy_NSE_CM_*.csv.zip"))
    intake=root/"research_data/manual_nse_bhavcopy"
    if intake.exists():
        paths+=list(intake.glob("*.zip"))
    return sorted(set(p.resolve() for p in paths))


def check_metadata(meta, path, session):
    """User attestation is recorded as such, never a digital authenticity proof."""
    if not meta:
        return False,"MISSING_SOURCE_URL_DOWNLOAD_DATE_AND_ATTESTATION"
    if meta.get("sha256")!=sha(path) or meta.get("trading_session")!=session:
        raise ProvenanceError("metadata hash/session does not bind supplied bytes")
    url=urlparse(meta.get("source_url",""))
    if url.scheme!="https" or url.hostname not in {"www.nseindia.com","nsearchives.nseindia.com","archives.nseindia.com"} or url.username or url.password or url.port or url.fragment or url.query:
        raise ProvenanceError("source must be an ordinary official NSE HTTPS URL")
    if Path(url.path).name!=path.name:
        raise ProvenanceError("source URL must identify exact archive, not a generic page")
    try:
        download=datetime.strptime(meta["download_date"],"%Y-%m-%d").date()
    except (KeyError,ValueError) as exc:
        raise ProvenanceError("download_date must be a truthful YYYY-MM-DD date") from exc
    if download<pd.Timestamp(session).date() or download>datetime.now(timezone.utc).date():
        raise ProvenanceError("download date precedes trading session or is in future")
    if meta.get("attestation")!="downloaded_unmodified_from_official_nse" or not str(meta.get("attested_by","")).strip():
        return False,"MISSING_EXPLICIT_ORIGIN_ATTESTATION"
    return True,"USER_ATTESTED_OFFICIAL_ORIGIN_NOT_CRYPTOGRAPHIC_AUTHENTICATION"


def vendor_comparison(root,symbol,session,quote):
    store=ResearchDataStore(Path(root)/"FREE_NSE_DATA_MANIFEST.json")
    d=store.load_bars(symbol,start=session,end=session,as_of=session)
    if d.empty:
        return {"status":"NO_QUALIFIED_VENDOR_ROW","reason":"do not extrapolate/reverse-adjust or extend the qualified dataset"}
    if len(d)!=1:
        raise ProvenanceError("ambiguous vendor row")
    row=d.iloc[0]
    result=compare_units(row,quote)
    result.update(status="MATCH" if result["price_match"] and result["volume_match"] else "DISCREPANCY_REQUIRES_ACTION_EVIDENCE",vendor_ohlc={f:float(row[f]) for f in ("open","high","low","close")},vendor_volume=float(row.volume),vendor_file_sha256=sha(store.metadata(symbol)["normalized_path"]))
    return result


def inspect_file(path,*,sessions):
    parsed=parse(Path(path).read_bytes(),Path(path).name,sessions=sessions)
    sidecar=Path(str(path)+".provenance.json")
    metadata=json.loads(sidecar.read_text()) if sidecar.exists() else None
    complete,reason=check_metadata(metadata,Path(path),parsed["session"])
    return {"path":str(Path(path).resolve()),"sha256":sha(path),"bytes":Path(path).stat().st_size,"metadata_path":str(sidecar) if sidecar.exists() else None,"metadata_sha256":sha(sidecar) if sidecar.exists() else None,"source_url":metadata.get("source_url") if metadata else None,"download_date":metadata.get("download_date") if metadata else None,"metadata":metadata,"origin_accepted":complete,"origin_status":reason,"parsed":parsed}


def certify(imported,spec_verified):
    """No arbitrary verified flag: require bound provenance and reviewed spec."""
    rows=[]
    for f in imported:
        if "parsed" not in f:
            continue
        for row in f["parsed"]["pilot_rows"]:
            accepted=f["origin_accepted"] and spec_verified
            rows.append({"symbol":row["symbol"],"date":f["parsed"]["session"],"status":"VERIFIED_EXECUTABLE_PRICE" if accepted else "PARTIALLY_VERIFIED","capabilities":["official_daily_price_record"] if accepted else [],"source_file":f["path"],"source_sha256":f["sha256"],"source_url":f["source_url"],"download_date":f["download_date"],"schema":f["parsed"]["schema"],"quote":row,"reason":"exact attested official daily row only; no fillability/portfolio permission" if accepted else "structural validation only; source provenance or authoritative spec verification incomplete","historical_simulation_gate":"UNCHANGED_BLOCKED"})
    return rows


class ManualEvidenceStore:
    def __init__(self,root,run_dir):
        self.root=Path(root)
        self.run=Path(run_dir)

    def load(self,symbol,session,capability):
        if capability!="official_daily_price_record":
            raise ProvenanceError("execution simulation, total returns and analytical chains are not granted")
        receipt=json.loads((self.run/"completion_receipt.json").read_text())
        for name in ("imports.json","certification_manifest.json","specification_review.json"):
            if sha(self.run/name)!=receipt["output_sha256"][name]:
                raise ProvenanceError("saved evidence manifest changed")
        imports=json.loads((self.run/"imports.json").read_text())
        spec=json.loads((self.run/"specification_review.json").read_text())
        matches=[]
        from research_pipeline.quality import _nse_sessions,NSE_SPECIAL_SESSIONS
        date=pd.Timestamp(session)
        sessions=_nse_sessions(str(date.date()),str(date.date())).union(pd.DatetimeIndex([x for x in NSE_SPECIAL_SESSIONS if x==date]))
        for f in imports:
            if "parsed" not in f or f["parsed"]["session"]!=session:
                continue
            if sha(f["path"])!=f["sha256"] or not f.get("metadata_path") or sha(f["metadata_path"])!=f["metadata_sha256"]:
                raise ProvenanceError("missing/changed evidence or provenance sidecar")
            checked=inspect_file(f["path"],sessions=sessions)
            for row in certify([checked],spec["field_semantics_verified"]):
                if row["symbol"]==symbol and row["capabilities"]:
                    matches.append(row["quote"])
        if len(matches)!=1:
            raise ProvenanceError("no unique sufficiently supported instrument/date capability")
        return matches[0]
