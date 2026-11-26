"""Additive B4.7 read-only composition; no recorder or account mutation route."""
import json
from pathlib import Path
from fastapi import HTTPException
from .coverage_api import create_app as existing_app,evidence as previous_evidence
from .b3_config import ROOT
from research.nse_data_recovery.controls import digest
from research.dividend_b47.checkpoint import OUT

def evidence(directory=OUT):
    directory=Path(directory)
    try:
        m=json.loads((directory/'public_manifest.json').read_text())
        if m.get('schema_version')!='B47_MANIFEST_V1' or m.get('file')!='public_evidence.json':raise ValueError('schema')
        path=directory/m['file']
        if path.stat().st_size>2_000_000 or digest(path)!=m['sha256']:raise ValueError('projection changed')
        d=json.loads(path.read_text());c=d['counts']
        if d['schema_version']!='B47_PUBLIC_V1' or d['policy_version']!='B47_EVENT_LOCAL_V1' or d['recorder']!='OFF' or d['genuine_predictions']!=0 or d['genuine_outcomes']!=0 or d['pnl'] is not None or d['preview']['status']!='ABSTAIN' or d['preview']['prediction'] is not None or not d['preview']['no_model_inference'] or c['fully_qualified']!=0 or len(d['rows'])!=40 or any(r['final_eligible'] for r in d['rows']):raise ValueError('unsupported capability')
        for p,h in d['source_hashes'].items():
            target=(ROOT/p).resolve()
            if not target.is_relative_to(ROOT) or digest(target)!=h:raise ValueError('source changed')
        old=previous_evidence()
        if d['model_hash']!=old['model']['artifact_hash'] or digest(ROOT/'outputs/b4_3/v2/models/ridge_2023.json')!=d['original_model_sha256']:raise ValueError('frozen model changed')
        return d
    except (OSError,ValueError,KeyError,TypeError):raise HTTPException(503,'B4.7 evidence unavailable or hash/capability validation failed') from None

def create_app(*args,dividend_directory=OUT,**kwargs):
    app=existing_app(*args,**kwargs)
    @app.get('/api/v1/research/dividends')
    def dividends():return evidence(dividend_directory)
    return app
