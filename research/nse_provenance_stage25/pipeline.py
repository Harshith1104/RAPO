from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import shutil
import urllib.request
import zipfile

import numpy as np
import pandas as pd

from research_pipeline.loader import ResearchDataStore
from research_pipeline.quality import _nse_sessions, NSE_SPECIAL_SESSIONS
from research.nse_alpha_stage1.data import validate_adjusted_bars
from .controls import valid_bar, compare_units, ProvenanceError

PILOT=("RELIANCE","HDFCBANK","ICICIBANK","INFY","TCS")
OUT="outputs/nse_a3_4_stage2_5/v1"


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path,value):
    Path(path).write_text(json.dumps(value,indent=2,default=str,allow_nan=False)+"\n")


def inventory(root):
    paths=[]
    for directory in ("src","tests","research","research_pipeline","outputs","hft_engine","research_data"):
        for p in (root/directory).rglob("*"):
            rel=p.relative_to(root)
            if not p.is_file() or "__pycache__" in rel.parts or any(s.startswith("build") for s in rel.parts):
                continue
            if "nse_provenance_stage25" in rel.parts or "nse_a3_4_stage2_5" in rel.parts:
                continue
            paths.append(p)
    paths += [p for p in root.iterdir() if p.is_file() and p.suffix in (".json",".md",".csv",".py") and not p.name.startswith(("A3_4_STAGE2_5_","run_nse_stage25"))]
    return {str(p.relative_to(root)):sha(p) for p in sorted(set(paths))}


def preserve(root,before):
    bad=[p for p,h in before.items() if not (root/p).is_file() or sha(root/p)!=h]
    if bad:
        raise ProvenanceError(f"prior artifacts changed: {bad}")
    return len(before)


def clock():
    result=_nse_sessions("2017-01-01","2023-12-31")
    return result.union(pd.DatetimeIndex([s for s in NSE_SPECIAL_SESSIONS if pd.Timestamp("2017-01-01")<=s<=pd.Timestamp("2023-12-31")])).sort_values().rename("session")


def prepare(root):
    out=root/OUT
    if not out.exists():
        before=inventory(root)
        out.mkdir(parents=True)
        save(out/"protected_inventory.json",{"schema_version":"stage25-freeze-v1","created_at_utc":datetime.now(timezone.utc).isoformat(),"protected_hashes":before,"research_window":["2017-01-01","2023-12-31"],"pilots":PILOT,"max_official_files":12,"max_consecutive_failures":3,"timeout_seconds":8,"max_file_bytes":2000000,"no_holdout_evaluation":True})
    frozen=json.loads((out/"protected_inventory.json").read_text())
    preserve(root,frozen["protected_hashes"])
    return out,frozen


def sample_dates(frames,actions,sessions):
    reasons={}
    def add(symbol,date,why):
        date=pd.Timestamp(date)
        if date not in sessions:
            return
        reasons.setdefault((symbol,date),set()).add(why)
    for symbol,d in frames.items():
        add(symbol,"2022-07-27","normal_session")
        add(symbol,"2020-03-23","market_stress")
        r=d.close.pct_change(fill_method=None)
        for date in r.abs().nlargest(2).index:
            add(symbol,date,"largest_vendor_close_change_diagnostic_only")
        for date in sessions.difference(d.index):
            add(symbol,date,"missing_vendor_session_not_assumed_suspension")
        a=actions[actions.Symbol.eq(symbol)]
        for _,row in a[a.Action_Type.isin(["SPLIT","BONUS","RIGHTS","DEMERGER"])].iterrows():
            date=pd.Timestamp(row.Ex_Date)
            add(symbol,date,"vendor_"+row.Action_Type.lower()+"_exdate")
            pos=sessions.get_indexer([date])[0]
            if pos>0:
                add(symbol,sessions[pos-1],"pre_"+row.Action_Type.lower())
        dividend=a[a.Action_Type.eq("DIVIDEND")].sort_values("Ex_Date").head(1)
        for _,row in dividend.iterrows():
            add(symbol,row.Ex_Date,"vendor_dividend_exdate")
    return reasons


def official_url(date):
    # Legacy pre-2024 bhavcopy route. Never query a later exposed result window.
    date=pd.Timestamp(date)
    month=("JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC")[date.month-1]
    name=f"cm{date.day:02d}{month}{date.year}bhav.csv.zip"
    return f"https://nsearchives.nseindia.com/content/historical/EQUITIES/{date.year}/{month}/{name}"


def parse_bhavcopy(payload,date):
    archive=zipfile.ZipFile(io.BytesIO(payload))
    names=[n for n in archive.namelist() if n.lower().endswith(".csv")]
    if len(names)!=1 or archive.getinfo(names[0]).file_size>10000000:
        raise ProvenanceError("unexpected/oversized archive")
    d=pd.read_csv(io.BytesIO(archive.read(names[0])))
    required={"SYMBOL","SERIES","OPEN","HIGH","LOW","CLOSE","TOTTRDQTY","TIMESTAMP","ISIN"}
    if not required.issubset(d.columns):
        raise ProvenanceError("missing exchange columns")
    d=d[d.SYMBOL.isin(PILOT)&d.SERIES.eq("EQ")].copy()
    if d.SYMBOL.duplicated().any() or not pd.to_datetime(d.TIMESTAMP,format="%d-%b-%Y").eq(pd.Timestamp(date)).all():
        raise ProvenanceError("duplicate quote or wrong session")
    return d


def fetch_bounded(out,dates):
    path=out/"official_fetch_receipt.json"
    if path.exists():
        return json.loads(path.read_text())
    receipt={"schema_version":"bounded-official-fetch-v1","at_utc":datetime.now(timezone.utc).isoformat(),"requests":[],"policy":"NSE personal/noncommercial educational accurate archival download, attribution required; no redistribution authority inferred","license_url":"https://www.nseindia.com/static/nse-copyright","restrictions_bypassed":False}
    failed=0
    for date in dates[:12]:
        item={"date":str(pd.Timestamp(date).date()),"url":official_url(date),"retrieval_started_utc":datetime.now(timezone.utc).isoformat(),"source_publication_timestamp":None}
        if failed>=3:
            item.update(status="NOT_ATTEMPTED_CIRCUIT_BREAKER",reason="three consecutive ordinary archive fetch failures; no mirrors/cookie/proxy bypass")
        else:
            try:
                with urllib.request.urlopen(item["url"],timeout=8) as response:
                    payload=response.read(2000001)
                    item.update(http_status=response.status,server_date_header=response.headers.get("Date"),last_modified_header=response.headers.get("Last-Modified"),final_url=response.url)
                if len(payload)>2000000:
                    raise ProvenanceError("bounded response exceeds 2 MB")
                selected=parse_bhavcopy(payload,date)
                p=out/(pd.Timestamp(date).strftime("%Y%m%d")+"_official.zip")
                p.write_bytes(payload)  # Exact source bytes, not an edited source extract.
                item.update(status="PARSED_OFFICIAL_ARCHIVE",bytes=len(payload),sha256=sha(p),path=str(p),pilot_rows=len(selected))
                failed=0
            except Exception as error:
                item.update(status="NOT_VERIFIED",reason=f"{type(error).__name__}: {error}")
                failed+=1
        item["retrieval_finished_utc"]=datetime.now(timezone.utc).isoformat()
        receipt["requests"].append(item)
        save(path,receipt)
    receipt["not_scheduled_dates"]=max(0,len(dates)-12)
    save(path,receipt)
    return receipt


def build(root,out):
    store=ResearchDataStore(root/"FREE_NSE_DATA_MANIFEST.json")
    sessions=clock()
    frames={s:store.load_bars(s,start="2017-01-01",end="2023-12-31",as_of="2023-12-31").set_index("date").sort_index() for s in PILOT}
    vendor_receipt_path=root/"research_data/manifests/indian_daily_download_receipt.json"
    vendor_receipt=json.loads(vendor_receipt_path.read_text())
    master_path=root/"research_data/raw/indian_daily/CORPORATE_ACTIONS/corporate_actions.parquet"
    master=pd.read_parquet(master_path)
    actions=master[master.Symbol.isin(PILOT)&master.Ex_Date.astype(str).between("2017-01-01","2023-12-31")].copy()
    samples=sample_dates(frames,actions,sessions)
    preferred=pd.to_datetime(["2019-09-18","2019-09-19","2018-05-30","2018-05-31","2018-09-03","2018-09-04","2017-06-19","2017-06-20","2017-09-06","2017-09-07","2020-03-23","2022-07-27"])
    dates=list(preferred)+[d for d in sorted({k[1] for k in samples}) if d not in preferred]
    disk=shutil.disk_usage(root)
    if disk.free<100000000:
        raise ProvenanceError("insufficient free disk for bounded pilot")
    save(out/"storage_check.json",{"free_bytes_before":disk.free,"bounded_download_limit_bytes":24000000,"existing_pilot_normalized_bytes":sum(Path(store.metadata(s)["normalized_path"]).stat().st_size for s in PILOT),"duplicate_vendor_storage":False})
    receipt=fetch_bounded(out,dates)
    official={}
    for request in receipt["requests"]:
        if request["status"]=="PARSED_OFFICIAL_ARCHIVE":
            payload=Path(request["path"]).read_bytes()
            if sha(request["path"])!=request["sha256"]:
                raise ProvenanceError("official receipt hash mismatch")
            for _,r in parse_bhavcopy(payload,request["date"]).iterrows():
                official[(r.SYMBOL,pd.Timestamp(request["date"]))]=({"open":float(r.OPEN),"high":float(r.HIGH),"low":float(r.LOW),"close":float(r.CLOSE),"volume":float(r.TOTTRDQTY),"isin":r.ISIN},request)
    rows,comparisons,analytic_records,source_records=[],[],[],[]
    for symbol,d in frames.items():
        meta=store.metadata(symbol)
        dataset_sha=sha(meta["normalized_path"])
        source_file=next(item for item in vendor_receipt["files"] if item["source_path"]==f"data/NSE/{symbol}_NS.parquet")
        returns,flags=validate_adjusted_bars(d,sessions)
        unhandled=actions[(actions.Symbol==symbol)&actions.Action_Type.isin(["RIGHTS","DEMERGER","OTHER"])].Ex_Date
        returns.loc[returns.index.isin(pd.to_datetime(unhandled))]=np.nan
        for date in sessions:
            present=date in d.index
            row=d.loc[date] if present else None
            valid=present and valid_bar(row)
            action_candidates=actions[(actions.Symbol==symbol)&pd.to_datetime(actions.Ex_Date).eq(date)]
            record={"symbol":symbol,"date":str(date.date()),"source_id":"aswinv90_indian_market_historical_data","source_url":source_file["url"],"normalized_path":meta["normalized_path"],"dataset_sha256":dataset_sha,"source_file_sha256":source_file["sha256"],"status":"PARTIALLY_VERIFIED" if valid and pd.notna(returns.loc[date]) else ("UNVERIFIED" if valid else "REJECTED"),"capabilities":[],"vendor_internal_analytical_return_ok":bool(valid and pd.notna(returns.loc[date])),"analytical_return_independently_verified":False,"executable_price_verified":False,"volume_unit_verified":False,"total_return_verified":False,"source_timestamp":None,"source_retrieved_at_utc":vendor_receipt["downloaded_at"],"data_license":"supplier NON-COMMERCIAL RESEARCH AND PERSONAL USE LICENSE; upstream exchange rights not sublicensed by inference","retrieval_reference":str(vendor_receipt_path.relative_to(root)),"evidence_reference":[str(vendor_receipt_path.relative_to(root)),"vendor internal arithmetic only"],"official_price_evidence":None,"official_candidate_url":official_url(date),"corporate_action_effective_dates_UNVERIFIED":[str(a.Ex_Date) for a in action_candidates.itertuples()],"adjustment_factor_independently_supported":None,"confidence":"internal arithmetic only, low independent price confidence" if valid else "rejected quote","reason":"vendor internal adjustment arithmetic only; not independently verified exchange return" if valid else "missing/invalid quote, not proof of suspension","price_unit":"UPSTREAM_ADJUSTMENT_CHAIN_UNVERIFIED","requested_pilot_reasons":sorted(samples.get((symbol,date),set()))}
            if valid:
                for field in ("open","high","low","close","volume"):
                    record["vendor_"+field]=float(row[field])
            if (symbol,date) in official:
                quote,request=official[(symbol,date)]
                comp=compare_units(row,quote) if valid else {"valid":False,"price_match":False,"volume_match":False,"reason":"vendor missing/invalid"}
                comparisons.append({"symbol":symbol,"date":str(date.date()),**comp,"official":quote,"vendor_ohlc":{f:float(row[f]) for f in ("open","high","low","close")} if valid else None,"url":request["url"]})
                # The official cash row is independent of any vendor adjustment.
                if valid_bar(quote):
                    record.update(status="VERIFIED_EXECUTABLE_PRICE",executable_price_verified=True,volume_unit_verified=True,price_unit="INR_per_session_share",capabilities=["execution_price"],official_quote=quote,official_source_path=request["path"],official_sha256=request["sha256"],official_url=request["url"],official_record_isin=quote["isin"],vendor_price_matches=comp["price_match"],vendor_volume_matches=comp["volume_match"],evidence_reference=[request["url"]],reason="only exact official cash row is price-verified; does not prove execution liquidity, fillability or vendor equivalence")
            rows.append(record)
            if valid and pd.notna(returns.loc[date]):
                analytic_records.append({"symbol":symbol,"date":str(date.date()),"vendor_adjusted_analytical_return_INTERNAL_ONLY":float(returns.loc[date]),"certified_total_return":None})
        meta=store.metadata(symbol)
        source_records.append({"symbol":symbol,"metadata":meta,"normalized_sha256":sha(meta["normalized_path"]),"original_source_sha256_as_catalogued":meta["sha256"]})
    manifest={"schema_version":"stage25-capability-certification-v1","review_at_utc":datetime.now(timezone.utc).isoformat(),"scope":"five-stock 2017-2023 session grid; no 2024-25 performance evaluation","status_vocabulary":["VERIFIED_EXECUTABLE_PRICE","VERIFIED_ANALYTICAL_RETURN","PARTIALLY_VERIFIED","UNVERIFIED","REJECTED"],"capability_policy":"flags are display only; strict loader derives execution capability from parsed official bytes and checksum; no vendor inversion; verified analytical capability unavailable without independent adjustment-chain evidence","rights":"NSE copyright educational/noncommercial attribution only; no redistribution/commercial right inferred; supplier licence remains applicable","records":rows,"sources":source_records,"corporate_action_master_sha256":sha(master_path),"official_fetch_receipt_sha256":sha(out/"official_fetch_receipt.json"),"authoritative_review_sha256":sha(root/"research/nse_provenance_stage25/evidence.json")}
    save(out/"certification_manifest.json",manifest)
    save(out/"representative_pilot_records.json",[r for r in rows if r["requested_pilot_reasons"]])
    pd.DataFrame(analytic_records).to_parquet(out/"vendor_analytical_returns_INTERNAL_ONLY.parquet")
    pd.DataFrame([{k:v for k,v in r.items() if not isinstance(v,(dict,list))} for r in rows]).to_csv(out/"certification_summary.csv",index=False)
    save(out/"official_vendor_comparisons.json",comparisons)
    actions.to_csv(out/"vendor_action_candidates_UNVERIFIED.csv",index=False)
    anomalies=[]
    for _,r in actions.iterrows():
        # Preserve full Purpose: numeric action fields can omit mixed legs.
        import re
        amounts=[float(s) for s in re.findall(r"Rs\.?\s*([0-9]+(?:\.[0-9]+)?)",str(r.Purpose),re.I)]
        anomalies.append({"symbol":r.Symbol,"date":str(r.Ex_Date),"kind":r.Action_Type,"purpose":r.Purpose,"numeric_field":str(r.Ratio_or_Amount),"purpose_rupee_amounts":amounts,"multiple_cash_amounts_require_review":len(amounts)>1,"independently_verified_terms":bool(r.Symbol=="HDFCBANK" and str(r.Ex_Date)=="2019-09-19" and r.Action_Type=="SPLIT"),"source":"vendor corporate-action master; terms not certified except independently cited HDFC split"})
    save(out/"corporate_action_review.json",anomalies)
    save(out/"pilot_summary.json",{"records":len(rows),"status_counts":pd.Series([r["status"] for r in rows]).value_counts().to_dict(),"official_cash_rows_verified":sum(r["executable_price_verified"] for r in rows),"independent_analytical_returns_verified":0,"all_five_stock_periods_execution_ready":False,"expand_remaining_universe":False,"reason":"isolated official quotes cannot certify complete action/volume/availability coverage; all-period pilot gate fails","sample_rows":len(samples),"requested_distinct_sessions":len(receipt["requests"]),"network_attempts":sum(r["status"]!="NOT_ATTEMPTED_CIRCUIT_BREAKER" for r in receipt["requests"])})
    return manifest


class CertifiedStore:
    """No constructor argument accepts a validation flag or price convention.

    Checks data/evidence bytes on each read; does not trust capability booleans.
    This prevents accidental manifest flag promotion, not malicious filesystem
    tampering by an actor with access to replace both evidence and receipts.
    """
    def __init__(self,root):
        self.root=Path(root).resolve()
        self.out=self.root/OUT
        self.manifest=json.loads((self.out/"certification_manifest.json").read_text())
        self.requests=json.loads((self.out/"official_fetch_receipt.json").read_text())["requests"]

    def load(self,symbol,date,capability):
        matches=[r for r in self.manifest["records"] if r["symbol"]==symbol and r["date"]==str(pd.Timestamp(date).date())]
        if len(matches)!=1:
            raise ProvenanceError("no unique instrument/session certification")
        row=matches[0]
        if capability=="execution_price":
            receipts=[r for r in self.requests if r["date"]==row["date"] and r["status"]=="PARSED_OFFICIAL_ARCHIVE" and r["url"]==official_url(date)]
            if len(receipts)!=1:
                raise ProvenanceError("no authentic parsed official evidence receipt; flags cannot bypass")
            receipt=receipts[0]
            path=Path(receipt["path"])
            if path.resolve().parent!=self.out.resolve() or sha(path)!=receipt["sha256"]:
                raise ProvenanceError("official evidence checksum/location mismatch")
            d=parse_bhavcopy(path.read_bytes(),date)
            d=d[d.SYMBOL.eq(symbol)]
            if len(d)!=1:
                raise ProvenanceError("missing/ambiguous cash quote")
            r=d.iloc[0]
            result={"open":float(r.OPEN),"high":float(r.HIGH),"low":float(r.LOW),"close":float(r.CLOSE),"volume":float(r.TOTTRDQTY),"isin":r.ISIN}
            if not valid_bar(result) or not math_volume(result["volume"]):
                raise ProvenanceError("invalid official quote/volume")
            return result
        if capability in ("analytical_return","total_return"):
            raise ProvenanceError("independent return/action chain not certified; internal vendor arithmetic is not independent evidence")
        raise ProvenanceError("unknown capability; no generic raw-column bypass")


def math_volume(v):
    return np.isfinite(v) and v>=0 and float(v).is_integer()
