"""Fail-closed acquisition and data-classification controls (recovery-v1)."""
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import urllib.request
from urllib.parse import urlsplit

HOSTS = {"www.nseindia.com", "nsearchives.nseindia.com", "huggingface.co",
         "api.github.com", "raw.githubusercontent.com", "upstox.com"}
MAX_FILE = 20_000_000  # deliberately much smaller than approval thresholds
MAX_TOTAL = 100_000_000


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def write_new(path, payload):
    """Exclusive publication: no existing output is overwritten."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as f:
        f.write(payload)


def json_new(path, value):
    write_new(path, (json.dumps(value, indent=2, allow_nan=False) + "\n").encode())


def inventory(root):
    root = Path(root)
    result = {}
    for p in sorted(root.rglob("*")):
        rel = p.relative_to(root)
        if any(x.startswith(".") or x == "__pycache__" or x.startswith("build")
               or x in {"node_modules", "venv"} for x in rel.parts):
            continue
        if p.is_file():
            result[str(rel)] = digest(p)
    return result


def validate_request(item, used=0):
    u = urlsplit(item["url"])
    if u.scheme != "https" or u.hostname not in HOSTS or u.username or u.password or u.port or u.fragment:
        raise ValueError("not an allowlisted ordinary HTTPS URL")
    if any(x in u.query.lower() for x in ("token", "secret", "password", "key=")):
        raise ValueError("credentials must never enter manifests")
    if item.get("access") != "public" or item.get("permission") != "approved_for_requested_use":
        raise ValueError("access/license review required")
    if item.get("known_blocked"):
        raise ValueError("known inaccessible route: manual acquisition only")
    if item.get("kind") not in {"documentation", "repository_metadata", "market_data"}:
        raise ValueError("unknown acquisition type")
    if item["kind"] != "market_data" and u.path.lower().endswith((".csv", ".parquet", ".zip", ".gz")):
        raise ValueError("market files cannot be relabelled documentation")
    if item["kind"] == "market_data":
        if not item.get("rights_evidence") or not item.get("expected_sha256"):
            raise ValueError("market data requires rights evidence and expected checksum")
        if not item.get("symbols") or not item.get("dates") or len(set(item["symbols"])) > 3 or len(set(item["dates"])) > 3:
            raise ValueError("maximum three pilot symbols and dates")
    limit = item.get("max_bytes", 1_000_000)
    if not isinstance(limit, int) or not 0 < limit <= MAX_FILE or used + limit > MAX_TOTAL:
        raise ValueError("bounded transfer budget exceeded")
    if Path(item["filename"]).name != item["filename"] or item["filename"] in {"", ".", ".."}:
        raise ValueError("unsafe destination filename")
    return limit


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl).hostname != urlsplit(req.full_url).hostname:
            raise ValueError("cross-host redirect requires separate review")
        if urlsplit(newurl).scheme != "https":
            raise ValueError("HTTPS downgrade blocked")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def acquire(item, directory, *, execute=False, used=0):
    """One attempt, no crawl/cookies, exclusive atomic publication.

    Resume means checksum-validated reuse of a completed file. Interrupted .part
    bytes are never appended without validators: a later explicit attempt safely
    restarts from byte zero. No unsafe HTTP Range assumptions.
    """
    limit = validate_request(item, used)
    if not execute:
        return {"status": "DRY_RUN", "url": item["url"], "max_bytes": limit}
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    final = directory / item["filename"]
    expected = item.get("expected_sha256")
    if final.exists():
        actual = digest(final)
        if not expected or actual != expected:
            raise ValueError("existing file lacks matching expected checksum")
        return {"status": "RESUMED_VERIFIED_COMPLETE", "sha256": actual, "bytes": final.stat().st_size}
    if shutil.disk_usage(directory).free < limit + 10_000_000:
        raise ValueError("insufficient free disk")
    part = directory / (item["filename"] + ".part")
    if part.is_symlink() or (part.exists() and (not part.is_file() or part.stat().st_nlink != 1)):
        raise ValueError("unsafe partial-file alias; refuse to overwrite another artifact")
    # A previous interrupted file belongs to this exact destination; explicit
    # restart only. No broader directory deletion and no trusted partial result.
    opener = urllib.request.build_opener(SafeRedirect())
    with opener.open(urllib.request.Request(item["url"], headers={"User-Agent": "BTP-academic-data-audit/1.0"}), timeout=10) as r:
        if r.status != 200:
            raise ValueError("expected complete HTTP 200 response")
        if r.headers.get("Content-Length") and int(r.headers["Content-Length"]) > limit:
            raise ValueError("response exceeds byte ceiling")
        total = 0
        fd = os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as f:
            while True:
                block = r.read(min(65536, limit - total + 1))
                if not block:
                    break
                total += len(block)
                if total > limit:
                    raise ValueError("stream exceeds byte ceiling")
                f.write(block)
            f.flush()
            os.fsync(f.fileno())
        if r.headers.get("Content-Length") and total != int(r.headers["Content-Length"]):
            raise ValueError("interrupted/truncated response")
        actual = digest(part)
        if expected and actual != expected:
            raise ValueError("checksum mismatch: partial remains quarantined")
        # link is exclusive and atomic; concurrent publication cannot overwrite.
        os.link(part, final)
        part.unlink()
        return {"status": "ACQUIRED", "url": item["url"], "final_url": r.url,
                "sha256": actual, "bytes": total, "last_modified": r.headers.get("Last-Modified")}


def classify(fields):
    fields = set(fields)
    if {"order_id", "event_type", "sequence", "timestamp", "trade_order_reference"} <= fields:
        return "MBO_CANDIDATE_REQUIRES_LIFECYCLE_RECONSTRUCTION"
    if {"bid_price", "ask_price", "bid_quantity", "ask_quantity"} <= fields:
        return "MBP"
    if {"timestamp", "trade_price", "trade_quantity"} <= fields:
        return "TRADE_PRINTS"
    if {"open", "high", "low", "close", "volume"} <= fields:
        return "OHLCV_REQUIRES_FREQUENCY_METADATA"
    return "UNCLASSIFIED"


def validate_snapshot(row, previous=None):
    """Synthetic-test utility, not an active broker collector or MBO importer."""
    if not row.get("instrument") or not row.get("timestamp") or not row.get("session"):
        raise ValueError("identity/timestamp/session missing")
    from datetime import datetime
    ts = datetime.fromisoformat(row["timestamp"])
    if ts.tzinfo is None or ts.date().isoformat() != row["session"]:
        raise ValueError("timezone/session mismatch")
    bids, asks = row["bids"], row["asks"]
    if not bids or not asks:
        raise ValueError("incomplete snapshot")
    for price, quantity in bids + asks:
        if not math.isfinite(price) or not math.isfinite(quantity) or price <= 0 or quantity < 0:
            raise ValueError("invalid level")
    if any(a[0] <= b[0] for a, b in zip(bids, bids[1:])) or any(a[0] >= b[0] for a, b in zip(asks, asks[1:])):
        raise ValueError("depth ordering")
    if bids[0][0] >= asks[0][0]:
        raise ValueError("locked/crossed continuous-market snapshot")
    if previous is not None:
        if row["instrument"] != previous["instrument"]:
            raise ValueError("mixed instrument stream")
        if row["session"] == previous["session"]:
            if ts <= datetime.fromisoformat(previous["timestamp"]):
                raise ValueError("nonmonotonic timestamp")
            if row.get("connection") != previous.get("connection") and not row.get("gap_flag"):
                raise ValueError("unmarked reconnect gap")
            if "sequence" in row and "sequence" in previous and row["sequence"] != previous["sequence"] + 1 and not row.get("gap_flag"):
                raise ValueError("unmarked sequence gap")
        elif ts <= datetime.fromisoformat(previous["timestamp"]) or row["session"] < previous["session"]:
            raise ValueError("session rollback")
        elif not row.get("session_reset"):
            raise ValueError("session reset required")
    return {"class": "MBP", "queue_reconstruction": False,
            "exchange_sequence_available": "sequence" in row,
            "gap_flag": bool(row.get("gap_flag"))}
