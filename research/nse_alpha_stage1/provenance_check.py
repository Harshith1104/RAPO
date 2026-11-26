"""Bounded two-file official quote comparison; never unblocks execution."""
from datetime import datetime, timezone
import io
import json
from pathlib import Path
import urllib.request
import zipfile

import pandas as pd

from .data import digest


def verify_two_split_sessions(root="."):
    root = Path(root).resolve()
    output = root / "outputs/nse_a3_4_stage1/provenance_bounded_check"
    output.mkdir(parents=True, exist_ok=True)
    if (output / "receipt.json").exists():
        return json.loads((output / "receipt.json").read_text())
    receipts, comparisons = [], []
    vendor = pd.read_parquet(root / "research_data/normalized/daily/aswinv90/TATASTEEL.parquet").set_index("date")
    for date, name in [("2022-07-27", "cm27JUL2022bhav.csv.zip"), ("2022-07-28", "cm28JUL2022bhav.csv.zip")]:
        url = "https://nsearchives.nseindia.com/content/historical/EQUITIES/2022/JUL/" + name
        item = {"date": date, "url": url, "purpose": "bounded_noncommercial_price_unit_verification", "requested_files": 1}
        try:
            with urllib.request.urlopen(url, timeout=20) as response:
                payload = response.read(2_000_001)
            if len(payload) > 2_000_000:
                raise ValueError("bounded response exceeded 2 MB")
            archive = zipfile.ZipFile(io.BytesIO(payload))
            files = [n for n in archive.namelist() if n.lower().endswith(".csv")]
            if len(files) != 1:
                raise ValueError("unexpected official archive structure")
            quotes = pd.read_csv(io.BytesIO(archive.read(files[0])))
            selected = quotes[(quotes.SYMBOL == "TATASTEEL") & (quotes.SERIES == "EQ")]
            if len(selected) != 1:
                raise ValueError("unique TATASTEEL EQ record not found")
            path = output / name
            path.write_bytes(payload)
            quote = selected.iloc[0]
            original = vendor.loc[pd.Timestamp(date)]
            for field in ["OPEN", "HIGH", "LOW", "CLOSE"]:
                comparisons.append({"date": date, "symbol": "TATASTEEL", "field": field,
                                    "official_quote": float(quote[field]), "vendor_observation": float(original[field.lower()]),
                                    "vendor_over_official": float(original[field.lower()] / quote[field]),
                                    "interpretation": "price_unit_comparison_only_not_full_dataset_qualification"})
            item.update(status="DOWNLOADED_AND_PARSED_TWO_SESSION_SCOPE_ONLY", bytes=len(payload), sha256=digest(path))
        except Exception as exc:
            item.update(status="NOT_VERIFIED", reason=f"{type(exc).__name__}: {exc}")
        receipts.append(item)
    pd.DataFrame(comparisons).to_csv(output / "TATASTEEL_official_comparison.csv", index=False)
    receipt = {"schema_version": "nse-bounded-provenance-check-v1", "checked_at_utc": datetime.now(timezone.utc).isoformat(),
               "source": "National Stock Exchange of India", "source_acknowledgement": "NSE official historical bhavcopy, personal/noncommercial educational research",
               "policy_sources": ["https://www.nseindia.com/static/nse-copyright", "https://www.nseindia.com/static/market-data/nse-data-policy"],
               "requests": receipts, "historical_execution_gate": "REMAINS_BLOCKED",
               "price_reconstruction_performed": False, "signal_results_affected": False}
    (output / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


if __name__ == "__main__":
    print(json.dumps(verify_two_split_sessions(), indent=2))
