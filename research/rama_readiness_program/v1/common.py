"""Bounded additive mission helpers."""
import csv
import hashlib
import importlib.util
import json
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
A=ROOT/'outputs/rama_rank_entrypoint_review/v1'
B=ROOT/'outputs/rama_x_prospective_program/v1'


def now():return datetime.now(timezone.utc).isoformat()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
def output(p):
    p=Path(p)
    if not any(p.resolve().is_relative_to(q) for q in [A,B]):raise PermissionError('ADDITIVE_OUTPUTS_ONLY')
    p.parent.mkdir(parents=True,exist_ok=True);return p
def save(p,x):
    with output(p).open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def report(p,s):
    with output(p).open('x') as f:f.write(s.strip()+'\n')
def table(p,rows):
    rows=list(rows)
    with output(p).open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def check_seal(p):
    s=read(p);bad=[f for f,h in s['sha256'].items() if not (ROOT/f).is_file() or digest(ROOT/f)!=h]
    if bad:raise ValueError('SEALED_SOURCE_CHANGED:'+repr(bad))
    return dict(file=str(p.relative_to(ROOT)),sha256=digest(p),files_matched=len(s['sha256']),mismatches=[])
