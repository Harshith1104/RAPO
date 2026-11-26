"""Explicit one-shot operator CLI. No ON command or automatic recording task."""
import argparse,json
from .adapter import MonthlyRecorder
from .evaluation import evaluate
from .evidence import OUT
from .registry import default_paths
from research.protocol_b49.registry import read


def main():
    config,calendar=default_paths()
    p=argparse.ArgumentParser();p.add_argument('--config',default=config)
    p.add_argument('command',choices=['status','preflight','record','mature-due','evaluate'])
    p.add_argument('--calendar',default=calendar);p.add_argument('--bundle');p.add_argument('--signal')
    a=p.parse_args();adapter=MonthlyRecorder(a.config)
    try:
        if a.command=='status':result=adapter.status()
        elif a.command=='evaluate':
            c=adapter.config;result=evaluate(adapter._events(),adapter.protocol,c['protocol_hash'],now=adapter.now(),namespace=c['namespace'])
        else:
            if not a.bundle:raise ValueError('REVIEWED_SOURCE_BUNDLE_REQUIRED')
            cal=read(a.calendar)
            if a.command=='preflight':
                result=adapter.preflight(cal,a.bundle,a.signal);result.pop('snapshot',None)
            elif a.command=='record':result=adapter.record(cal,a.bundle,a.signal)
            else:result=adapter.mature_due(cal,a.bundle)
    except (ValueError,PermissionError,OSError,KeyError) as e:
        result=dict(status='ABSTAIN',reason=str(e) if isinstance(e,(ValueError,PermissionError)) else 'INPUT_OR_SOURCE_UNAVAILABLE',recorded=False)
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=='__main__':main()
