from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pandas as pd

from .core import digest, inventory, verify_inventory, load_data, targets, features, baseline_forecasts


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, default=str, allow_nan=False) + "\n")


def prepare(root):
    out = root / "outputs/nse_a3_4_stage2/v1"
    specification = root / "research/nse_risk_stage2/protocol.json"
    cfg = json.loads(specification.read_text())
    if not out.exists():
        protected = inventory(root)
        out.mkdir(parents=True)
        save_json(out / "protocol_frozen.json", {"version": cfg["version"], "frozen_at_utc": datetime.now(timezone.utc).isoformat(), "protocol_sha256": digest(specification), "protocol": cfg, "protected_hashes": protected, "git": "not-a-git-worktree"})
    frozen = json.loads((out / "protocol_frozen.json").read_text())
    if frozen["protocol_sha256"] != digest(specification):
        raise RuntimeError("frozen protocol modified")
    verify_inventory(root, frozen["protected_hashes"])
    return out, cfg, frozen


def checked_test(root, out, name, arguments):
    if (out / f"{name}.log").exists():
        attempt = 2
        while (out / f"{name}_attempt{attempt}.log").exists():
            attempt += 1
        name = f"{name}_attempt{attempt}"
    result = subprocess.run(arguments, cwd=root, capture_output=True, text=True)
    (out / f"{name}.log").write_text(result.stdout + result.stderr)
    save_json(out / f"{name}.json", {"command": arguments, "exit_code": result.returncode, "executed_at_utc": datetime.now(timezone.utc).isoformat()})
    if result.returncode:
        raise RuntimeError(f"{name} failed; see log")


def run(root=".", baselines_only=False):
    root = Path(root).resolve()
    out, cfg, frozen = prepare(root)
    if (out / "completion_receipt.json").exists():
        return {"status": "READ_EXISTING_COMPLETED_STAGE2", "output": str(out)}
    if not (out / "baseline_gate.json").exists():
        checked_test(root, out, "baseline_tests", [sys.executable, "-m", "pytest", "research/nse_risk_stage2/tests/test_baselines.py", "-q"])
        data, audit, provenance, flags = load_data(root, cfg)
        y = targets(data["return"], cfg)
        x, c = features(data)
        if y.loc[y.index.year >= 2021, ["variance_1", "variance_5"]].notna().mean().min() < .90:
            raise RuntimeError("target coverage gate failed")
        data.to_parquet(out / "audited_daily_inputs.parquet")
        y.to_parquet(out / "targets.parquet")
        x.to_parquet(out / "hmm_features.parquet")
        c.to_parquet(out / "classifier_features.parquet")
        flags.to_parquet(out / "observation_flags.parquet")
        save_json(out / "data_audit.json", audit)
        save_json(out / "input_provenance.json", provenance)
        predictions, diagnostics = [], []
        for year in cfg["evaluation_years"]:
            forecasts, details = baseline_forecasts(data, y, c, year, cfg)
            diagnostics.append({"fold": year, **details})
            for model, f in forecasts.items():
                predictions.append(f.loc[f.index.year == year].assign(model=model, fold=year))
        pd.concat(predictions).to_parquet(out / "baseline_predictions.parquet")
        save_json(out / "baseline_parameters.json", diagnostics)
        save_json(out / "baseline_gate.json", {"gate_A": "PASS_WITH_DAILY_VENDOR_AND_TIMESTAMP_LIMITATIONS", "gate_B": "PASS", "completed_before_any_historical_HMM_fit": True, "at_utc": datetime.now(timezone.utc).isoformat(), "code_sha256": {str(p.relative_to(root)): digest(p) for p in (root / "research/nse_risk_stage2").glob("*.py")}, "baselines_sha256": digest(out / "baseline_predictions.parquet"), "protected_files_unchanged": verify_inventory(root, frozen["protected_hashes"])})
    if baselines_only:
        return {"status": "BASELINE_GATE_PASSED_NO_HMM_FITS", "output": str(out)}
    from .evaluation import complete
    return complete(root, out, cfg, frozen)
