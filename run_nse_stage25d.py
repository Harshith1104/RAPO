import argparse
from research.nse_recovery_stage25d.workflow import run

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--version",default="v1")
    args=parser.parse_args()
    print(run(version=args.version))
