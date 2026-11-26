"""Additional factual diagnostics, not transformed or certified returns."""
import io
import json
import zipfile
import pandas as pd
from research_pipeline.loader import ResearchDataStore
from .discover import ROOT, OUT
from .audit import csv_new
from .controls import digest, json_new


def main():
    store = ResearchDataStore(ROOT / "FREE_NSE_DATA_MANIFEST.json")
    actions_path = ROOT / "research_data/raw/indian_daily/CORPORATE_ACTIONS/corporate_actions.parquet"
    actions = pd.read_parquet(actions_path)
    rows = []
    for source in json.loads((OUT / "source_manifest.json").read_text()):
        with zipfile.ZipFile(source["path"]) as z:
            d = pd.read_csv(io.BytesIO(z.read(source["member"])))
        legacy = source["schema"] == "NSE_CM_LEGACY_CSV_v1"
        sym, series = ("SYMBOL", "SERIES") if legacy else ("TckrSymb", "SctySrs")
        trade = "TOTALTRADES" if legacy else "TtlNbOfTxsExctd"
        for _, q in d[d[sym].isin(["RELIANCE","HDFCBANK","ICICIBANK","INFY","TCS"]) & d[series].eq("EQ")].iterrows():
            vendor = store.load_bars(q[sym], start=source["session"], end=source["session"], as_of=source["session"])
            row = dict(symbol=q[sym], session=source["session"], series="EQ", isin=q.ISIN,
                nse_total_trades=int(q[trade]) if trade in d and pd.notna(q[trade]) else None,
                raw_label_aliases_equal_base=None, vendor_adjclose=None,
                price_basis="unadjusted quote in claimed official source; numerical vendor comparison separate",
                action_review="MISSING_COMPLETE_INDEPENDENT_INTERVAL_REVIEW",
                vendor_events_on_session=";".join(actions[(actions.Symbol==q[sym]) & (actions.Ex_Date.astype(str)==source["session"])].Purpose.astype(str)),
                action_source_sha256=digest(actions_path),
                action_trust="VENDOR_METADATA_NOT_INDEPENDENT; ex-date strings not historical publication timestamps",
                source_publication_timestamp=None,
                conservative_availability="next canonical session close or later evidenced release/ingestion; actual vintage unknown")
            if not vendor.empty:
                v = vendor.iloc[0]
                row["raw_label_aliases_equal_base"] = all(abs(float(v["raw_"+f])-float(v[f])) < 1e-12 for f in ("open","high","low","close"))
                row["vendor_adjclose"] = float(v.adjusted_close)
            rows.append(row)
    csv_new(OUT / "price_identity_action_review.csv", rows)
    json_new(OUT / "action_evidence_pointer.json", dict(
        path="research/nse_price_stage25c/evidence.json", sha256=digest(ROOT/"research/nse_price_stage25c/evidence.json"),
        scope="prior official/issuer document review retained; no new completeness review; do not treat retrospective action facts as historically published features"))


if __name__ == "__main__":
    main()
