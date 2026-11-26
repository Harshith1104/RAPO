import csv
import io
import re
from pathlib import PurePosixPath
import zipfile

import numpy as np
import pandas as pd

from research.nse_provenance_stage25.controls import ProvenanceError, valid_bar

PILOTS=("RELIANCE","HDFCBANK","ICICIBANK","INFY","TCS")
LEGACY={"SYMBOL":"symbol","SERIES":"series","OPEN":"open","HIGH":"high","LOW":"low","CLOSE":"close","TOTTRDQTY":"volume","ISIN":"isin"}
UDIFF={"TckrSymb":"symbol","SctySrs":"series","OpnPric":"open","HghPric":"high","LwPric":"low","ClsPric":"close","TtlTradgVol":"volume","ISIN":"isin"}


def parse(payload, filename, *, sessions=None):
    """Bounded, no extraction ZIP reader. Invalid pilot rows quarantine the file."""
    if len(payload)>8_000_000:
        raise ProvenanceError("compressed input exceeds 8 MB")
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        infos=archive.infolist()
        if len(infos)!=1:
            raise ProvenanceError("require exactly one final CSV member")
        info=infos[0]
        path=PurePosixPath(info.filename)
        if len(path.parts)!=1 or "\\" in info.filename or not info.filename.endswith(".csv") or info.file_size>40_000_000 or info.flag_bits&1:
            raise ProvenanceError("unsafe/encrypted/oversized CSV member")
        if filename!=info.filename+".zip":
            raise ProvenanceError("outer/inner filename mismatch")
        raw=archive.read(info)
    text=raw.decode("utf-8-sig")
    header=next(csv.reader(io.StringIO(text)))
    if len(header)!=len(set(header)):
        raise ProvenanceError("duplicate CSV headers")
    # Legacy official CSVs can contain an empty final column.
    data=pd.read_csv(io.StringIO(text),dtype=str,keep_default_na=False)
    if data.empty:
        raise ProvenanceError("empty cash file")
    legacy=re.fullmatch(r"cm(\d{2})([A-Z]{3})(\d{4})bhav.csv.zip",filename)
    udiff=re.fullmatch(r"BhavCopy_NSE_CM_0_0_0_(\d{8})_F_0000.csv.zip",filename)
    if legacy:
        date=pd.to_datetime("".join(legacy.groups()),format="%d%b%Y")
        mapping=LEGACY;schema="NSE_CM_LEGACY_CSV_v1"
        required=set(mapping)|{"TIMESTAMP"}
        if not required.issubset(data):
            raise ProvenanceError("missing legacy columns")
        actual=pd.to_datetime(data.TIMESTAMP,format="%d-%b-%Y",errors="raise")
        if date>=pd.Timestamp("2024-07-08"):
            raise ProvenanceError("legacy final after retirement requires separate documented exception")
    elif udiff:
        date=pd.to_datetime(udiff.group(1),format="%Y%m%d")
        mapping=UDIFF;schema="NSE_CM_UDIFF_ISO_SUBSET_v1"
        required=set(mapping)|{"TradDt","BizDt","Sgmt","Src","FinInstrmTp","FinInstrmId","SsnId"}
        if not required.issubset(data):
            raise ProvenanceError("missing UDiFF columns")
        actual=pd.to_datetime(data.TradDt,format="%Y-%m-%d",errors="raise")
        business=pd.to_datetime(data.BizDt,format="%Y-%m-%d",errors="raise")
        if not business.eq(date).all() or not data.Sgmt.eq("CM").all() or not data.Src.eq("NSE").all():
            raise ProvenanceError("wrong business date/segment/source")
    else:
        raise ProvenanceError("unsupported/nonfinal NSE cash filename")
    if not actual.eq(date).all():
        raise ProvenanceError("filename/trading date mismatch")
    if sessions is not None and date not in sessions:
        raise ProvenanceError("not an admitted NSE trading session")
    selected=data[data[next(k for k,v in mapping.items() if v=="symbol")].isin(PILOTS)&data[next(k for k,v in mapping.items() if v=="series")].eq("EQ")].copy()
    if udiff and (not selected.FinInstrmTp.eq("STK").all() or not selected.SsnId.eq("F1").all()):
        raise ProvenanceError("pilot instrument/session type unsupported")
    selected=selected.rename(columns=mapping)
    if selected.symbol.duplicated().any():
        raise ProvenanceError("duplicate pilot EQ rows")
    rows=[]
    for _,r in selected.iterrows():
        row={k:r[k] for k in ("symbol","series","isin")}
        if not re.fullmatch(r"IN[A-Z0-9]{10}",row["isin"]):
            raise ProvenanceError("invalid/missing ISIN")
        for field in ("open","high","low","close","volume"):
            try:
                row[field]=float(r[field])
            except ValueError as exc:
                raise ProvenanceError("nonnumeric quote") from exc
        if not valid_bar(row) or not np.isfinite(row["volume"]) or row["volume"]<=0 or not row["volume"].is_integer():
            raise ProvenanceError("invalid OHLC or nonpositive/noninteger traded quantity")
        rows.append(row)
    return {"schema":schema,"session":str(date.date()),"member":info.filename,"file_rows":len(data),"pilot_rows":rows,"missing_pilots":sorted(set(PILOTS)-{r["symbol"] for r in rows})}
