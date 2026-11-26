"""Opt-in GET-only research composition; original trading and auth unchanged."""
import hashlib,json
from pathlib import Path
from fastapi import HTTPException
from .rama_x_api import create_app as existing_app
from .b3_config import ROOT

DIRECTORY=ROOT/'outputs/b4_3/v2'
ALLOWED={'preregistration.json','data_coverage.json','ranking_summary.json','hypothesis_tests.json',
         'allocation_summary.csv','risk_summary.csv','forward_status.json','state_points.json','predictions.parquet'}

def evidence(directory=DIRECTORY):
    directory=Path(directory)
    try:
        m=json.loads((directory/'public_evidence_manifest.json').read_text())
        if m.get('schema_version')!='RAMA_RANK_PUBLIC_MANIFEST_V1' or m.get('file')!='public_evidence.json':raise ValueError('invalid manifest')
        raw=(directory/'public_evidence.json').read_bytes()
        if len(raw)>1_500_000 or hashlib.sha256(raw).hexdigest()!=m['sha256']:raise ValueError('evidence changed')
        result=json.loads(raw)
        if result.get('schema_version')!='RAMA_RANK_PUBLIC_V1' or set(result['source_hashes'])!=ALLOWED:raise ValueError('source binding missing')
        for name,sha in result['source_hashes'].items():
            if hashlib.sha256((directory/name).read_bytes()).hexdigest()!=sha:raise ValueError('source changed')
        if result['forward']['state']!='INACTIVE' or result['current_live_prediction'] or any(result[k] is not None for k in ('net_return','costs','sharpe','cagr')):
            raise ValueError('unsupported capability in evidence')
        return result
    except (OSError,ValueError,KeyError,TypeError):raise HTTPException(503,'RAMA-Rank evidence unavailable or hash/capability verification failed')

def create_app(*args,**kwargs):
    app=existing_app(*args,**kwargs)
    @app.get('/api/v1/research/rama-rank')
    def rama_rank():return evidence()
    return app
