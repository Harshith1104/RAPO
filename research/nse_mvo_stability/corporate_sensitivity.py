"""One action-specific sensitivity; not a model/configuration search."""
import json
import numpy as np
import pandas as pd
from research.nse_direct_a35.data import FreeSourceStore
from research.nse_direct_a35 import CAPABILITY
from research.nse_direct_a35.numerics import estimate
from research.nse_data_recovery.controls import json_new
from research.nse_data_recovery.audit import csv_new
from .audit import OUT as BASE,DATA
from .optimizer import allocate,Constraints,METHODS,target_turnover
from . import LABEL


def main():
    out=BASE.parent/"v2"
    json_new(out/"corporate_action_sensitivity_protocol.json",dict(
        diagnostic="extend action blackout by one more session (event+2), fixed before computing this diagnostic",
        purpose="requested action-specific assumption sensitivity; complements generic1pct-screen insufficiency checks",
        new_constructors=0,gate_D_core_changed=False,minimum_synchronous_rows=126))
    r=FreeSourceStore().load_returns(capability=CAPABILITY,as_of="2023-12-31")
    flags=pd.read_parquet(DATA/"normalized/return_quality_flags.parquet")
    event=flags.pivot(index="date",columns="symbol",values="action_effective_date").reindex_like(r).fillna(False)
    stricter=r.mask(event.shift(2,fill_value=False))
    cases=json.loads((out/"attempt_registry.json").read_text())["case_inputs"]
    baseweights=pd.read_csv(out/"target_weights.csv")
    rows=[];skips=[];prior={m:np.full(40,.9/40) for m in METHODS}
    for case in cases:
        date=case["decision_session"];assets=case["assets"];cutoff=case["information_through"]
        h=stricter.loc[:cutoff,assets].tail(252);complete=h.dropna()
        valid=len(complete)>=126 and h.count().ge(126).all()
        for method in METHODS:
            b=baseweights[(baseweights.date==date)&baseweights.method.eq(method)&baseweights.symbol.ne("CASH")].set_index("symbol").weight.reindex(assets).to_numpy()
            if valid:
                cov,_=estimate(complete.to_numpy(),"ledoit_wolf")
                mu=h.mean().clip(-.02,.02).to_numpy();se=(h.std()/np.sqrt(h.count())).to_numpy()
                try:
                    w,d=allocate(mu,cov,se,prior[method],np.ones(40,bool),Constraints(),method=method)
                    rows.append(dict(date=date,method=method,scenario="action_blackout_event_plus2",category="ASSUMPTION",training_rows=len(complete),
                        L1_stock_distance=float(abs(w-b).sum()),max_absolute_weight_change=float(abs(w-b).max()),hypothetical_stock_cash_turnover=target_turnover(w,b),
                        cash=d["cash"],constraint_violation=d["constraint_violation"],label=LABEL))
                except ValueError as e:skips.append(dict(date=date,method=method,status="FAILED_NO_TARGET",reason=str(e)))
            else:skips.append(dict(date=date,method=method,status="NOT_ELIGIBLE",training_rows=len(complete),reason="minimum126 synchronous observations not met"))
            prior[method]=b
    if rows:csv_new(out/"corporate_action_weight_sensitivity.csv",rows)
    json_new(out/"corporate_action_sensitivity_skips.json",skips)
    print("Action-specific comparisons",len(rows),"not eligible/failures",len(skips),flush=True)


if __name__=="__main__":main()
