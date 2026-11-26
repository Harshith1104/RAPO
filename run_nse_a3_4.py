"""Run only the Stage 0 archive audit; enforce the research stop/go gate."""
import argparse
import json
from pathlib import Path

from research.nse_alpha_lab.audit import require_stage_one_clearance, run_stage_zero


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["0", "1"], default="0")
    arguments = parser.parse_args()
    if arguments.stage == "1":
        gate_path = Path("outputs/nse_a3_4/stage0/stage_gate.json")
        if not gate_path.exists():
            parser.error("Stage 0 must complete before Stage 1")
        require_stage_one_clearance(json.loads(gate_path.read_text()))
        raise SystemExit("Stage 1 research has not been implemented pending clearance")
    print(json.dumps(run_stage_zero(), indent=2))
