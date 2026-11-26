"""Saved-output diagnostics only; no extra fits or selection."""
import importlib.metadata
import json
import numpy as np
import pandas as pd
from research.nse_data_recovery.controls import digest,json_new
from research.nse_data_recovery.audit import csv_new
from .download import OUT,DATA
from .data import parquet_new


def main():
    scores=pd.read_csv(OUT/"forecast_date_metrics.csv")
    base=scores[scores.model.eq("historical_mean")].set_index("decision_session")
    paired=[]
    for model in ("pooled_shrinkage","signal_reversal3"):
        own=scores[scores.model.eq(model)].set_index("decision_session").join(base[["mse","rank_ic"]],rsuffix="_baseline")
        ok=own.rank_ic.notna()&own.rank_ic_baseline.notna()
        paired.append(dict(model=model,matched_mse_dates=len(own),mean_mse_difference=float((own.mse-own.mse_baseline).mean()),
            relative_mse_reduction=float(1-own.mse.mean()/own.mse_baseline.mean()),
            defined_ic_dates=int(ok.sum()),undefined_constant_or_missing_ic_dates=int((~ok).sum()),
            own_rank_ic_on_defined_pairs=float(own.loc[ok,"rank_ic"].mean()),baseline_rank_ic_on_same_pairs=float(own.loc[ok,"rank_ic_baseline"].mean()),
            inference="DESCRIPTIVE_NOT_SIGNIFICANCE_OR_ALPHA_PROMOTION"))
    csv_new(OUT/"paired_forecast_comparisons.csv",paired)
    counts=scores.groupby("model").rank_ic.count().to_dict()
    json_new(OUT/"forecast_ic_coverage.json",dict(defined_rank_ic_dates={k:int(v) for k,v in counts.items()},
        warning="pooled shrinkage often collapses to one common forecast; undefined cross-sectional IC is not zero and is not comparable to 35-date IC means"))
    rec=json.loads((OUT/"tick_sample_receipt.json").read_text());d=pd.read_csv(rec["path"])
    b=["bid_px"]+[f"bid_px_{i}" for i in range(2,6)];a=["ask_px"]+[f"ask_px_{i}" for i in range(2,6)]
    q=["bid_qty","ask_qty"]+[f"{side}_qty_{i}" for side in ("bid","ask") for i in range(2,6)]
    crossed=d.bid_px.ge(d.ask_px)
    badorder=(np.diff(d[b].to_numpy(),axis=1)>=0).any(axis=1)|(np.diff(d[a].to_numpy(),axis=1)<=0).any(axis=1)
    dt=pd.to_datetime(d.datetime).dt.tz_localize("Asia/Kolkata")
    ltt=pd.to_datetime(d.ltt,unit="ms",utc=True)
    d["timestamp_utc"]=dt.dt.tz_convert("UTC");d["exchange_last_trade_timestamp_utc"]=ltt
    d["crossed_or_locked_quote"]=crossed;d["invalid_price_level_order"]=badorder
    d["timestamp_timezone_basis"]="publisher documentation says local time; Asia/Kolkata assumption, not independently attested clock"
    d["source_sha256"]=rec["sha256"];d["research_status"]="DEMONSTRATION_UNQUALIFIED_FOR_QUOTE_REPLAY_OR_MBO"
    parquet_new(DATA/"intraday/tickbytes_NIFTY_FUT_sample_AUDITED.parquet",d)
    json_new(OUT/"tick_sample_quality.json",dict(rows=len(d),crossed_or_locked_rows=int(crossed.sum()),invalid_level_order_rows=int(badorder.sum()),
        negative_quantity_rows=int(d[q].lt(0).any(axis=1).sum()),duplicate_timestamps=int(dt.duplicated().sum()),
        monotonic_timestamps=bool(dt.is_monotonic_increasing),session_dates=sorted(dt.dt.date.astype(str).unique().tolist()),
        last_trade_timestamp_older_than_quote_day=int((ltt.dt.tz_convert("Asia/Kolkata").dt.date<dt.dt.date).sum()),
        median_sample_gap_seconds=float(dt.diff().dt.total_seconds().median()),max_sample_gap_seconds=float(dt.diff().dt.total_seconds().max()),
        quote_replay_qualified=False,mbo=False,complete_trade_prints=False,
        explanation="sparse publisher demonstration with auction/stale/crossed quote anomalies; not evidence of continuous usable order book or a qualified live feed"))
    json_new(OUT/"environment_versions.json",{k:importlib.metadata.version(k) for k in ["huggingface_hub","pyarrow","pandas","numpy","scipy","scikit-learn"]})


if __name__=="__main__":main()
