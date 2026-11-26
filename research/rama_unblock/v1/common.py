"""Additive evidence-only namespaces. No production mutations."""
import csv
import hashlib
import importlib.util
import json
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
A=ROOT/'outputs/rama_rank_guard_unblock/v1'
B=ROOT/'outputs/rama_x_20220103_bridge/v1'
PRIOR=ROOT/'outputs/rama_x_universe_evidence_pilot/v1'
CUTOFF='2022-01-03T09:00:00+05:30'
DAY='2022-01-03'


def now():return datetime.now(timezone.utc).isoformat()
def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
def safe_path(p):
    p=Path(p)
    if not any(p.resolve().is_relative_to(q) for q in [A,B]):raise PermissionError('ADDITIVE_NAMESPACES_ONLY')
    p.parent.mkdir(parents=True,exist_ok=True);return p
def save(p,x):
    with safe_path(p).open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def table(p,rows):
    rows=list(rows)
    if not rows:raise ValueError('NONEMPTY_TABLE_REQUIRED')
    with safe_path(p).open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
def report(p,s):
    with safe_path(p).open('x') as f:f.write(s.strip()+'\n')
def module(name,p):
    spec=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def check_seal(p):
    s=read(p);bad=[n for n,h in s['sha256'].items() if not (ROOT/n).is_file() or digest(ROOT/n)!=h]
    if bad:raise ValueError('PRIOR_SEAL_CHANGED:'+repr(bad))
    return dict(file=str(p.relative_to(ROOT)),sha256=digest(p),files_matched=len(s['sha256']),mismatches=[])
