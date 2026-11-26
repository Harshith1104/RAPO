"""Hash runtime, verify selected seals and recount the genuine ledger read-only."""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parent
ROOT = EVIDENCE.parents[2]
def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()

runtime = ROOT / "paper_trading/runtime"
env = (ROOT / ".env").stat()
hashes = {str(p.relative_to(ROOT)): digest(p) for p in sorted(runtime.rglob("*")) if p.is_file()}
if any(name.endswith(("-journal", "-wal", "-shm")) for name in hashes):
    raise RuntimeError("Runtime contains a database sidecar")
seals = {}
for area in ("rama_live_completion", "rama_x_ax2_official_recovery"):
    path = ROOT / f"outputs/{area}/v1/completion_receipt.json"
    raw = json.loads(path.read_text())
    pins = raw.get("sha256") or raw.get("artifacts")
    if pins is None:
        seals[area] = {"receipt_sha256": digest(path), "receipt_keys": list(raw)}
        continue
    errors = [name for name, h in pins.items() if not (ROOT/name).is_file() or digest(ROOT/name) != h]
    seals[area] = {"receipt_sha256": digest(path), "checked": len(pins), "mismatches": errors}
ledger = runtime / "prospective-b45.sqlite3"
with sqlite3.connect(ledger.as_uri() + "?mode=ro&immutable=1", uri=True) as db:
    db.row_factory = sqlite3.Row
    events = [dict(x) for x in db.execute("SELECT * FROM events ORDER BY seq")]
head = "0" * 64
for i, event in enumerate(events, 1):
    body = {k: event[k] for k in ("seq", "event_key", "kind", "created_at")}
    body.update(payload=json.loads(event["payload"]), previous_hash=head)
    encoded = json.dumps(body, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    assert event["seq"] == i and event["previous_hash"] == head
    head = hashlib.sha256(encoded).hexdigest()
    assert head == event["record_hash"]
registry_path = ROOT / "outputs/b4_9_1/v1/active_registry.json"
registry = json.loads(registry_path.read_text())
for section in ("protocol", "config", "calendar"):
    ref = registry[section]
    assert digest(ROOT / ref["file"]) == ref["sha256"]
control = json.loads((ROOT / registry["config"]["file"]).read_text())
candidate_path = ROOT / "outputs/rama_rank_control_capture_repair/v1/candidate_binding_receipt.json"
candidate = json.loads(candidate_path.read_text())
model = json.loads((ROOT / "outputs/rama_rank_control_capture_repair/v1/candidate_protocol_revision9.json").read_text())["model"]
assert digest(ROOT / model["file"]) == model["file_sha256"]
with sqlite3.connect((runtime/"b0-authorized.sqlite3").as_uri()+"?mode=ro&immutable=1", uri=True) as db:
    account = db.execute("SELECT cash_paise, (SELECT coalesce(max(id),0) FROM journal) FROM account").fetchone()
    positions = db.execute("SELECT symbol,quantity,cost_paise FROM positions ORDER BY symbol").fetchall()
    orders = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
data = dict(runtime=hashes, seals=seals, env_metadata=[env.st_mode,env.st_size,env.st_mtime_ns,env.st_ino],
            ledger=dict(events=len(events),head=head,predictions=sum("PREDICTION" in e["kind"] for e in events),
                        outcomes=sum("OUTCOME" in e["kind"] for e in events)),
            last_ledger_mode=json.loads(next(e["payload"] for e in reversed(events) if e["kind"]=="MODE")),
            registry_sha256=digest(registry_path),approved=registry["approval"],activated=registry["activation"],control=control,
            candidate=candidate,model_sha256=model["file_sha256"],
            account=dict(cash_paise=account[0],revision=account[1],positions=positions,existing_orders=orders))
output = EVIDENCE / f"state_{sys.argv[1]}.json"
with output.open("x") as target:
    json.dump(data,target,indent=2)
print({k:v for k,v in data.items() if k in ("ledger","account","seals","model_sha256")})
if sys.argv[1] == "after":
    assert json.loads((EVIDENCE/"state_before.json").read_text())==json.loads(output.read_text())
