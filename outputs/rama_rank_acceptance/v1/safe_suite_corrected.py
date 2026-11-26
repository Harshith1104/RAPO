"""Coordinator's bounded regression selector and real-state write fuse.

No old test is edited or xfailed. Every excluded node/reason is recorded.
Mutating fixtures use pytest's independent /tmp basetemp. Existing source,
accounts,receipts and genuine ledger are read-only under a Python audit hook.
"""
import ast
import importlib.util
import json
import os
import sqlite3
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
BASE=Path(os.environ.get('RAMA_SAFE_BASETEMP','/tmp/rama_dual_mission_safe_regression'))
FORBIDDEN={'ShareAccount','run_backtest','create_app'}

def module_order_cases(path):
    tree=ast.parse(Path(path).read_text());defs={n.name:n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
    calls={};direct=set()
    for name,node in defs.items():
        refs=set()
        for n in ast.walk(node):
            if not isinstance(n,ast.Call):continue
            callee=n.func.id if isinstance(n.func,ast.Name) else n.func.attr if isinstance(n.func,ast.Attribute) else ''
            refs.add(callee)
            if callee in FORBIDDEN or callee in {'trade','place_order','submit_order','execute_order'}:direct.add(name)
        calls[name]=refs
    affected=set(direct)
    while True:
        extra={name for name,refs in calls.items() if refs&affected}
        if extra<=affected:break
        affected|=extra
    return affected

class Selection:
    def pytest_collection_modifyitems(self,session,config,items):
        cache={};selected=[];excluded=[]
        for item in items:
            path=Path(str(item.path)).resolve();rel=str(path.relative_to(ROOT));reason=None
            if rel.startswith('paper_trading/tests/'):
                reason='Application/account/order suite outside no-account-execution mission'
            else:
                if path not in cache:cache[path]=module_order_cases(path)
                testname=item.originalname or item.name.split('[')[0]
                if testname in cache[path]:reason='Static call path reaches account trade,application initialization or backtest execution'
            if reason:excluded.append(dict(id=item.nodeid,reason=reason))
            else:selected.append(item)
        config.hook.pytest_deselected(items=[i for i in items if i not in selected]);items[:]=selected
        path=OUT/(os.environ.get('RAMA_SAFE_RECEIPT','safe_selection.json'))
        with path.open('x') as f:json.dump(dict(selected=[i.nodeid for i in selected],deselected=excluded,
            baseline_temp=str(BASE),old_tests_modified=False,legacy_expected_failures_unchanged=True,
            isolation='Real protected state write-fused;all fixture mutations must be under scratch /tmp'),f,indent=2)

def fuse():
    before=json.loads((OUT/'before.json').read_text());protected={str((ROOT/p).resolve()) for p in before['files']}
    runtime=(ROOT/'paper_trading/runtime').resolve();secrets={'.env','.aws','.codex'}
    def forbidden(path):
        if not isinstance(path,(str,bytes,os.PathLike)):return False
        p=Path(os.fsdecode(path)).absolute()
        return str(p.resolve()) in protected or p.resolve().is_relative_to(runtime)
    def hook(event,args):
        if event=='open':
            path,mode,flags=args
            if isinstance(path,(str,bytes,os.PathLike)):
                name=Path(os.fsdecode(path)).name
                if name.startswith('.env') and Path(os.fsdecode(path)).absolute().is_relative_to(ROOT):raise PermissionError('MISSION_FORBIDS_SECRET_READ')
            write=bool(flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND))
            if write and forbidden(path):
                # Preserve exclusive-create's occupied-file failure without
                # allowing ANY protected write. The hook itself rejects it.
                if flags & os.O_EXCL and flags & os.O_CREAT and os.path.lexists(path):
                    import errno
                    raise FileExistsError(errno.EEXIST,os.strerror(errno.EEXIST),os.fsdecode(path))
                raise PermissionError('MISSION_FORBIDS_PROTECTED_WRITE:'+str(path))
        elif event in ['os.remove','os.rmdir','os.truncate','os.chmod','os.utime'] and forbidden(args[0]):
            raise PermissionError('MISSION_FORBIDS_PROTECTED_MUTATION')
        elif event in ['os.rename','os.link','os.symlink'] and any(forbidden(p) for p in args[:2]):
            raise PermissionError('MISSION_FORBIDS_PROTECTED_REPLACEMENT')
        elif event=='socket.connect':raise PermissionError('MISSION_OFFLINE_TEST_NETWORK_DISABLED')
    sys.addaudithook(hook)

if __name__=='__main__':
    fuse();import pytest
    paths=os.environ.get('RAMA_SAFE_PATHS','tests research paper_trading/tests').split()
    raise SystemExit(pytest.main(['-q',*paths,
        '--basetemp',str(BASE),'-o','junit_family=xunit1',
        '--junitxml='+str(OUT/os.environ.get('RAMA_SAFE_XML','safe_full.xml')),*sys.argv[1:]],plugins=[Selection()]))
