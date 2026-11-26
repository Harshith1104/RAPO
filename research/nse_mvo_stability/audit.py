"""Read-only input audit and observation-level reconciliation of both panels."""
import json
from pathlib import Path
import numpy as np
import pandas as pd
from research.nse_direct_a35 import CAPABILITY
from research.nse_direct_a35.data import FreeSourceStore,parquet_new
from research.nse_data_recovery.controls import digest,json_new
from research.nse_data_recovery.audit import csv_new

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/"outputs/nse_a3_5c/v1"
AUDIT=OUT/"reconciliation_v2"
DIRECT=ROOT/"outputs/nse_a3_5_direct/v2"
DATA=ROOT/"research_data/free_sources/v2"


def audit():
    store=FreeSourceStore()
    if store.run.resolve()!=DIRECT.resolve():raise ValueError("expected immutable corrected direct version2")
    new=store.load_returns(capability=CAPABILITY,as_of="2023-12-31")
    oldpath=ROOT/"outputs/nse_a3_5a_2/v1/exploratory_returns.parquet"
    old=pd.read_parquet(oldpath)
    if int(new.notna().sum().sum())!=67336 or int(old.notna().sum().sum())!=68099:raise ValueError("reported counts do not reconcile")
    if set(old.columns)!=set(new.columns) or len(new.columns)!=40:raise ValueError("universe changed")
    oldflags=pd.read_parquet(ROOT/"outputs/nse_a3_5a_2/v1/return_quality_flags.parquet").reset_index().rename(columns={"session":"date"})
    newflags=pd.read_parquet(DATA/"normalized/return_quality_flags.parquet")
    idx=pd.MultiIndex.from_product([new.index,new.columns],names=["date","symbol"])
    oldwide=old.reindex(index=new.index,columns=new.columns)
    # stack legacy observations without dropping NaNs, preserving every slot.
    result=pd.DataFrame(dict(vendor_adjusted_return=oldwide.to_numpy().ravel(),exchange_derived_price_return=new.to_numpy().ravel()),index=idx)
    result["old_admitted"]=result.vendor_adjusted_return.notna();result["new_admitted"]=result.exchange_derived_price_return.notna()
    result["membership"]=np.select([result.old_admitted&result.new_admitted,result.old_admitted&~result.new_admitted,~result.old_admitted&result.new_admitted],["BOTH","OLD_ONLY","NEW_ONLY"],default="NEITHER")
    def reasons(flags,omit):
        f=flags.set_index(["date","symbol"]).reindex(idx)
        cols=[c for c in f if c not in omit and pd.api.types.is_bool_dtype(flags[c])]
        return pd.Series([";".join(c for c in cols if pd.notna(row[c]) and bool(row[c])) for _,row in f[cols].iterrows()],index=idx)
    result["old_exclusion_reasons"]=reasons(oldflags,{"exploratory_admitted","vendor_return_before_new_screen","adjustment_relative_error"})
    result["new_exclusion_reasons"]=reasons(newflags,{"admitted","raw_close_price_return_DIAGNOSTIC"})
    empty=~result.old_admitted & result.old_exclusion_reasons.eq("")
    result.loc[empty,"old_exclusion_reasons"]="NO_ADMITTED_VENDOR_OBSERVATION_OR_CALENDAR_SLOT"
    result["old_source"]= "aswinv90 vendor adjusted analytical snapshot"
    result["new_source"]= "TejHQ raw exchange-derived, action/gap-screened price-return intervals"
    oldmeta={s["symbol"]:s["sha256"] for s in json.loads((ROOT/"outputs/nse_a3_5a_2/v1/input_sources.json").read_text())}
    source_manifest=json.loads((DIRECT/"free_source_manifest.json").read_text())
    byyear={int(Path(s["filename"]).stem.split("_")[-1]):s["sha256"] for s in source_manifest["sources"] if s["filename"].startswith("nse/")}
    result["old_source_sha256"]=[oldmeta[s] for _,s in idx]
    result["new_source_sha256"]=[byyear[d.year] for d,_ in idx]
    result["return_difference_NEW_minus_OLD"]=result.exchange_derived_price_return-result.vendor_adjusted_return
    result["scope"]="different return conventions/trust screens; net count is not a count of corrupted observations"
    parquet_new(AUDIT/"panel_reconciliation.parquet",result.reset_index())
    changed=result[result.old_admitted!=result.new_admitted].reset_index()
    csv_new(AUDIT/"panel_membership_changes.csv",changed.to_dict("records"))
    for key in ("symbol","date"):
        counts=result.reset_index().groupby([key,"membership"]).size().unstack(fill_value=0).reset_index()
        csv_new(AUDIT/f"reconciliation_by_{key}.csv",counts.to_dict("records"))
    membership=result.membership.value_counts().to_dict()
    summary=dict(old_observations=68099,new_observations=67336,net_change=-763,membership_counts={k:int(v) for k,v in membership.items()},
        first_date=str(new.index.min().date()),last_date=str(new.index.max().date()),securities=len(new.columns),session_slots=len(new),
        return_definitions="old adjusted vendor vs new screened unadjusted price ratios; not dividend-inclusive total returns",
        old_panel_sha256=digest(oldpath),new_panel_sha256=digest(DATA/"normalized/exploratory_price_returns.parquet"))
    json_new(AUDIT/"panel_reconciliation_summary.json",summary)
    forecasts=pd.read_parquet(DATA/"research/return_forecasts.parquet")
    if forecasts.forecast_session.max()>pd.Timestamp("2023-12-31") or not forecasts.information_through.lt(forecasts.decision_session).all() or not forecasts.decision_session.lt(forecasts.forecast_session).all():raise ValueError("forecast timing boundary violated")
    if not forecasts.units.eq("decimal_simple_return_per_session").all() or not forecasts.horizon_sessions.eq(1).all():raise ValueError("forecast units/horizon")
    cov=pd.read_csv(DIRECT/"covariance_diagnostics.csv")
    if not cov.units.eq("daily_decimal_return_squared").all():raise ValueError("covariance units")
    info=dict(schema_version="a35c-input-audit-v1",reconciliation=summary,
        capability=CAPABILITY,Gate_A="CONDITIONAL_EXPLORATORY_SESSION_LAG_VALID; exact historical publication/vintage NOT VERIFIED",
        corporate_action_screen="all source effective events+following session; no numerical reverse-adjustment or future action features",
        security_identity="source EQ/ISIN; missing/transition intervals excluded; fixed survivor universe",
        publication="prior-session-close lag is a conservative convention, not independently attested historical availability",
        permissions=json.loads((DIRECT/"permission_review.json").read_text())["local_use"],
        source_revision_risk=True,exact_historical_PIT_verified=False,strict_gates_unchanged=True,
        input_sha256={str(p.relative_to(ROOT)):digest(p) for p in [oldpath,DATA/"normalized/exploratory_price_returns.parquet",DIRECT/"ingress_receipt.json",DIRECT/"package_completion_receipt.json",DATA/"research/return_forecasts.parquet",DIRECT/"covariance_diagnostics.csv",DATA/"research/covariance_forecasts.npz"]})
    json_new(AUDIT/"input_audit.json",info)
    print(json.dumps(summary,indent=2),flush=True)
    return new,forecasts,cov


if __name__=="__main__":audit()
