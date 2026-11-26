import argparse
from research.nse_exploratory_a352.workflow import run

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--audit-only",action="store_true");parser.add_argument("--score-saved-v2",action="store_true")
    args=parser.parse_args()
    if args.score_saved_v2:
        from research.nse_exploratory_a352.rescore import run as score
        print(score())
    else:
        print(run(audit_only=args.audit_only))
