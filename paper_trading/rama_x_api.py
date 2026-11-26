"""Opt-in read-only research API composition; trading app is unchanged."""
import hashlib,json
from pathlib import Path
from fastapi import HTTPException
from .api import create_app as original_app
from .b3_config import ROOT
DIRECTORY=ROOT/'outputs/b4_2/v2'

def evidence(directory=DIRECTORY):
    directory=Path(directory)
    try:
        manifest=json.loads((directory/'public_evidence_manifest.json').read_text())
        if manifest.get('schema_version')!='RAMA_X_PUBLIC_MANIFEST_V1' or manifest.get('file')!='public_evidence.json':raise ValueError('invalid manifest')
        raw=(directory/'public_evidence.json').read_bytes()
        if len(raw)>500_000 or hashlib.sha256(raw).hexdigest()!=manifest['sha256']:raise ValueError('evidence changed')
        result=json.loads(raw)
        for name,digest in result['source_hashes'].items():
            if name not in ('preregistration.json','forecast_summary.csv','hypothesis_tests.json','filtered_research_points.csv','allocation_diagnostics.csv'):raise ValueError('invalid source')
            if hashlib.sha256((directory/name).read_bytes()).hexdigest()!=digest:raise ValueError('source changed')
        return result
    except (OSError,ValueError,KeyError,TypeError):raise HTTPException(503,'RAMA-X evidence unavailable or hash verification failed')

def create_app(*args,**kwargs):
    app=original_app(*args,**kwargs)
    @app.get('/api/v1/research/rama-x')
    def rama_x():return evidence()
    return app
