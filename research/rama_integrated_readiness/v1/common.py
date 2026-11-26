"""Bounded evidence helpers; no recorder, registry or model execution."""
import csv
import hashlib
import importlib.util
import json
from datetime import datetime,timezone
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
A=ROOT/'outputs/rama_rank_operational_readiness/v1'
B=ROOT/'outputs/rama_x_universe_evidence_pilot/v1'


def digest(p):
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for b in iter(lambda:f.read(1048576),b''):h.update(b)
    return h.hexdigest()


def read(p):return json.loads(Path(p).read_text())
def now():return datetime.now(timezone.utc).isoformat()


def save(p,value):
    p=Path(p)
    if not any(p.resolve().is_relative_to(q) for q in [A,B]):raise PermissionError('ADDITIVE_NAMESPACES_ONLY')
    with p.open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')


def table(p,rows):
    rows=list(rows)
    with Path(p).open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)


def report(p,text):
    with Path(p).open('x') as f:f.write(text.strip()+'\n')


def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m


def dates():return read(ROOT/'outputs/rama_x_next_program/v1/free_data_acquisition_manifest.json')['pilot_dates']


def verify_seal(p):
    seal=read(p);wrong=[name for name,h in seal['sha256'].items() if not (ROOT/name).is_file() or digest(ROOT/name)!=h]
    if wrong:raise ValueError('PRIOR_SEAL_MISMATCH:'+repr(wrong))
    return dict(file=str(p.relative_to(ROOT)),sha256=digest(p),files_matched=len(seal['sha256']),mismatches=[])
