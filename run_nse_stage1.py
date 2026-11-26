import argparse
import json
from research.nse_alpha_stage1.experiment import run

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare-only", action="store_true")
    args = parser.parse_args()
    print(json.dumps(run(prepare_only=args.prepare_only), indent=2))
