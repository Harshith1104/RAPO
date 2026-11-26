"""Run only the separately versioned Stage 2 predictive-risk experiment."""
import argparse
from research.nse_risk_stage2.experiment import run

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--baselines-only", action="store_true")
    parser.add_argument("--finalize-saved", action="store_true", help="Validate and report completed saved trials without any model fit")
    parser.add_argument("--refresh-reports", action="store_true", help="Read-only saved-result reporting; never fit models")
    args = parser.parse_args()
    if args.refresh_reports:
        from research.nse_risk_stage2.evaluation import refresh_reports
        print(refresh_reports())
    elif args.finalize_saved:
        from research.nse_risk_stage2.evaluation import finalize_saved
        print(finalize_saved())
    else:
        print(run(baselines_only=args.baselines_only))
