"""Additive GET-only composition over the sealed read-only QuantLab demo."""
import json,hashlib
from pathlib import Path
from fastapi import HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from .strategy_demo_api import create_app as existing_app,ROOT
OUT=ROOT/'outputs/btp_hmm_markowitz_contribution/v1'
FIGURES={'allocation_distance','common_risk_difference','state_probability_vs_distance','one_date_weights','concentration_comparison'}
FILES={'PER_DATE_COMPARISON.csv','ALLOCATION_DIFFERENCES.csv','HMM_STATE_DIAGNOSTICS.csv','SUMMARY_METRICS.json',
 'HMM_CONTRIBUTION_VERDICT.md','FACULTY_EXPLANATION.md','PAIRING_AND_PROVENANCE_AUDIT.md','CONTROL_COMPARISONS.csv'}
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read_analysis(directory=OUT):
 directory=Path(directory);m=json.loads((directory/'analysis_manifest.json').read_bytes())
 if m.get('schema')!='SEALED_HMM_CONTRIBUTION_ANALYSIS_V1' or m.get('source_label')!='HISTORICAL_EXPLORATORY':raise ValueError('INVALID_ANALYSIS_MANIFEST')
 for group in ['sha256','predecessor_inputs']:
  for name,h in m[group].items():
   if not (ROOT/name).is_file() or digest(ROOT/name)!=h:raise ValueError('ANALYSIS_OR_SOURCE_HASH_CHANGED')
 ref=m['predecessor_completion']
 if digest(ROOT/ref['file'])!=ref['sha256']:raise ValueError('SEALED_DEMO_CHANGED')
 data=json.loads((directory/'analysis_payload.json').read_bytes());s=data['summary']
 if s['archived_dates']!=33 or s['source_label']!='HISTORICAL_EXPLORATORY_NO_NEW_FITS' or s['new_HMM_fits'] or s['new_Ridge_fits']:raise ValueError('UNSUPPORTED_ANALYSIS_SCOPE')
 return dict(schema='QUANTLAB_HMM_CONTRIBUTION_V1',source_label='HISTORICAL_EXPLORATORY',summary=s,per_date=data['per_date'],
  analysis_manifest_sha256=digest(directory/'analysis_manifest.json'),new_signals=False,new_model_fits=False,genuine_observations=0)
def create_app():
 app=existing_app()
 def checked():
  try:return read_analysis()
  except (OSError,ValueError,KeyError,TypeError):raise HTTPException(503,dict(status='NOT_ESTIMABLE',reason='Sealed contribution analysis/source verification failed;no replacement calculations'))
 @app.get('/api/v1/research/hmm-contribution')
 def contribution():return checked()
 @app.get('/api/v1/research/hmm-contribution/file/{name}')
 def evidence_file(name:str):
  if name not in FILES:raise HTTPException(404)
  checked();return FileResponse(OUT/name)
 @app.get('/api/v1/research/hmm-contribution/chart/{name}')
 def chart(name:str):
  p=Path(name)
  if p.stem not in FIGURES or p.suffix not in ['.svg','.png'] or p.name!=name:raise HTTPException(404)
  checked();return FileResponse(OUT/'charts'/name)
 @app.get('/research/hmm-contribution')
 def page():
  p=OUT/'web/hmm-contribution.html'
  if not p.is_file():raise HTTPException(503,'Contribution frontend not built')
  return FileResponse(p)
 if (OUT/'web').is_dir():app.mount('/contribution-web',StaticFiles(directory=OUT/'web'),name='contribution-web')
 return app
