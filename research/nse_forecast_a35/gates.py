import json
from pathlib import Path

import pandas as pd

from research.nse_provenance_stage25.pipeline import CertifiedStore,sha


def audit(root):
    root=Path(root)
    original=root/"outputs/nse_a3_4_stage2_5/v1/certification_manifest.json"
    historical=json.loads(original.read_text())
    rows=historical["records"]
    independently_verified=sum(r.get("analytical_return_independently_verified",False) for r in rows)
    product=root/"outputs/nse_a3_4_stage2_5d/v1/verified_analytical_returns_EMPTY.parquet"
    count=len(pd.read_parquet(product))
    denial=None
    try:
        CertifiedStore(root).load("TCS","2023-01-16","analytical_return")
    except ValueError as error:
        denial=str(error)
    if independently_verified or count or denial is None:
        raise RuntimeError("capability state differs from frozen audit; explicit new study review required")
    return {"stage_A_historical_input_gate":"BLOCKED","independently_verified_adjusted_return_rows":independently_verified,"verified_return_product_rows":count,"strict_loader_denial":denial,"references":{str(original.relative_to(root)):sha(original),str(product.relative_to(root)):sha(product)},"distinction":"vendor internally reconciled return research previously admitted is NOT independently verified adjusted-return capability required by this brief","price_reference_rows_do_not_supply_return_chain":True,"historical_trials_allowed":False,"stages_B_C_D":"NOT_STARTED_GATE_BLOCKED"}


def historical_return_read(root,symbol,session):
    """No relaxed flag or raw/adjusted column fallback is exposed."""
    return CertifiedStore(root).load(symbol,session,"analytical_return")
