"""Actual source statistics and unmodified cross-source comparisons."""
import json
import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from research.nse_manual_bhavcopy.parser import parse, PILOTS
from research.nse_provenance_stage25.pipeline import clock
from research.nse_data_recovery.controls import digest, json_new
from research.nse_data_recovery.audit import csv_new
from .download import ROOT, OUT, DATA


def statistics(path):
    d = pd.read_parquet(path)
    d["date"] = pd.to_datetime(d.date)
    num = d[["open","high","low","close","volume"]].apply(pd.to_numeric,errors="coerce")
    good = np.isfinite(num).all(axis=1) & num[["open","high","low","close"]].gt(0).all(axis=1)
    good &= num.low.le(num[["open","close"]].min(axis=1)) & num.high.ge(num[["open","close"]].max(axis=1)) & num.high.ge(num.low)
    eq = d[d.series.eq("EQ")]
    report = dict(path=str(path),sha256=digest(path),bytes=path.stat().st_size,
        arrow_schema=str(pq.read_schema(path)), rows=len(d), first_session=str(d.date.min().date()),last_session=str(d.date.max().date()),
        sessions=int(d.date.nunique()),symbols=int(d.symbol.nunique()),columns=list(d),
        null_counts={k:int(v) for k,v in d.isna().sum().items()},
        duplicate_keys=int(d.duplicated(["date","symbol","series"]).sum()),
        eq_rows=len(eq),eq_symbols=int(eq.symbol.nunique()),series_counts={k:int(v) for k,v in d.series.value_counts().items()},
        invalid_ohlc=int((~good).sum()),invalid_volume=int((~np.isfinite(num.volume)|num.volume.le(0)|(num.volume%1!=0)).sum()),
        missing_isins=int(d.isin.isna().sum()) if False else int(d["isin"].isna().sum()),
        noncanonical_sessions=sorted(str(x.date()) for x in pd.DatetimeIndex(d.date.unique()).difference(clock())),
        pilots={s:dict(rows=int((eq.symbol==s).sum()),dates=sorted(str(x.date()) for x in eq.loc[eq.symbol==s,"date"])) for s in PILOTS})
    return d, report


def main():
    path=DATA/"raw/tejhq/nse/year=2023/nse_2023.parquet"
    d,report=statistics(path)
    if report["duplicate_keys"] or report["invalid_ohlc"] or report["invalid_volume"]:
        raise ValueError("pilot basic integrity failed; inspect source before bulk")
    results=[]
    for name in ("cm14JUN2023bhav.csv.zip","cm15JUN2023bhav.csv.zip","cm16JUN2023bhav.csv.zip"):
        p=ROOT/name;parsed=parse(p.read_bytes(),name,sessions=clock())
        for q in parsed["pilot_rows"]:
            sel=d[(d.date==pd.Timestamp(parsed["session"]))&(d.symbol==q["symbol"])&d.series.eq("EQ")]
            if len(sel)!=1:raise ValueError("missing/duplicate pilot quote")
            x=sel.iloc[0]
            row=dict(session=parsed["session"],symbol=q["symbol"],series="EQ",bhavcopy_sha256=digest(p),tejhq_sha256=digest(path),
                bhavcopy_isin=q["isin"],tejhq_isin=x["isin"],isin_match=q["isin"]==x["isin"],
                source_scope="TejHQ exchange-derived and user-claimed NSE files share exchange origin; no independent generator certification")
            matches=[]
            for field in ("open","high","low","close","volume"):
                delta=float(x[field])-q[field]
                row["nse_"+field]=q[field];row["tejhq_"+field]=float(x[field]);row[field+"_difference"]=delta
                matches.append(abs(delta)<(0.5 if field=="volume" else .011))
            row["match"]=all(matches) and row["isin_match"]
            results.append(row)
    csv_new(OUT/"official_price_comparison.csv",results)
    json_new(OUT/"pilot_schema_validation.json",report)
    json_new(OUT/"pilot_gate.json",dict(schema_version="direct-pilot-gate-v1",basic_checks_pass=True,compared_rows=len(results),
        matched_rows=sum(r["match"] for r in results),mismatched_rows=sum(not r["match"] for r in results),
        independent_certification=False,source_sha256=digest(path),bulk_permitted=True,
        actual_use="private lower-trust exploratory data validation; no old gate modified"))
    print(json.dumps({k:report[k] for k in ["bytes","rows","first_session","last_session","sessions","symbols","eq_rows","eq_symbols","invalid_ohlc","invalid_volume","duplicate_keys","missing_isins"]},indent=2))
    print("Pilot comparisons",len(results),"matches",sum(r["match"] for r in results))


if __name__=="__main__": main()
