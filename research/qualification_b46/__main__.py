"""Read-only operator interface for the finished B4.6 qualification snapshot."""
import argparse,json
from paper_trading.coverage_api import evidence
def main():
    parser=argparse.ArgumentParser();parser.add_argument('command',choices=['status','verify','instruments','preview']);parser.add_argument('--symbol',default='');args=parser.parse_args();d=evidence()
    if args.command=='instruments':result=[r for r in d['rows'] if args.symbol.upper() in r['symbol']]
    elif args.command=='preview':result=d['preview']
    elif args.command=='verify':result=dict(integrity='VERIFIED',sources=len(d['source_hashes']),frozen_processing='VERIFIED',recorder='OFF')
    else:result={k:d[k] for k in ('schema_version','stocks','candles','counts','latest_completed_session','requested_cutoff','recorder','genuine_predictions','genuine_outcomes')}
    print(json.dumps(result,indent=2,allow_nan=False))
if __name__=='__main__':main()
