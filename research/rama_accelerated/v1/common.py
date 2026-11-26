"""Additive accelerated mission utilities; no operational authority."""
import csv,hashlib,importlib.util,json,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
A=ROOT/'outputs/rama_rank_inactive_authorization_review/v1'
B=ROOT/'outputs/rama_x_accelerated_prospective/v1'
CODE=ROOT/'research/rama_accelerated/v1'
def now():return datetime.now(timezone.utc).isoformat()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def digest(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for c in iter(lambda:f.read(1048576),b''):h.update(c)
 return h.hexdigest()
def read(p):return json.loads(Path(p).read_text())
def out(p):
 p=Path(p)
 if not any(p.resolve().is_relative_to(q) for q in [A,B]):raise PermissionError('ADDITIVE_NAMESPACE_ONLY')
 p.parent.mkdir(parents=True,exist_ok=True);return p
def save(p,x):
 with out(p).open('x') as f:json.dump(x,f,indent=2,allow_nan=False);f.write('\n')
def report(p,s):
 with out(p).open('x') as f:f.write(s.strip()+'\n')
def table(p,rows):
 rows=list(rows)
 with out(p).open('x',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in rows for k in r)));w.writeheader();w.writerows(rows)
def module(name,p):
 s=importlib.util.spec_from_file_location(name,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def check_seal(p):
 x=read(p);bad=[f for f,h in x['sha256'].items() if not (ROOT/f).is_file() or digest(ROOT/f)!=h]
 if bad:raise ValueError('PRIOR_SEAL_CHANGED:'+repr(bad))
 return dict(file=str(p.relative_to(ROOT)),sha256=digest(p),matched=len(x['sha256']),mismatches=[])
def sealed_private(name):
 """Reuse sealed bytes with only output-root binding redirected to this QA lab.

 No source monkeypatch or accepted processing identity is changed. Private module
 globals bind new additive scratch paths; this harness has its own sealed hash.
 """
 path=ROOT/'research/rama_readiness_program/v1'
 helper=module('_accelerated_prior_helpers',path/'common.py');helper.A=B if name=='rank_entrypoint' else A;helper.B=B
 validation=module('_accelerated_prior_validation',path/'validation.py')
 previous={k:sys.modules.get(k) for k in ['common','validation']}
 try:
  sys.modules['common']=helper;sys.modules['validation']=validation
  m=module('_accelerated_reused_'+name,path/(name+'.py'))
 finally:
  for k,v in previous.items():
   if v is None:sys.modules.pop(k,None)
   else:sys.modules[k]=v
 return m
