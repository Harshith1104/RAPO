"""One ordinary NSE CSV attempt and one publisher-provided public demo."""
from datetime import datetime, timezone
import hashlib
import io
import json
import os
import urllib.error
import urllib.parse
import urllib.request
import pandas as pd
from research.nse_data_recovery.controls import digest,json_new,write_new
from .download import ROOT, OUT, DATA


def main():
    query=urllib.parse.urlencode(dict(symbol="RELIANCE",series='["EQ"]',**{"from":"14-06-2023","to":"16-06-2023","csv":"true"}))
    url="https://www.nseindia.com/api/historical/cm/equity?"+query
    receipt=dict(source="NSE ordinary historical-equity CSV route",url=url,
                 attempted_utc=datetime.now(timezone.utc).isoformat(), attempts=1,
                 access_controls_bypassed=False, cookie_workaround=False)
    try:
        with urllib.request.urlopen(url,timeout=8) as r:
            payload=r.read(2_000_001);ctype=r.headers.get("Content-Type", "")
        if len(payload)>2_000_000 or "html" in ctype.lower():
            raise ValueError("non-CSV or oversized response")
        frame=pd.read_csv(io.BytesIO(payload))
        if not len(frame) or len(frame.columns)<5:
            raise ValueError("not an inspectable historical price CSV")
        path=DATA/"raw/official_attempt/RELIANCE_20230614_20230616.csv"
        write_new(path,payload)
        receipt.update(status="CSV_ACQUIRED_REQUIRES_SCHEMA_REVIEW",sha256=digest(path),bytes=len(payload),path=str(path),rows=len(frame),columns=list(frame))
    except Exception as e:
        receipt.update(status="FAILED_BOUNDED_NO_RETRY",error_type=type(e).__name__,actual_error=str(e)[:500])
    json_new(OUT/"official_csv_attempt.json",receipt)
    print("NSE",receipt["status"],flush=True)
    # No token discovery or credential values are printed or retained.
    json_new(OUT/"broker_status.json",dict(source="Upstox historical candles V3",url="https://upstox.com/developer/api-documentation/v3/get-historical-candle-data/",
        token_environment_present=bool(os.environ.get("UPSTOX_ACCESS_TOKEN")),
        status="SKIPPED_NO_AUTHORIZED_CREDENTIAL_AND_PERMISSION_CONFIGURATION",requests=0,
        note="token presence alone is not proof of retention/research authorization; no secrets read from other applications"))
    old=ROOT/"outputs/nse_a3_5_data_recovery/v1/source_evidence/tickbytes_tree.json"
    tree=json.loads(old.read_text());filename="samples/tick_data/NIFTY/NIFTY_FUT.csv"
    entry=next(x for x in tree["tree"] if x["path"]==filename)
    url=f"https://raw.githubusercontent.com/QuantDev-stack/TickBytes/{tree['sha']}/{filename}"
    rec=dict(source="TickBytes publisher-provided free demonstration",url=url,revision=tree["sha"],
        retrieval_started_utc=datetime.now(timezone.utc).isoformat(),
        local_use="private inspection of expressly offered sample; publisher invitation and repository licence retained",
        upstream_exchange_rights="not independently established; no public redistribution/commercial or execution permission")
    try:
        with urllib.request.urlopen(url,timeout=15) as r: payload=r.read(100_001)
        if len(payload)>100_000 or len(payload)!=entry["size"]:
            raise ValueError("sample size mismatch")
        actual=hashlib.sha1(b"blob "+str(len(payload)).encode()+b"\0"+payload).hexdigest()
        if actual!=entry["sha"]:raise ValueError("Git object hash mismatch")
        path=DATA/"raw/tickbytes/NIFTY_FUT_sample.csv";write_new(path,payload)
        d=pd.read_csv(io.BytesIO(payload))
        norm=d.copy();norm["source_sha256"]=digest(path);norm["data_class"]="AGGREGATED_MBP5_WITH_LTP_NOT_MBO"
        normalized=DATA/"intraday/tickbytes_NIFTY_FUT_sample.parquet";normalized.parent.mkdir(parents=True,exist_ok=True)
        if normalized.exists():raise FileExistsError("immutable sample")
        norm.to_parquet(normalized,index=False)
        rec.update(status="DOWNLOADED",path=str(path),sha256=digest(path),bytes=len(payload),
            expected_git_blob_sha1=entry["sha"],actual_git_blob_sha1=actual,rows=len(d),columns=list(d),
            first_timestamp=str(d["datetime"].min()),last_timestamp=str(d["datetime"].max()),
            instruments=sorted(d.symbol.unique().tolist()),
            normalized_path=str(normalized),normalized_sha256=digest(normalized),
            classification="MBP5/LTP demonstration, derivatives not target CM equity, no exchange order lifecycle; not complete trade prints",mbo=False)
    except Exception as e:
        rec.update(status="FAILED_NO_RETRY",error_type=type(e).__name__,actual_error=str(e)[:500])
    json_new(OUT/"tick_sample_receipt.json",rec)
    print("TickBytes",rec["status"],rec.get("rows"),flush=True)


if __name__=="__main__": main()
