"""Read selected publisher documentation at captured Git revisions, not data."""
import json
from datetime import datetime, timezone
from .discover import OUT
from .controls import acquire, json_new


def main():
    ev = OUT / "source_evidence"
    specs = {
        "tej_code": ("tejhq/tej-bazaar", ["LICENSE", "pipeline/parse.py", "pipeline/actions/factors.py", "pipeline/actions/back_adjust.py", "pipeline/actions/derive.py", "pipeline/instrument.py", "pipeline/holidays.py"]),
        "shabbir": ("ShabbirHasan1/NSE-Data", ["README.md", "LICENSE"]),
        "tickbytes": ("QuantDev-stack/TickBytes", ["LICENSE", "README.md", "docs/schema.md", "docs/data_dictionary.md", "docs/dataset_coverage.md"]),
    }
    results = []
    for label, (repo, paths) in specs.items():
        rev = json.loads((ev / (label + "_tree.json")).read_text())["sha"]
        for path in paths:
            # Capture source text as inert .txt, never import or run it.
            item = dict(url=f"https://raw.githubusercontent.com/{repo}/{rev}/{path}",
                        filename=label + "_" + path.replace("/", "_") + ".txt",
                        kind="documentation", access="public", permission="approved_for_requested_use", max_bytes=100_000)
            at = datetime.now(timezone.utc).isoformat()
            try:
                result = acquire(item, ev, execute=True)
            except Exception as exc:
                result = dict(status="UNAVAILABLE", reason=str(exc))
            results.append(dict(item, retrieved_at_utc=at, **result))
            print(item["filename"], result["status"], flush=True)
    json_new(OUT / "documentation_receipts.json", results)


if __name__ == "__main__":
    main()
