"""Separate exploratory ingress, reusing ResearchDataStore without old edits."""
import json
from pathlib import Path
import re
import numpy as np
import pandas as pd
from research_pipeline.loader import ResearchDataStore
from research.nse_provenance_stage25.pipeline import clock
from research.nse_data_recovery.controls import digest,json_new
from research.nse_data_recovery.audit import csv_new
from . import CAPABILITY,LABEL
from .download import ROOT,OUT,DATA
from .inspect import statistics


def parquet_new(path, frame):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists(): raise FileExistsError("immutable data product already exists")
    temp=path.with_suffix(path.suffix+".part")
    if temp.exists():raise FileExistsError("interrupted product needs separate reviewed version")
    frame.to_parquet(temp,index=isinstance(frame.index,pd.DatetimeIndex))
    import os
    os.link(temp,path);temp.unlink()


def screen_symbol(frame,actions,sessions,limit=.30):
    """Close price returns only. No use of backwards adjusted factors as features.

    Event metadata is retrospective quality screening, NOT an independently
    verified historical publication clock. Future-effective events never mask
    earlier returns. Complex/unknown intervals remain excluded, not repaired.
    """
    if frame.index.has_duplicates or not frame.index.is_monotonic_increasing:
        raise ValueError("ambiguous source chronology")
    d=frame.reindex(sessions)
    prices=d[["open","high","low","close"]].apply(pd.to_numeric,errors="coerce")
    valid=np.isfinite(prices).all(axis=1)&prices.gt(0).all(axis=1)
    valid &= prices.low.le(prices[["open","close"]].min(axis=1)) & prices.high.ge(prices[["open","close"]].max(axis=1))
    volume=pd.to_numeric(d.volume,errors="coerce")
    badvolume=~np.isfinite(volume)|volume.le(0)|(volume%1!=0)
    identity=d["isin"].fillna("").astype(str)
    badid=~identity.str.fullmatch(r"IN[A-Z0-9]{10}")
    transition=identity.ne(identity.shift())&identity.ne("")&identity.shift().fillna("").ne("")
    event=pd.Series(sessions.isin(pd.to_datetime(actions.ex_date,errors="coerce")),index=sessions)
    r=prices.close.pct_change(fill_method=None)
    badbar=~valid|badvolume|badid
    extreme=r.abs().gt(limit)|~np.isfinite(r)
    previous=d.close.shift()
    mismatch=d.prev_close.notna()&previous.notna()&d.prev_close.sub(previous).abs().gt(.011)
    flat=r.eq(0).rolling(5,min_periods=5).sum().eq(5)
    trigger=event|transition|badbar|extreme|mismatch|flat
    rejected=trigger|trigger.shift(fill_value=False)
    flags=pd.DataFrame(dict(missing_source=d.close.isna(),invalid_bar=badbar,
        invalid_volume=badvolume,invalid_identity=badid,identity_transition=transition,
        action_effective_date=event,prev_close_mismatch=mismatch,extreme_or_nonfinite_return=extreme,
        suspicious_flat_run=flat,following_rejected_interval=trigger.shift(fill_value=False)),index=sessions)
    flags["admitted"]=r.notna()&~rejected
    flags["raw_close_price_return_DIAGNOSTIC"]=r
    return r.where(flags.admitted),flags


def build():
    config=json.loads((Path(__file__).parent/"protocol.json").read_text())
    json_new(OUT/"frozen_research_protocol.json",dict(config,protocol_sha256=digest(Path(__file__).parent/"protocol.json")))
    original=ResearchDataStore(ROOT/"FREE_NSE_DATA_MANIFEST.json")
    universe=sorted(m["symbol"] for m in original.available(qualified_only=True) if m.get("instrument_type")=="equity" and m["frequency"]=="1d")
    if len(universe)!=40:raise ValueError("expected existing fixed40 universe")
    prices=[];adjusted=[];actions=[];annual=[];broad=[];sources=[]
    for name in ("pilot_downloads.json","development_downloads.json"):
        for rec in json.loads((OUT/name).read_text())["files"]:
            if rec["status"] not in {"DOWNLOADED","EXISTING_VERIFIED"}:continue
            if digest(rec["path"])!=rec["sha256"]:raise ValueError("source archive changed")
            sources.append(dict(path=rec["path"],sha256=rec["sha256"],filename=rec["filename"]))
    for year in range(2017,2024):
        p=DATA/f"raw/tejhq/nse/year={year}/nse_{year}.parquet"
        if not p.exists():continue
        d,report=statistics(p);annual.append(report)
        broad.append(d.groupby(["symbol","series","isin"],dropna=False).agg(first_session=("date","min"),last_session=("date","max"),observations=("date","size")).reset_index().assign(year=year,source_sha256=digest(p)))
        q=d[d.symbol.isin(universe)&d.series.eq("EQ")].copy();q["source_sha256"]=digest(p)
        q["source_file"]=str(p);prices.append(q)
        ap=DATA/f"raw/tejhq/actions/nse_{year}.parquet"
        if ap.exists():
            a=pd.read_parquet(ap);a["source_sha256"]=digest(ap);actions.append(a)
        adj=DATA/f"raw/tejhq/prices_adjusted/nse_{year}.parquet"
        if adj.exists():
            a=pd.read_parquet(adj);a=a[a.symbol.isin(universe)&a.series.eq("EQ")].copy()
            a["source_sha256"]=digest(adj);adjusted.append(a)
    raw=pd.concat(prices,ignore_index=True).sort_values(["symbol","date"])
    action=pd.concat(actions,ignore_index=True);action["ex_date"]=pd.to_datetime(action.ex_date)
    action=action[action.ex_date.between(config["development_start"],config["development_end"])].copy()
    adj=pd.concat(adjusted,ignore_index=True);adj["date"]=pd.to_datetime(adj.date)
    # Never join an ISIN chain using future history to manufacture old IDs.
    adj["basis"]="PUBLISHER_BACK_ADJUSTED_REFERENCE_NOT_POINT_IN_TIME_OR_CERTIFIED_TOTAL_RETURN"
    parquet_new(DATA/"normalized/raw_exchange_derived_EQ40.parquet",raw)
    parquet_new(DATA/"normalized/adjusted_EQ40_REFERENCE_ONLY.parquet",adj)
    parquet_new(DATA/"normalized/broader_annual_identity_reference.parquet",pd.concat(broad,ignore_index=True))
    parquet_new(DATA/"actions/nse_2017_2023.parquet",action)
    sessions=clock();rs={};audits=[];flags_all=[];entries=[];normalpaths=[]
    for symbol in universe:
        q=raw[raw.symbol.eq(symbol)].copy()
        duplicate=q.duplicated("date",keep=False)
        duplicate_dates=q.loc[duplicate,"date"]
        q=q.loc[~duplicate].set_index("date").sort_index()
        q=q.loc[q.index.isin(sessions)]
        a=action[action.symbol.eq(symbol)]
        r,flags=screen_symbol(q,a,sessions,config["return_abs_limit"])
        flags["duplicate_source_key"]=flags.index.isin(duplicate_dates)
        r=r.where(~flags.duplicate_source_key)
        flags["admitted"]=r.notna();flags["symbol"]=symbol
        rs[symbol]=r;flags_all.append(flags.rename_axis("date").reset_index())
        coverage=float(r.notna().mean());pre=int(r.loc[:"2020-12-31"].notna().sum())
        admitted=coverage>=config["minimum_asset_coverage"] and pre>=config["minimum"]
        audits.append(dict(symbol=symbol,source_rows=len(q),admitted_returns=int(r.notna().sum()),coverage=coverage,
            pre2021_returns=pre,eligible=admitted,duplicate_rows=int(duplicate.sum()),
            missing_sessions=int(flags.missing_source.sum()),action_dates=int(flags.action_effective_date.sum()),
            isin_transitions=int(flags.identity_transition.sum()),unexplained_prevclose=int((flags.prev_close_mismatch&~flags.action_effective_date).sum())))
        normalized=q.reset_index().copy();normalized["timestamp"]=normalized.date
        normalized["quality_flags"]="EXPLORATORY_UNVERIFIED_PUBLICATION_VINTAGE"
        normalized["adjusted_close"]=np.nan  # do not disguise raw as total-return-adjusted
        normalized["adjustment_convention"]="unadjusted_exchange_derived; analytical intervals screened separately"
        normalized["schema_version"]="free-source-bars-v1";normalized["capability"]=CAPABILITY
        npth=DATA/f"normalized/EQ40/{symbol}.parquet";parquet_new(npth,normalized);normalpaths.append(npth)
        entries.append(dict(symbol=symbol,frequency="1d",source_id="tejhq_indian_markets_exploratory_v1",status="QUALIFIED" if admitted else "QUARANTINED",
            qualification_scope="exploratory ONLY; not independent provenance",normalized_path=str(npth),sha256=digest(npth),
            qualified_start="2017-01-01",qualified_end="2023-12-31",instrument_type="equity",trading_series="EQ",
            adjustment_convention="raw exchange-derived quote, not certified execution",capabilities=[CAPABILITY] if admitted else [],
            research_permission="private educational exploratory use based on publisher grant; redistribution/commercial rights not independently established"))
    returns=pd.DataFrame(rs,index=sessions);returns.index.name="date"
    audits=pd.DataFrame(audits);eligible=audits.loc[audits.eligible,"symbol"].tolist()
    retpath=DATA/"normalized/exploratory_price_returns.parquet";parquet_new(retpath,returns)
    flags=pd.concat(flags_all,ignore_index=True)
    parquet_new(DATA/"normalized/return_quality_flags.parquet",flags)
    excluded=flags[~flags.admitted].copy()
    reasoncols=[c for c in excluded if c not in {"date","symbol","admitted","raw_close_price_return_DIAGNOSTIC"}]
    excluded["reasons"]=[";".join(c for c in reasoncols if bool(row[c])) for _,row in excluded.iterrows()]
    # Quality records, not invented replacement bars. Keep all excluded dates.
    excluded.to_csv(OUT/"excluded_return_rows.csv",index=False)
    csv_new(OUT/"per_symbol_coverage.csv",audits.to_dict("records"))
    json_new(OUT/"annual_source_validation.json",annual)
    gate=dict(schema_version="free-source-audit-gate-v1",audit_pass=len(eligible)>=config["minimum_assets"],
        capability=CAPABILITY if len(eligible)>=config["minimum_assets"] else None,eligible_assets=eligible,
        admitted_returns=int(returns[eligible].notna().sum().sum()),label=LABEL,
        independently_verified_returns=0,execution=False,certified_performance=False,
        return_basis=config["return_basis"],publication=config["publication_convention"],
        limitations="retrospective snapshot/action list; no complete historical publication vintage; fixed survivor universe; action feeds may be incomplete",
        excluded_rows=len(excluded),source_manifest_sha256=digest(ROOT/"FREE_NSE_DATA_MANIFEST.json"))
    json_new(OUT/"data_audit_gate.json",gate)
    json_new(OUT/"free_source_manifest.json",dict(manifest_version="free-source-exploratory-v1",datasets=entries,
        sources=sources,permission_review_sha256=digest(OUT/"permission_review.json"),strict_old_manifest_unchanged=True))
    paths=[retpath,*normalpaths,DATA/"normalized/return_quality_flags.parquet",DATA/"normalized/adjusted_EQ40_REFERENCE_ONLY.parquet",DATA/"actions/nse_2017_2023.parquet"]
    protected=[OUT/"data_audit_gate.json",OUT/"free_source_manifest.json",OUT/"permission_review.json",*paths]
    json_new(OUT/"ingress_receipt.json",dict(schema_version="free-source-ingress-v1",sha256={str(p):digest(p) for p in protected},sources=sources))
    action_report=dict(schema_version="direct-action-audit-v1",rows=len(action),
        type_counts={k:int(v) for k,v in action.type.value_counts().items()},
        unclassified_rows=int(action.type.isin(["other","unknown"]).sum()),
        null_counts={k:int(v) for k,v in action.isna().sum().items()},
        corporate_action_handling="all event types excluded on effective date and next; no complex transformation guessed",
        adjusted_reference="downloaded and stored separately, never used as point-in-time forecast features or a certified total-return chain",
        identity_history="downloaded full symbol_history table is retrospective audit reference only; raw row ISIN preserved, no future relinking")
    json_new(OUT/"corporate_action_audit.json",action_report)
    print(json.dumps(gate,indent=2))


class FreeSourceStore:
    """Explicitly opt-in, hash-bound adapter to the existing bar architecture."""
    def __init__(self, run_dir=None):
        if run_dir is None:
            pointer=OUT.parent/"current.json"
            run_dir=json.loads(pointer.read_text())["run_dir"] if pointer.exists() else OUT
        self.run=Path(run_dir)

    def _verify(self,capability,as_of):
        if capability!=CAPABILITY: raise PermissionError("no independently verified/execution/performance capability")
        if (self.run/"calendar_superseded.json").exists():raise PermissionError("calendar-revised ingress required; use explicit current version")
        if pd.Timestamp(as_of)>pd.Timestamp("2023-12-31"):raise ValueError("exposed years excluded")
        receipt=json.loads((self.run/"ingress_receipt.json").read_text())
        for p,h in receipt["sha256"].items():
            if not Path(p).is_file() or digest(p)!=h:raise ValueError("ingress product changed")
        for source in receipt["sources"]:
            if digest(source["path"])!=source["sha256"]:raise ValueError("original source changed")
        gate=json.loads((self.run/"data_audit_gate.json").read_text())
        if not gate["audit_pass"]:raise PermissionError("source qualification failed")
        return gate

    def load_returns(self,*,capability,as_of):
        gate=self._verify(capability,as_of)
        p=next(p for p in json.loads((self.run/"ingress_receipt.json").read_text())["sha256"] if p.endswith("/exploratory_price_returns.parquet"))
        return pd.read_parquet(p).loc[:as_of,gate["eligible_assets"]].copy()

    def load_bars(self,symbol,*,capability,as_of,start=None,end=None):
        self._verify(capability,as_of)
        store=ResearchDataStore(self.run/"free_source_manifest.json")
        return store.load_bars(symbol,source_id="tejhq_indian_markets_exploratory_v1",start=start,end=end,as_of=as_of)


if __name__=="__main__":build()
