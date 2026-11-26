"""Manifest-driven transfers. Default dry-run; explicit execution only."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from .controls import acquire, json_new, validate_request


def run(manifest, destination, execute=False):
    if manifest.get("schema_version") != "bounded-recovery-requests-v1":
        raise ValueError("unsupported manifest version")
    items = manifest["requests"]
    if len(items) > 20:
        raise ValueError("at most 20 explicitly enumerated files; no crawl")
    # Validate the whole batch BEFORE any transfer or filesystem writes.
    budget = 0
    symbols, dates = {}, {}
    for item in items:
        budget += validate_request(item, used=budget)
        if item["kind"] == "market_data":
            provider = item.get("provider_id")
            if not provider:
                raise ValueError("market source provider identity required")
            symbols.setdefault(provider, set()).update(item["symbols"])
            dates.setdefault(provider, set()).update(item["dates"])
            if len(symbols[provider]) > 3 or len(dates[provider]) > 3:
                raise ValueError("combined per-source pilot scope exceeded")
    receipts, used = [], 0
    for item in items:
        at = datetime.now(timezone.utc).isoformat()
        try:
            result = acquire(item, destination, execute=execute, used=used)
            used += result.get("bytes", 0)
        except Exception as exc:
            result = {"status": "FAILED_NO_RETRY", "error_type": type(exc).__name__,
                      "reason": "transfer failed; inspect controlled source manually"}
        receipts.append({"filename": item["filename"], "source_url": item["url"],
                         "kind": item["kind"], "attempt_at_utc": at, **result})
        if result["status"] == "FAILED_NO_RETRY":
            break  # circuit breaker; rest of this manifest not attempted
        if execute:
            time.sleep(2)  # respectful fixed spacing; no backoff loops
    return {"schema_version": "bounded-recovery-receipts-v1", "execute": execute,
            "budget_bytes": budget, "actual_bytes": used, "receipts": receipts,
            "not_attempted": len(items) - len(receipts)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--manifest", required=True, type=Path)
    p.add_argument("--destination", required=True, type=Path)
    p.add_argument("--execute", action="store_true")
    p.add_argument("--receipt", type=Path)
    args = p.parse_args()
    result = run(json.loads(args.manifest.read_text()), args.destination, args.execute)
    if args.receipt:
        json_new(args.receipt, result)
    else:
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
