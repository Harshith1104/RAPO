"""Check archived-date and expired-date read semantics on a disposable snapshot."""
from datetime import datetime, timedelta
from fastapi.testclient import TestClient
from demo_app import create_app

app = create_app()
original_clock = app.state.engine.clock
with TestClient(app) as client:
    response = client.get("/api/v2/strategy-terminal")
    response.raise_for_status()
    current = response.json()
    assert not current["completion"]["current_master"]["valid"]
    assert current["account"]["valuation_paise"] is None
    captured = datetime.fromisoformat(current["completion"]["current_master"]["verified_at"])
    app.state.engine.clock = lambda: captured + timedelta(minutes=1)
    response = client.get("/api/v2/strategy-terminal")
    response.raise_for_status()
    archived = response.json()
    assert archived["completion"]["current_master"]["valid"]
    assert archived["account"]["positions"][0]["identity_scope"] == "HASH_VERIFIED_CURRENT_MASTER"
    assert archived["account"]["valuation_paise"] is None
    app.state.engine.clock = original_clock
print("2 dated-master checks passed. The clock override was confined to an isolated historical test.")
