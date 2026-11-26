import csv
import io
import json
from pathlib import Path
import zipfile

import pandas as pd

from research.nse_manual_bhavcopy.parser import parse,PILOTS
from research.nse_manual_bhavcopy.importer import check_metadata
from research.nse_price_stage25c.verification import FILES
from research.nse_provenance_stage25.pipeline import sha
from research.nse_provenance_stage25.controls import ProvenanceError

STATES=("OFFICIAL_REFERENCE_PRICE_VERIFIED","ADJUSTED_ANALYTICAL_RETURN_VERIFIED","CORPORATE_ACTION_RECONCILIATION_PENDING","UNVERIFIED","REJECTED")


def read_source(path,sessions):
    """Reuse the tested ZIP parser for plain legacy CSV via an in-memory wrapper.

    Plain CSV origin is not inferred from wrapping, and its OWN hash is bound.
    """
    path=Path(path)
    if path.stat().st_size>8_000_000:
        raise ProvenanceError("input exceeds bounded source size")
    payload=path.read_bytes()
    if path.name.endswith(".csv.zip"):
        name=path.name
    elif path.name.endswith(".csv"):
        name=path.name+".zip"
        output=io.BytesIO()
        with zipfile.ZipFile(output,"w",compression=zipfile.ZIP_DEFLATED) as archive:
            archive.writestr(path.name,payload)
        payload=output.getvalue()
    else:
        raise ProvenanceError("only final legacy ZIP or CSV inputs supported")
    parsed=parse(payload,name,sessions=sessions)
    if parsed["schema"]!="NSE_CM_LEGACY_CSV_v1":
        raise ProvenanceError("pilot is legacy 2017-2023 only")
    if not "2017-01-01"<=parsed["session"]<="2023-12-31":
        raise ProvenanceError("outside authorized recovery period")
    return parsed


def provenance(path,parsed,root):
    path=Path(path)
    # Exact old independently inspected files; changing flags cannot add one.
    if path.name in FILES and sha(path)==FILES[path.name][1]:
        reference=Path(root)/"outputs/nse_a3_4_stage2_5c/v1/certification_manifest.json"
        manifest=json.loads(reference.read_text())
        old=[r for r in manifest["records"] if r["source_sha256"]==sha(path)]
        if len(old)!=5:
            raise ProvenanceError("prior source has no five-row audit trail")
        return {"accepted":True,"scope":"USER_IDENTIFIED_NSE_ORIGIN_HASH_BOUND_STAGE25C_NOT_INDEPENDENT_DOWNLOAD_AUTHENTICATION","source_url":"https://www.nseindia.com/all-reports#cr_equity_archives","download_date":None,"evidence_reference":str(reference),"evidence_sha256":sha(reference)}
    side=Path(str(path)+".provenance.json")
    if not side.exists():
        return {"accepted":False,"scope":"MISSING_SOURCE_PROVENANCE","source_url":None,"download_date":None,"evidence_reference":None,"evidence_sha256":None}
    meta=json.loads(side.read_text())
    accepted,scope=check_metadata(meta,path,parsed["session"])
    return {"accepted":accepted,"scope":scope,"source_url":meta.get("source_url"),"download_date":meta.get("download_date"),"evidence_reference":str(side),"evidence_sha256":sha(side)}


def merge(existing,incoming):
    """Whole-batch atomic validation; no last-writer-wins or series substitution."""
    result={ (r["symbol"],r["date"],r["series"]):dict(r) for r in existing }
    if len(result)!=len(existing):
        raise ProvenanceError("existing dataset contains duplicate keys")
    for row in incoming:
        if row["series"]!="EQ" or row["symbol"] not in PILOTS:
            raise ProvenanceError("incorrect series/instrument")
        key=(row["symbol"],row["date"],row["series"])
        if key in result:
            before=result[key]
            fields=("open","high","low","close","volume","isin")
            if any(before[f]!=row[f] for f in fields):
                raise ProvenanceError(f"conflicting source records at {key}; no panel written")
            # Identical observations coalesce without replacing their source.
            before["corroborating_sha256"]=sorted(set(before.get("corroborating_sha256",[])+[row["source_sha256"]]))
        else:
            result[key]=dict(row)
    return [result[k] for k in sorted(result)]


class RecoveryStore:
    def __init__(self,run_dir):
        self.run=Path(run_dir)

    def read(self,symbol,date,capability="official_reference_price"):
        if capability!="official_reference_price":
            raise ProvenanceError("no fill/return/full-history certification")
        receipt=json.loads((self.run/"completion_receipt.json").read_text())
        for name in ("exchange_reference_panel.parquet","source_manifest.json"):
            if sha(self.run/name)!=receipt["output_sha256"][name]:
                raise ProvenanceError("dataset version/hash changed")
        panel=pd.read_parquet(self.run/"exchange_reference_panel.parquet")
        selected=panel[(panel.symbol==symbol)&(panel.date==date)]
        if len(selected)!=1 or not selected.iloc[0].official_reference_price_verified:
            raise ProvenanceError("no verified reference on exact requested session; no fill forward")
        r=selected.iloc[0]
        sources=json.loads((self.run/"source_manifest.json").read_text())
        source=next(s for s in sources if s.get("sha256")==r.source_sha256)
        path=Path(source["path"])
        if not path.is_file() or sha(path)!=source["sha256"]:
            raise ProvenanceError("source missing/changed")
        proof=source["provenance"]
        if proof["evidence_reference"] and sha(proof["evidence_reference"])!=proof["evidence_sha256"]:
            raise ProvenanceError("source provenance changed")
        return r.copy()
