"""Version2 local-only repair; share immutable acquired originals/bars."""
import json
from pathlib import Path
import pandas as pd
from research.nse_data_recovery.controls import digest,json_new,write_new
from research.nse_data_recovery.audit import csv_new
from .download import ROOT,OUT as V1,DATA as DATA1
from .data import screen_symbol,parquet_new
from .calendar import clock,EVIDENCE
from . import CAPABILITY,LABEL

OUT=V1.parent/"v2"
DATA=DATA1.parent/"v2"


def main():
    sessions=clock()
    raw=pd.read_parquet(DATA1/"normalized/raw_exchange_derived_EQ40.parquet")
    action=pd.read_parquet(DATA1/"actions/nse_2017_2023.parquet")
    config=json.loads((V1/"frozen_research_protocol.json").read_text())
    config["calendar_revision"]="direct-calendar-v2; add two officially evidenced live sessions, no inferred prices"
    json_new(OUT/"frozen_research_protocol.json",config)
    rs={};allflags=[];audits=[]
    universe=sorted(raw.symbol.unique())
    for symbol in universe:
        q=raw[raw.symbol.eq(symbol)].copy()
        dup=q.duplicated("date",keep=False);duplicate_dates=q.loc[dup,"date"]
        q=q.loc[~dup].set_index("date").sort_index();q=q[q.index.isin(sessions)]
        r,f=screen_symbol(q,action[action.symbol.eq(symbol)],sessions)
        f["duplicate_source_key"]=f.index.isin(duplicate_dates);r=r.where(~f.duplicate_source_key)
        f["admitted"]=r.notna();f["symbol"]=symbol;rs[symbol]=r
        allflags.append(f.rename_axis("date").reset_index())
        coverage=float(r.notna().mean());pre=int(r.loc[:"2020-12-31"].notna().sum())
        audits.append(dict(symbol=symbol,admitted_returns=int(r.notna().sum()),coverage=coverage,pre2021_returns=pre,
            missing_sessions=int(f.missing_source.sum()),eligible=coverage>=config["minimum_asset_coverage"] and pre>=126))
    returns=pd.DataFrame(rs,index=sessions);returns.index.name="date"
    p=DATA/"normalized/exploratory_price_returns.parquet";parquet_new(p,returns)
    flags=pd.concat(allflags,ignore_index=True);fp=DATA/"normalized/return_quality_flags.parquet";parquet_new(fp,flags)
    flags[~flags.admitted].to_csv(OUT/"excluded_return_rows.csv",index=False)
    csv_new(OUT/"per_symbol_coverage.csv",audits)
    gate=json.loads((V1/"data_audit_gate.json").read_text())
    gate.update(calendar_version="direct-calendar-v2",session_slots=len(sessions),
        eligible_assets=[a["symbol"] for a in audits if a["eligible"]],
        admitted_returns=int(returns.notna().sum().sum()),excluded_rows=int((~flags.admitted).sum()))
    gate["audit_pass"]=len(gate["eligible_assets"])>=30
    json_new(OUT/"data_audit_gate.json",gate)
    # Retain all source and per-symbol bars verbatim; only analytical chain and
    # calendar-sensitive evaluations are versioned again.
    for n in ("free_source_manifest.json","permission_review.json"):
        write_new(OUT/n,(V1/n).read_bytes())
    ingress=json.loads((V1/"ingress_receipt.json").read_text())
    hashes={k:v for k,v in ingress["sha256"].items() if not (k.endswith("exploratory_price_returns.parquet") or k.endswith("return_quality_flags.parquet") or Path(k).parent==V1)}
    hashes.update({str(x):digest(x) for x in [p,fp,OUT/"free_source_manifest.json",OUT/"permission_review.json",OUT/"data_audit_gate.json"]})
    json_new(OUT/"ingress_receipt.json",dict(schema_version="free-source-ingress-v2",sha256=hashes,sources=ingress["sources"]))
    old=pd.read_parquet(DATA1/"normalized/exploratory_price_returns.parquet")
    common=returns.reindex(old.index)
    removed=(old.notna()&common.isna())
    source_dates=pd.DatetimeIndex(raw.date.unique())
    review=dict(schema_version="direct-calendar-review-v2",source_evidence=EVIDENCE,
        old_calendar_slots=1731,current_calendar_slots=len(sessions),market_source_sessions=1725,
        missing_market_source_sessions=sessions.difference(source_dates).astype(str).tolist(),
        previously_admitted_observations_now_rejected=int(removed.sum().sum()),
        previously_admitted_gap_keys=[dict(date=str(d.date()),symbol=s) for d,s in removed.stack().loc[lambda x:x].index],
        numerical_returns_fabricated=0,old_research_files_changed=False,
        action="v1 analytical ingress superseded; v2 excludes all missing-session chains; source files retained")
    json_new(OUT/"calendar_review.json",review)
    json_new(V1/"calendar_superseded.json",dict(schema_version="ingress-revocation-v1",reason="two omitted live sessions found in final calendar audit",replacement=str(OUT),evidence_sha256=digest(OUT/"calendar_review.json")))
    json_new(V1.parent/"current.json",dict(run_dir=str(OUT),ingress_sha256=digest(OUT/"ingress_receipt.json")))
    print(json.dumps(review,indent=2));print("v2 admitted",gate["admitted_returns"])


if __name__=="__main__":main()
