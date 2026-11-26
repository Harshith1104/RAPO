"""Bounded metadata capture; never executes publisher code or fetches datasets."""
import json
from datetime import datetime, timezone
from pathlib import Path
from .controls import acquire, json_new

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "outputs/nse_a3_5_data_recovery/v1"


def main():
    items = []
    for owner, repo, label in (("tejhq", "tej-bazaar", "tej_code"),
                               ("ShabbirHasan1", "NSE-Data", "shabbir"),
                               ("QuantDev-stack", "TickBytes", "tickbytes")):
        base = f"https://api.github.com/repos/{owner}/{repo}"
        items += [(label + "_repo.json", base),
                  (label + "_tree.json", base + "/git/trees/HEAD?recursive=1")]
    items += [("tej_hf_repo.json", "https://huggingface.co/api/datasets/tejhq/indian-markets"),
              ("tej_hf_tree.json", "https://huggingface.co/api/datasets/tejhq/indian-markets/tree/main?recursive=true&limit=1000"),
              ("tej_hf_README.md", "https://huggingface.co/datasets/tejhq/indian-markets/raw/main/README.md")]
    receipts, used = [], 0
    for filename, url in items:
        item = dict(url=url, filename=filename, kind="repository_metadata", access="public",
                    permission="approved_for_requested_use", max_bytes=2_000_000)
        start = datetime.now(timezone.utc).isoformat()
        try:
            result = acquire(item, OUT / "source_evidence", execute=True, used=used)
            used += result.get("bytes", 0)
        except Exception as exc:
            result = {"status": "UNAVAILABLE", "reason": type(exc).__name__ + ": " + str(exc)}
        receipts.append(dict(item, started_utc=start, finished_utc=datetime.now(timezone.utc).isoformat(), **result))
        print(filename, result.get("status"), result.get("bytes"), flush=True)
    json_new(OUT / "metadata_receipts.json", receipts)


if __name__ == "__main__":
    main()
