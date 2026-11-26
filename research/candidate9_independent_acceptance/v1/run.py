"""Run bounded synthetic acceptance under a real-state write fuse."""
import importlib.util
import json
import os
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'outputs/rama_rank_candidate9_acceptance/v1'
sys.path.insert(0,str(ROOT))


def fuse():
    def protected(path):
        if not isinstance(path,(str,bytes,os.PathLike)):return False
        p=Path(os.fsdecode(path)).absolute()
        return p.is_relative_to(ROOT) and not p.is_relative_to(OUT)
    def hook(event,args):
        if event=='open':
            path,mode,flags=args
            if isinstance(path,(str,bytes,os.PathLike)) and Path(os.fsdecode(path)).name.startswith('.env'):raise PermissionError('MISSION_FORBIDS_SECRET_READ')
            if flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND) and protected(path):
                if flags&os.O_EXCL and flags&os.O_CREAT and os.path.lexists(path):raise FileExistsError(path)
                raise PermissionError('MISSION_FORBIDS_PROTECTED_WRITE:'+str(path))
        elif event in ['os.remove','os.rmdir','os.truncate','os.chmod','os.utime'] and protected(args[0]):raise PermissionError('MISSION_FORBIDS_PROTECTED_MUTATION')
        elif event in ['os.rename','os.link','os.symlink'] and any(protected(v) for v in args[:2]):raise PermissionError('MISSION_FORBIDS_PROTECTED_REPLACEMENT')
        elif event=='socket.connect':raise PermissionError('ACCEPTANCE_TEST_NETWORK_DISABLED')
    sys.addaudithook(hook)


class Record:
    def __init__(self,label):self.label=label
    def pytest_collection_modifyitems(self,session,config,items):
        with (OUT/(self.label+'_selection.json')).open('x') as f:json.dump(dict(version=int(os.environ.get('RAMA_ACCEPT_VERSION','9')),tests=[i.nodeid for i in items],synthetic_only=True,real_state_write_fused=True),f,indent=2)


if __name__=='__main__':
    label=sys.argv[1];fuse();import pytest
    sys.exit(pytest.main(['-q','-p','no:cacheprovider','-o','junit_family=xunit1',
        'research/candidate9_independent_acceptance/v1/test_acceptance.py',
        '--basetemp=/tmp/rama_candidate9_independent_'+label,
        '--junitxml='+str(OUT/(label+'.xml')),*sys.argv[2:]],plugins=[Record(label)]))
