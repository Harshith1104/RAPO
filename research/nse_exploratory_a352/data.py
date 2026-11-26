import json
from pathlib import Path

import numpy as np
import pandas as pd

from research.nse_alpha_stage1.data import validate_adjusted_bars
from research.nse_provenance_stage25.pipeline import clock,sha
from research_pipeline.loader import ResearchDataStore
from . import CAPABILITY,LABEL


def audit_symbol(frame,actions,sessions,config):
    """Reject transitions, not reverse corporate-action adjustments.

    Constant vendor backward rescaling cancels in local returns, but says
    nothing about true exchange units or total-return history certification.
    """
    r,flags=validate_adjusted_bars(frame,sessions,config["adjustment_tolerance"],config["return_abs_limit"])
    d=frame.reindex(sessions)
    factor=d.adjusted_close/d.close
    transition=(factor/factor.shift()-1).abs().gt(config["adjustment_tolerance"])
    dates=pd.to_datetime(actions.Ex_Date,errors="coerce")
    event=pd.Series(sessions.isin(dates),index=sessions)
    large_base=d.close.pct_change(fill_method=None).abs().gt(config["return_abs_limit"])
    suspect=transition|large_base|flags.adjustment_mismatch|flags.extreme_return
    reject=event|event.shift(fill_value=False)|suspect|suspect.shift(fill_value=False)
    valid=r.notna()&~reject
    flags["all_action_event"]=event
    flags["unverified_factor_transition"]=transition
    flags["large_base_return"]=large_base
    flags["event_or_transition_following_session"]=(event|suspect).shift(fill_value=False)
    flags["exploratory_admitted"]=valid
    flags["vendor_return_before_new_screen"]=r
    return r.where(valid),flags


def audit_data(root,config):
    root=Path(root);sessions=clock();store=ResearchDataStore(root/"FREE_NSE_DATA_MANIFEST.json")
    metadata=[m for m in store.available(qualified_only=True) if m["frequency"]=="1d" and m.get("instrument_type")=="equity"]
    if len(metadata)!=40:raise ValueError("expected unchanged 40-stock research universe")
    action_path=root/"research_data/raw/indian_daily/CORPORATE_ACTIONS/corporate_actions.parquet"
    master=pd.read_parquet(action_path)
    master=master[pd.to_datetime(master.Ex_Date,errors="coerce").between(config["research_start"],config["research_end"])].copy()
    series={};diagnostics=[];quality=[];sources=[]
    for m in sorted(metadata,key=lambda m:m["symbol"]):
        symbol=m["symbol"]
        d=store.load_bars(symbol,start=config["research_start"],end=config["research_end"],as_of=config["research_end"]).set_index("date").sort_index()
        if d.empty or not d.index.isin(sessions).all():raise ValueError("invalid date clock")
        a=master[master.Symbol.eq(symbol)]
        r,flags=audit_symbol(d,a,sessions,config)
        coverage=float(r.notna().mean())
        minimum=int(r.loc[:"2020-12-31"].notna().sum())
        accepted=coverage>=config["minimum_asset_coverage"] and minimum>=config["minimum"]
        diagnostics.append({"symbol":symbol,"session_slots":len(sessions),"source_observations":len(d),"admitted_return_observations":int(r.notna().sum()),"coverage":coverage,"pre2021_observations":minimum,"source_adjustment_mismatches":int(flags.adjustment_mismatch.sum()),"all_action_events":int(flags.all_action_event.sum()),"factor_transitions":int(flags.unverified_factor_transition.sum()),"large_adjusted_returns":int(flags.extreme_return.sum()),"large_base_returns":int(flags.large_base_return.sum()),"gate_pass":accepted,"independent_verification":False})
        series[symbol]=r
        quality.append(flags.assign(symbol=symbol))
        sources.append({"symbol":symbol,"normalized_path":m["normalized_path"],"sha256":sha(m["normalized_path"]),"licence":m.get("research_permission"),"source_id":m["source_id"]})
    audits=pd.DataFrame(diagnostics)
    accepted=audits.loc[audits.gate_pass,"symbol"].tolist()
    passed=len(accepted)>=config["minimum_assets"]
    return pd.DataFrame(series,index=sessions),audits,pd.concat(quality),sources,{"audit_pass":passed,"eligible_assets":accepted,"eligible_asset_count":len(accepted),"independently_verified_returns":0,"capability":CAPABILITY if passed else None,"label":LABEL,"action_master_sha256":sha(action_path),"manifest_sha256":sha(root/"FREE_NSE_DATA_MANIFEST.json"),"limits":"retrospective vendor snapshot, incomplete action master possible, historical revisions/publication time unverified; no independent return or execution certification"}


class ExploratoryStore:
    def __init__(self,run_dir):self.run=Path(run_dir)

    def load(self,capability,as_of):
        if capability!=CAPABILITY:raise ValueError("exploratory capability grants no other permission")
        gate=json.loads((self.run/"data_audit_gate.json").read_text())
        if not gate["audit_pass"]:raise ValueError("audit failed; no exploratory capability")
        receipt=json.loads((self.run/"completion_receipt.json").read_text())
        for n in ("exploratory_returns.parquet","input_sources.json","data_audit_gate.json"):
            if sha(self.run/n)!=receipt["output_sha256"][n]:raise ValueError("capability dataset hash changed")
        for s in json.loads((self.run/"input_sources.json").read_text()):
            if sha(s["normalized_path"])!=s["sha256"]:raise ValueError("vendor source changed")
        if pd.Timestamp(as_of)>pd.Timestamp("2023-12-31"):raise ValueError("exposed years excluded")
        frame=pd.read_parquet(self.run/"exploratory_returns.parquet")
        return frame.loc[:as_of,gate["eligible_assets"]].copy()
